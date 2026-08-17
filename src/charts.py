"""
Grafik fabrikası: sık kullanılan grafik kalıpları.
Bir sayfada 10 satır tutan px çağrısı burada 1 satıra iner
ve tüm sitede aynı görünüm garanti olur.
"""
import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
from scipy.spatial import ConvexHull
from src.style import (ERA_COLORS, ERA_ORDER, ERA_COLORS_SHORT,
                       ERA_ORDER_SHORT, PALETTE, ACCENT, MAP_STYLE)

# Haritalarda hover'da gösterilecek ortak alan seti
HOVER = {"Era": True, "Niyet": True, "Sonuc": True, "Method": True,
         "Ottoman leaders": True, "Opponent leader": True,
         "lat": False, "lon": False}


# ---------------------------------------------------------------
# HARİTALAR
# ---------------------------------------------------------------

def conquest_map(df: pd.DataFrame, color_col: str = "Era",
                 zoom: float = 5, height: int = 620):
    """Fetih nokta haritası. color_col: 'Era' veya 'Sonuc'."""
    cmap = ERA_COLORS if color_col == "Era" else \
           {"Başarılı": "#3E7C59", "Başarısız": "#8C1D18"}
    fig = px.scatter_map(df, lat="lat", lon="lon",
                         color=color_col, color_discrete_map=cmap,
                         category_orders={"Era": ERA_ORDER},
                         hover_name="Yerin Adı", hover_data=HOVER,
                         zoom=zoom, height=height, map_style=MAP_STYLE)
    fig.update_traces(marker=dict(size=12))
    return fig


def heat_map(df: pd.DataFrame, height: int = 620):
    """Fetih yoğunluğu ısı haritası."""
    return px.density_map(df, lat="lat", lon="lon", radius=28,
                          zoom=5, height=height, map_style=MAP_STYLE,
                          color_continuous_scale="YlOrBr")


def _rgba(hex_color, a=0.30):
    """'#RRGGBB' → yarı saydam 'rgba(...)' (dolgu alanlar için)."""
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2],16)},{int(h[2:4],16)},{int(h[4:6],16)},{a})"


def expansion_animation(df, height=640):
    """Dönem dönem Osmanlı hakimiyet alanı: dolgu poligon büyür/küçülür.
    Alma+Başarılı yerler alana girer; Verme/Savaş kaybı yerler çıkar.
    Not: Alan, eldeki noktaların dış zarfıdır (convex hull) —
    tarihsel sınır değil, kaba bir hakimiyet temsili."""
    eras = [e for e in ERA_ORDER if e in df["Era"].astype(str).unique()]
    KISA = {
        "Ertuğrul Gazi": "Ertuğrul Gazi", "Osman Gazi": "Osman Gazi",
        "Orhan Gazi": "Orhan Gazi ", "Murad I (Hüdavendigar)": "Murad I",
        "Bayezid I (Yıldırım)": "Bayezid I", "Fetret Dönemi": "Fetret Dönemi",
        "Mehmed I (Çelebi)": "Mehmed I", "Murad II": "Murad II",
        "Mehmed II (Fatih)": "Mehmed II", "Bayezid II": "Bayezid II",
    }

    def holdings(upto_eras):
        d = df[df["Era"].astype(str).isin(upto_eras)]
        gained = d[(d["Niyet"] == "Alma") & (d["Sonuc"] == "Başarılı")]
        lost = set(d.loc[d["Niyet"].isin(["Verme", "Savaş kaybı"]), "Yerin Adı"])
        return gained[~gained["Yerin Adı"].isin(lost)]

    def traces(era, held):
        pts = held[["lon", "lat"]].dropna().to_numpy()
        c = ERA_COLORS[era]
        out = []
        if len(pts) >= 3:
            hull = ConvexHull(pts)
            idx = list(hull.vertices) + [hull.vertices[0]]
            out.append(go.Scattermap(
                lon=pts[idx, 0], lat=pts[idx, 1],
                mode="lines", fill="toself",
                fillcolor=_rgba(c), line=dict(color=c, width=2),
                name=era, hoverinfo="skip"))
        out.append(go.Scattermap(          # alan içindeki yerler, silik
            lon=pts[:, 0] if len(pts) else [],
            lat=pts[:, 1] if len(pts) else [],
            mode="markers", marker=dict(size=6, color=c, opacity=0.45),
            text=held["Yerin Adı"], hoverinfo="text", showlegend=False))
        return out

    frames = []
    for i, era in enumerate(eras):
        held = holdings(eras[: i + 1])
        frames.append(go.Frame(data=traces(era, held), name=era))

    fig = go.Figure(data=frames[0].data, frames=frames)
    fig.update_layout(
        map=dict(style=MAP_STYLE, center=dict(lat=40.6, lon=29.0), zoom=4.7),
        height=height, showlegend=False,
        margin=dict(l=0, r=0, t=30, b=0),
        updatemenus=[dict(type="buttons", x=0.01, y=1.06, xanchor="left",
            buttons=[dict(label="▶  Oynat", method="animate",
                args=[None, {"frame": {"duration": 1100, "redraw": True},
                             "transition": {"duration": 500}}])])],
        sliders=[dict(
            x=0.05, len=0.9, y=0,
            currentvalue=dict(prefix="Dönem: ", font=dict(size=14)),
            ticklen=4, tickcolor="#888",
            font=dict(size=9),
            steps=[dict(label=KISA.get(e, e), method="animate",
                        args=[[e], {"mode": "immediate",
                                    "frame": {"duration": 0, "redraw": True}}])
                   for e in eras])],
    )
    return fig
 


# ---------------------------------------------------------------
# SÜTUN GRAFİKLERİ
# ---------------------------------------------------------------

def colored_bar(series: pd.Series, title: str,
                horizontal: bool = True, color_map: dict | None = None,
                x_max: float | None = None):
    """Çok renkli sütun grafiği. value_counts() çıktısıyla beslenir.
    x_max verilirse eksen o değere sabitlenir (dönemler arası kıyas için)."""
    s = series[series > 0]
    s = s[~s.index.astype(str).str.strip().isin(["-", "", "nan", "None"])]
    if horizontal:
        s = s.sort_values()
        labels = s.index.astype(str)
        fig = px.bar(x=s.values, y=labels, orientation="h",
                     color=labels, title=title,
                     color_discrete_map=color_map,
                     color_discrete_sequence=None if color_map else PALETTE,
                     labels={"x": "Adet", "y": ""})
        fig.update_layout(height=max(360, 30 * len(s) + 130))
        if x_max:
                step= max(1, round(x_max / 8))          # ~8 etiket hedefle
                fig.update_xaxes(range=[0, x_max * 1.05], dtick=step, tickformat="d")  # tam sayı bölme
    else:
        labels = s.index.astype(str)
        fig = px.bar(x=labels, y=s.values, color=labels, title=title,
                     color_discrete_map=color_map,
                     color_discrete_sequence=None if color_map else PALETTE,
                     labels={"x": "", "y": "Adet"})
        if x_max:
            fig.update_yaxes(range=[0, x_max * 1.05], dtick=1)
    fig.update_layout(showlegend=False)
    return fig

def era_composition(df, era_col: str, cat_col: str,
                    top_n: int = 8, normalize: bool = False, title: str = ""):
    """Bir kategorinin TÜM dönemler boyunca dağılımı (kronolojik sıralı).
    normalize=True → %100 yığılmış: 'kompozisyon nasıl değişti' sorusu."""
    top = df[cat_col].value_counts().head(top_n).index
    d = df[df[cat_col].isin(top)].copy()
    d[era_col] = d[era_col].astype(str)
    ct = pd.crosstab(d[era_col], d[cat_col]).reindex(
        [e for e in ERA_ORDER_SHORT if e in d[era_col].unique()])
    if normalize:
        ct = ct.div(ct.sum(axis=1), axis=0) * 100
    fig = px.bar(ct, barmode="stack" if normalize else "group", title=title,
                 color_discrete_sequence=PALETTE,
                 labels={"value": "%" if normalize else "Adet", era_col: ""})
    fig.update_layout(height=520, legend_title="")
    return fig


def diverging_sentiment(df, era_col: str = "Padişah Dönemi",
                        val_col: str = "Sıfat Değeri", order=None,
                        title: str = "Dönemlere göre olumlu / olumsuz sıfatlar"):
    """Olumlu yukarı (yeşil), olumsuz aşağı (kırmızı) ayrışan çubuk."""
    d = df.copy()
    d[era_col] = d[era_col].astype(str)
    ct = pd.crosstab(d[era_col], d[val_col])
    if order:
        ct = ct.reindex([e for e in order if e in ct.index])
    fig = go.Figure()
    fig.add_bar(x=ct.index, y=ct.get("Olumlu", 0),
                name="Olumlu", marker_color="#3E7C59")
    fig.add_bar(x=ct.index, y=-ct.get("Olumsuz", 0),
                name="Olumsuz", marker_color="#8C1D18")
    fig.update_layout(barmode="relative", title=title, height=480,
                      yaxis_title="Sıfat sayısı")
    return fig


# ---------------------------------------------------------------
# AĞ GRAFİKLERİ (posterdeki Palladio görsellerinin muadili)
# Ortak dil: düğüm = kişi/grup, çizgi kalınlığı = ilişki sayısı,
# düğüm boyutu = toplam bağlantı ağırlığı.
# ---------------------------------------------------------------

# İlişki türü → çizgi rengi (tema renkleriyle aynı aile)
KIND_COLORS = {"Müttefik": "#3E7C59", "Rakip": "#8C1D18",
               "Karışık": "#C99700", "Olumlu": "#3E7C59",
               "Olumsuz": "#8C1D18", None: "#B9B2A5"}


def _drop_tiny_components(G, min_size: int = 3):
    """Köşelere savrulan 2 düğümlük adacıkları temizler:
    ana ağdan kopuk, min_size'dan küçük bileşenler grafikten çıkar.
    Ağın TAMAMI küçük parçalardan oluşuyorsa dokunmaz (boş grafik
    üretmemek için)."""
    comps = list(nx.connected_components(G))
    if not comps or max(len(c) for c in comps) < min_size:
        return
    for comp in comps:
        if len(comp) < min_size:
            G.remove_nodes_from(comp)


def _empty_network(msg: str):
    return go.Figure().update_layout(
        title=msg, height=300,
        xaxis=dict(visible=False), yaxis=dict(visible=False))


def _packed_layout(G, seed=42):
    """Kopuk bileşenleri ayrı ayrı yerleştirir ve büyükten küçüğe
    yan yana dizer. Tek spring_layout, kopuk parçaları köşelere
    savurup ortada dev boşluk bırakıyordu; bunun panzehiri."""
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    pos, x_off = {}, 0.0
    for comp in comps:
        H = G.subgraph(comp)
        s = max(len(H) / max(len(G), 1), 0.08) ** 0.5   # alan payı
        p = nx.spring_layout(H, weight="weight", seed=seed,
                             iterations=150,
                             k=2.4 / max(len(H), 1) ** 0.5,
                             scale=s, center=(x_off + s, 0))
        pos.update(p)
        x_off += 2 * s + 0.35
    return pos


def _draw_network(G, pos, node_colors, node_hover, title="",
                  height=720, label_top=14, always_label=()):
    """networkx grafiğini Plotly'ye çevirir. Çizgi hover'ı için her
    kenarın ortasına görünmez bir işaretçi konur (Plotly çizgileri
    hover üretmez). always_label kümesi + en 'ağır' label_top düğüm
    etiketlenir; kalanı yalnızca hover'da görünür (okunurluk)."""
    fig = go.Figure()
    wmax = max((d.get("weight", 1) for *_, d in G.edges(data=True)),
               default=1)

    mx, my, mtext, mcolor = [], [], [], []
    for u, v, d in G.edges(data=True):
        (x0, y0), (x1, y1) = pos[u], pos[v]
        w = d.get("weight", 1)
        c = KIND_COLORS.get(d.get("kind"), KIND_COLORS[None])
        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1], mode="lines",
            line=dict(width=0.8 + 4 * (w / wmax) ** 0.5, color=c),
            opacity=0.40, hoverinfo="skip", showlegend=False))
        mx.append((x0 + x1) / 2); my.append((y0 + y1) / 2)
        mtext.append(d.get("hover", f"{u} — {v}<br>{w} kayıt"))
        mcolor.append(c)

    # Kenar hover işaretçileri (görünmez)
    fig.add_trace(go.Scatter(
        x=mx, y=my, mode="markers",
        marker=dict(size=14, color=mcolor, opacity=0),
        hoverinfo="text", hovertext=mtext, showlegend=False))

    # Düğümler: boyut = ağırlıklı derece.
    # Etiketliler ayrı trace'te; etiket, düğümün ALTINA yazılır ki
    # yıldız kümelerinin üstündeki uydularla çakışmasın.
    deg = dict(G.degree(weight="weight"))
    dmax = max(deg.values(), default=1)
    nodes = list(G.nodes())
    top = set(always_label) | set(
        sorted(nodes, key=deg.get, reverse=True)[:label_top])

    def _node_trace(ns, with_text):
        return go.Scatter(
            x=[pos[n][0] for n in ns], y=[pos[n][1] for n in ns],
            mode="markers+text" if with_text else "markers",
            text=[n for n in ns] if with_text else None,
            textposition="bottom center",
            textfont=dict(size=11, color="#4A4238"),
            marker=dict(size=[7 + 26 * (deg[n] / dmax) ** 0.5 for n in ns],
                        color=[node_colors.get(n, "#B3ACA1") for n in ns],
                        opacity=0.92,
                        line=dict(width=1, color="white")),
            hoverinfo="text",
            hovertext=[node_hover.get(n, n) for n in ns],
            showlegend=False)

    others = [n for n in nodes if n not in top]
    if others:
        fig.add_trace(_node_trace(others, with_text=False))
    fig.add_trace(_node_trace([n for n in nodes if n in top],
                              with_text=True))

    # İlişki türü lejantı (yalnızca ağda geçen türler)
    kinds = {d.get("kind") for *_, d in G.edges(data=True)} - {None}
    for k in ["Müttefik", "Rakip", "Karışık", "Olumlu", "Olumsuz"]:
        if k in kinds:
            fig.add_trace(go.Scatter(
                x=[None], y=[None], mode="lines",
                line=dict(color=KIND_COLORS[k], width=3), name=k))

    fig.update_layout(
        title=dict(text=title, y=0.98, yanchor="top"),
        height=height,
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        plot_bgcolor="white", margin=dict(l=10, r=10, t=80, b=10),
        # Tema lejantı sol üstte başlıkla çakışıyor → sağ üste al
        legend=dict(orientation="h", x=1, xanchor="right",
                    y=1.02, yanchor="bottom"),
        hovermode="closest")
    return fig


def character_network(df, era: str = "Tümü", min_weight: int = 1):
    """Karakter ilişki ağı (posterdeki Palladio karakter haritası).
    Padişah–Yoldaş = müttefik, Padişah–Karşı Taraf = rakip kenarı."""
    from src.style import ERA_COLORS_SHORT
    d = df if era == "Tümü" else df[df["Dönem"] == era]

    rows = []
    for c, kind in [("Yoldaş", "Müttefik"), ("Yoldaş 2. kişi", "Müttefik"),
                    ("Karşı Taraf", "Rakip")]:
        t = d.dropna(subset=[c])
        rows.append(pd.DataFrame(
            {"a": t["Dönem"], "b": t[c], "kind": kind}))
    e = pd.concat(rows).groupby(["a", "b", "kind"]).size().reset_index(name="w")
    e = e[e["w"] >= min_weight]

    G = nx.Graph()
    for _, r in e.iterrows():
        if G.has_edge(r["a"], r["b"]):        # aynı çift hem dost hem düşman
            G[r["a"]][r["b"]]["weight"] += r["w"]
            if G[r["a"]][r["b"]]["kind"] != r["kind"]:
                G[r["a"]][r["b"]]["kind"] = "Karışık"
        else:
            G.add_edge(r["a"], r["b"], weight=r["w"], kind=r["kind"])
    for u, v, dd in G.edges(data=True):
        dd["hover"] = f"{u} — {v}<br>{dd['kind']}, {dd['weight']} olay"
    _drop_tiny_components(G)
    if len(G) == 0:
        return _empty_network("Bu dönem için kayıtlı yoldaş / karşı taraf "
                              "ilişkisi yok")

    pos = _packed_layout(G)

    # Padişahlar dönem renginde; uydu kişiler ilişkinin türüne göre
    # soluk yeşil (müttefik) / soluk kırmızı (rakip) / hardal (karışık).
    SOFT = {"Müttefik": "#9DBFA9", "Rakip": "#C99A94", "Karışık": "#D9B96A"}
    sultans = [n for n in G.nodes() if n in ERA_COLORS_SHORT]
    colors = {}
    for n in G.nodes():
        if n in ERA_COLORS_SHORT:
            colors[n] = ERA_COLORS_SHORT[n]
        else:
            kinds = {G[n][m]["kind"] for m in G[n]}
            colors[n] = SOFT["Karışık"] if len(kinds) > 1 \
                else SOFT.get(next(iter(kinds), None), "#B3ACA1")

    deg = dict(G.degree(weight="weight"))
    hover = {n: f"{n}<br>{deg[n]} olay bağlantısı" for n in G.nodes()}
    baslik = "Karakter ilişki ağı" + ("" if era == "Tümü" else f" — {era}")
    return _draw_network(G, pos, colors, hover, title=baslik,
                         label_top=10, always_label=sultans)


def sentiment_network(df, min_total: int = 3):
    """Sosyal Grup ↔ Olumlu/Olumsuz iki kutuplu ağ (posterdeki
    'Negative and Affirmative Adjective Values' görselinin muadili).
    Grubun yatay konumu olumlu anılma oranını verir."""
    ct = pd.crosstab(df["Sosyal Grup"].astype(str).str.strip(),
                     df["Sıfat Değeri"])
    for c in ["Olumlu", "Olumsuz"]:
        if c not in ct:
            ct[c] = 0
    ct = ct[(ct["Olumlu"] + ct["Olumsuz"]) >= min_total]
    ct["oran"] = ct["Olumlu"] / (ct["Olumlu"] + ct["Olumsuz"])
    ct = ct.sort_values("oran")

    G = nx.Graph()
    pos = {"Olumsuz": (-0.28, 0.0), "Olumlu": (1.28, 0.0)}
    ys = np.linspace(-1.0, 1.0, len(ct)) if len(ct) > 1 else [0.0]
    for (grup, r), y in zip(ct.iterrows(), ys):
        pos[grup] = (0.12 + 0.76 * r["oran"], y)
        if r["Olumlu"]:
            G.add_edge(grup, "Olumlu", weight=int(r["Olumlu"]), kind="Olumlu",
                       hover=f"{grup} → Olumlu: {int(r['Olumlu'])} sıfat")
        if r["Olumsuz"]:
            G.add_edge(grup, "Olumsuz", weight=int(r["Olumsuz"]), kind="Olumsuz",
                       hover=f"{grup} → Olumsuz: {int(r['Olumsuz'])} sıfat")

    colors = {"Olumlu": KIND_COLORS["Olumlu"],
              "Olumsuz": KIND_COLORS["Olumsuz"]}
    hover = {"Olumlu": f"Olumlu — toplam {int(ct['Olumlu'].sum())} sıfat",
             "Olumsuz": f"Olumsuz — toplam {int(ct['Olumsuz'].sum())} sıfat"}
    for grup, r in ct.iterrows():
        colors[grup] = sample_colorscale("RdYlGn", [r["oran"]])[0]
        hover[grup] = (f"{grup}<br>Olumlu: {int(r['Olumlu'])} | "
                       f"Olumsuz: {int(r['Olumsuz'])} "
                       f"(%{r['oran'] * 100:.0f} olumlu)")
    return _draw_network(
        G, pos, colors, hover, label_top=len(G),
        title="Sosyal gruplara yakıştırılan sıfatlar: olumlu ↔ olumsuz")


def object_network(df, era: str = "Tümü", min_weight: int = 1):
    """Nesne alışverişi ağı (posterdeki 'Exchanges of the Objects').
    Kenar = Sahibi ile Kime/Kimden arasında el değiştiren nesneler."""
    from src.style import ERA_COLORS_SHORT
    d = df if era == "Tümü" else df[df["Sultan"] == era]
    d = d.dropna(subset=["Sahibi", "Kime / Kimden"]).copy()
    d["Sahibi"] = d["Sahibi"].astype(str).str.strip()
    d["Kime / Kimden"] = d["Kime / Kimden"].astype(str).str.strip()
    d = d[d["Sahibi"] != d["Kime / Kimden"]]

    G = nx.Graph()
    grp = d.groupby(["Sahibi", "Kime / Kimden"])
    for (a, b), rows in grp:
        if len(rows) < min_weight:
            continue
        ornek = rows["Nesne"].value_counts().head(3).index
        G.add_edge(a, b, weight=len(rows),
                   hover=(f"{a} — {b}<br>{len(rows)} nesne "
                          f"(örn. {', '.join(map(str, ornek))})"))
    _drop_tiny_components(G)
    if len(G) == 0:
        return _empty_network("Bu filtreyle gösterilecek alışveriş yok")

    pos = _packed_layout(G)
    sultans = [n for n in G.nodes() if n in ERA_COLORS_SHORT]
    colors = {n: ERA_COLORS_SHORT.get(n, "#B3ACA1") for n in G.nodes()}
    deg = dict(G.degree(weight="weight"))
    hover = {n: f"{n}<br>{deg[n]} nesne alışverişi" for n in G.nodes()}
    baslik = "Nesne alışverişi ağı" + ("" if era == "Tümü" else f" — {era}")
    return _draw_network(G, pos, colors, hover, title=baslik,
                         label_top=12, always_label=sultans)


# ---------------------------------------------------------------
# DİĞER
# ---------------------------------------------------------------

def era_crosstab_heatmap(df, row: str, col: str, title: str):
    """İki kategorik sütunun çapraz tablosunu ısı matrisi olarak çizer."""
    ct = pd.crosstab(df[row].astype(str), df[col].astype(str))
    fig = px.imshow(ct, text_auto=True, aspect="auto",
                    color_continuous_scale="YlOrBr", title=title)
    fig.update_layout(coloraxis_showscale=False)
    return fig