"""
İnteraktif ağ görselleştirme (vis.js / vis-network).
Plotly ağları statikti; buradaki ağlarda düğümler sürüklenebilir,
tekerlek/butonlarla yakınlaştırılır, kenara tıklanınca ilişkinin
ayrıntısı panelde gösterilir (forgeryatlas.com ile aynı kütüphane).
"""
import json

import networkx as nx
import pandas as pd
import streamlit.components.v1 as components

from src.style import ERA_COLORS_SHORT

# İlişki türü → çizgi rengi (charts.py ile aynı dil)
KIND_COLORS = {"Müttefik": "#3E7C59", "Rakip": "#8C1D18", "Karışık": "#C99700"}
SOFT = {"Müttefik": "#9DBFA9", "Rakip": "#C99A94", "Karışık": "#D9B96A"}
GRI = "#B3ACA1"

_TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8">
<script src="https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"></script>
<style>
 html,body{margin:0;padding:0;}
 #wrap{position:relative;width:100%;height:__H__px;box-sizing:border-box;
       border:1px solid #E7E0D2;border-radius:12px;background:#FDFCF9;overflow:hidden;}
 #net{width:100%;height:100%;}
 #info{position:absolute;left:14px;top:14px;max-width:360px;display:none;
       background:#ffffff;border:1px solid #D8D2C4;border-radius:10px;
       padding:12px 16px;font-family:'Source Sans 3','Segoe UI',sans-serif;
       font-size:14px;line-height:1.5;color:#2B2B2B;
       box-shadow:0 4px 16px rgba(0,0,0,.12);z-index:10;}
 #info .close{position:absolute;right:10px;top:6px;cursor:pointer;
              color:#999;font-size:17px;line-height:1;}
 #hint{position:absolute;right:14px;top:12px;font-family:'Source Sans 3',sans-serif;
       font-size:12px;color:#8A8378;z-index:5;}
</style></head>
<body>
<div id="wrap">
  <div id="net"></div>
  <div id="hint">__HINT__</div>
  <div id="info">
    <span class="close" onclick="this.parentElement.style.display='none'">&times;</span>
    <div id="info-body"></div>
  </div>
</div>
<script>
const nodes = new vis.DataSet(__NODES__);
const edges = new vis.DataSet(__EDGES__);
const network = new vis.Network(
  document.getElementById('net'), {nodes: nodes, edges: edges},
  {
    nodes: {shape: 'dot', borderWidth: 2,
            font: {face: "'Source Sans 3','Segoe UI',sans-serif",
                   size: 15, color: '#2B2B2B',
                   strokeWidth: 3, strokeColor: '#FDFCF9'}},
    edges: {smooth: false, selectionWidth: 3, hoverWidth: 2},
    physics: {barnesHut: {gravitationalConstant: __GRAV__,
                          springLength: __SPRING__,
                          centralGravity: __CG__,
                          springConstant: 0.035, avoidOverlap: 0.25},
              stabilization: {iterations: 250}},
    interaction: {hover: true, navigationButtons: true,
                  tooltipDelay: 150, zoomSpeed: 0.7}
  });
window.network = network;
// Etiketler okunur kalsın: fit çok uzaklaştıysa asgari ölçeğe çek.
// NOT: Streamlit gizli sekmeleri 0 boyutlu render eder; fit ancak
// kap görünür olunca anlamlıdır → ResizeObserver ile ilk görünmede yap.
function refit() {
  network.redraw();
  network.fit({animation: false});
  if (network.getScale() < __MINSCALE__)
    network.moveTo({scale: __MINSCALE__, animation: false});
}
// Kullanıcı sürükleme/zoom yaptıysa görünümünü ezme; yapmadıysa
// kap her yeniden boyutlandığında (sekme gizli→görünür dahil) fit'le.
let userMoved = false, refitTimer = null;
network.on('dragStart', () => { userMoved = true; });
network.on('zoom', p => { if (p && p.pointer) userMoved = true; });
function tryFit() {
  const r = document.getElementById('wrap').getBoundingClientRect();
  if (r.width > 60 && r.height > 60 && !userMoved) {
    clearTimeout(refitTimer);
    refitTimer = setTimeout(refit, 200);
  }
}
network.once('stabilizationIterationsDone', tryFit);
new ResizeObserver(tryFit).observe(document.getElementById('wrap'));
// Gizli sekmede gözlemci/zamanlayıcılar kısılabildiği için tek başına
// ResizeObserver'a güvenilmez: görünürlük + boyut değişimini de yokla.
new IntersectionObserver(es => {
  if (es.some(e => e.isIntersecting)) tryFit();
}).observe(document.getElementById('wrap'));
let lastW = 0, lastH = 0;
setInterval(() => {
  const r = document.getElementById('wrap').getBoundingClientRect();
  if ((r.width !== lastW || r.height !== lastH) && r.width > 60) {
    lastW = r.width; lastH = r.height;
    tryFit();
  }
}, 400);
function showInfo(html) {
  document.getElementById('info-body').innerHTML = html;
  document.getElementById('info').style.display = 'block';
}
window.showInfo = showInfo;
network.on('click', p => {
  if (p.edges.length === 1 && p.nodes.length === 0) {
    const e = edges.get(p.edges[0]);
    if (e.info) { showInfo(e.info); return; }
  }
  if (p.nodes.length === 1) {
    const n = nodes.get(p.nodes[0]);
    if (n.info) { showInfo(n.info); return; }
  }
  document.getElementById('info').style.display = 'none';
});
</script></body></html>"""


def _render(nodes, edges, height=700,
            hint="Düğümleri sürükleyin · çizgiye tıklayın",
            gravity=-5000, spring=115, central=0.3, min_scale=0.55):
    html = (_TEMPLATE
            .replace("__H__", str(height - 8))
            .replace("__HINT__", hint)
            .replace("__GRAV__", str(gravity))
            .replace("__SPRING__", str(spring))
            .replace("__CG__", str(central))
            .replace("__MINSCALE__", str(min_scale))
            .replace("__NODES__", json.dumps(nodes, ensure_ascii=False))
            .replace("__EDGES__", json.dumps(edges, ensure_ascii=False)))
    components.html(html, height=height)


def _node_sizes(G, lo=12, hi=40):
    deg = dict(G.degree(weight="weight"))
    dmax = max(deg.values(), default=1)
    return {n: lo + (hi - lo) * (deg[n] / dmax) ** 0.5 for n in G.nodes()}, deg


# ---------------------------------------------------------------
# KARAKTER AĞI  (yönsüz; kenara tıklayınca ilişki türü panelde)
# ---------------------------------------------------------------

def character_vis(df, era: str = "Tümü", min_weight: int = 1, height=700):
    d = df if era == "Tümü" else df[df["Dönem"] == era]

    rows = []
    for c, kind in [("Yoldaş", "Müttefik"), ("Yoldaş 2. kişi", "Müttefik"),
                    ("Karşı Taraf", "Rakip")]:
        t = d.dropna(subset=[c])
        rows.append(pd.DataFrame({"a": t["Dönem"], "b": t[c], "kind": kind}))
    e = (pd.concat(rows).groupby(["a", "b", "kind"])
         .size().reset_index(name="w"))
    e = e[e["w"] >= min_weight]

    G = nx.Graph()
    for _, r in e.iterrows():
        if G.has_edge(r["a"], r["b"]):
            G[r["a"]][r["b"]]["weight"] += r["w"]
            if G[r["a"]][r["b"]]["kind"] != r["kind"]:
                G[r["a"]][r["b"]]["kind"] = "Karışık"
        else:
            G.add_edge(r["a"], r["b"], weight=r["w"], kind=r["kind"])
    if len(G) == 0:
        _render([], [], height,
                hint="Bu dönem için kayıtlı ilişki yok")
        return

    sizes, deg = _node_sizes(G)
    wmax = max(d_["weight"] for *_, d_ in G.edges(data=True))

    nodes = []
    for n in G.nodes():
        if n in ERA_COLORS_SHORT:
            renk = ERA_COLORS_SHORT[n]
        else:
            kinds = {G[n][m]["kind"] for m in G[n]}
            renk = SOFT["Karışık"] if len(kinds) > 1 \
                else SOFT.get(next(iter(kinds)), GRI)
        nodes.append({
            "id": n, "label": n, "size": round(sizes[n], 1),
            "color": {"background": renk, "border": "#ffffff",
                      "highlight": {"background": renk, "border": "#4A4238"}},
            "title": f"{n} — {deg[n]} olay bağlantısı",
            "info": (f"<b>{n}</b><br>Toplam {deg[n]} olay bağlantısı"
                     f"{'' if n in ERA_COLORS_SHORT else ''}"),
        })

    ACIKLAMA = {"Müttefik": "yoldaşlık / birlikte hareket",
                "Rakip": "karşı taraf / çatışma",
                "Karışık": "metinde hem dost hem düşman geçiyor"}
    edges = []
    for u, v, dd in G.edges(data=True):
        edges.append({
            "from": u, "to": v,
            "width": round(1 + 5 * (dd["weight"] / wmax) ** 0.5, 1),
            "color": {"color": KIND_COLORS[dd["kind"]], "opacity": 0.55},
            "title": f"{u} — {v}: {dd['kind']} ({dd['weight']} olay)",
            "info": (f"<b>{u} — {v}</b><br>"
                     f"İlişki türü: <b style='color:{KIND_COLORS[dd['kind']]}'>"
                     f"{dd['kind']}</b> ({ACIKLAMA[dd['kind']]})<br>"
                     f"Birlikte geçtikleri olay sayısı: <b>{dd['weight']}</b>"),
        })
    _render(nodes, edges, height,
            hint="Düğümleri sürükleyin · ilişkiye tıklayın · "
                 "tekerlekle yakınlaştırın")


# ---------------------------------------------------------------
# SIFAT AĞI  (ana düğüm: sosyal grup, alt düğüm: sıfat-söylem)
# ---------------------------------------------------------------

# Sıfat değerine göre düğüm/çizgi rengi
DEGER_RENK = {"Olumlu": "#3E7C59", "Olumsuz": "#8C1D18",
              "Nötr": "#9A9287", "Karışık": "#C99700"}
GRUP_RENK = "#1F3B57"                     # sosyal grup ana düğümleri


def _baskin_deger(seri) -> str:
    """Olumlu/Olumsuz sayımına göre baskın değeri döndürür."""
    vc = seri.value_counts()
    olumlu, olumsuz = vc.get("Olumlu", 0), vc.get("Olumsuz", 0)
    if olumlu and olumsuz:
        return "Karışık" if olumlu == olumsuz else \
            ("Olumlu" if olumlu > olumsuz else "Olumsuz")
    if olumlu:
        return "Olumlu"
    if olumsuz:
        return "Olumsuz"
    return "Nötr"


def adjective_vis(df, min_count: int = 3, height=700):
    """Sosyal grup ↔ sıfat ağı: Tipler_Revize'deki 'Sıfat-Söylem'
    sütunundan, min_count ve üzeri geçen sıfatlar alt düğüm olur.
    Sıfat düğümü, baskın değerine göre yeşil/kırmızı boyanır."""
    s = df[["Sosyal Grup", "Sıfat-Söylem", "Sıfat Değeri"]].copy()
    # pandas 3: astype(str) NaN'ı korur → önce boş satırları at
    s = s.dropna(subset=["Sosyal Grup", "Sıfat-Söylem"])
    for c in ["Sosyal Grup", "Sıfat-Söylem"]:
        s[c] = s[c].astype(str).str.strip()
    s = s[~s["Sıfat-Söylem"].isin(["-", "", "nan", "None"])]
    s = s[~s["Sosyal Grup"].isin(["-", "", "nan", "None"])]

    # 'aziz' / 'Aziz' gibi yazım kopyalarını tek sıfatta birleştir
    s["key"] = s["Sıfat-Söylem"].str.lower()
    sik = s["key"].value_counts()
    s = s[s["key"].isin(sik[sik >= min_count].index)]
    if s.empty:
        _render([], [], height, hint="Bu eşikte gösterilecek sıfat yok")
        return
    # Ekranda gösterilecek yazım: o sıfatın en sık görülen hali
    ad = s.groupby("key")["Sıfat-Söylem"].agg(lambda x: x.mode().iat[0])

    nodes, edges = [], []
    for grup, g in s.groupby("Sosyal Grup"):
        nodes.append({
            "id": f"G:{grup}", "label": grup,
            "size": round(16 + 3 * len(g) ** 0.5, 1),
            "color": {"background": GRUP_RENK, "border": "#ffffff",
                      "highlight": {"background": GRUP_RENK,
                                    "border": "#4A4238"}},
            "font": {"size": 17},
            "title": f"{grup} — {len(g)} sıfat kaydı",
            "info": (f"<b>{grup}</b> (sosyal grup)<br>"
                     f"Eşiği geçen sıfat kaydı: <b>{len(g)}</b>"),
        })

    for key, a in s.groupby("key"):
        deger = _baskin_deger(a["Sıfat Değeri"])
        vc = a["Sıfat Değeri"].value_counts()
        dagilim = ", ".join(f"{k}: {v}" for k, v in vc.items())
        gruplar = ", ".join(sorted(a["Sosyal Grup"].unique()))
        nodes.append({
            "id": f"S:{key}", "label": ad[key],
            "size": round(9 + 2.2 * len(a) ** 0.5, 1),
            "shape": "dot",
            "color": {"background": DEGER_RENK[deger], "border": "#ffffff",
                      "highlight": {"background": DEGER_RENK[deger],
                                    "border": "#4A4238"}},
            "title": f"{ad[key]} ({deger}) — {len(a)} kez",
            "info": (f"<b>“{ad[key]}”</b> — "
                     f"<b style='color:{DEGER_RENK[deger]}'>{deger}</b> "
                     f"sıfat<br>Toplam {len(a)} kez geçiyor "
                     f"({dagilim})<br>"
                     f"Yakıştırıldığı gruplar: {gruplar}"),
        })

    for (grup, key), pair in s.groupby(["Sosyal Grup", "key"]):
        deger = _baskin_deger(pair["Sıfat Değeri"])
        edges.append({
            "from": f"G:{grup}", "to": f"S:{key}",
            "width": round(1 + 2.5 * len(pair) ** 0.5, 1),
            "color": {"color": DEGER_RENK[deger], "opacity": 0.55},
            "title": f"{grup} — “{ad[key]}”: {len(pair)} kez ({deger})",
            "info": (f"<b>{grup}</b> — <b>“{ad[key]}”</b><br>"
                     f"Bu grup için <b>{len(pair)}</b> kez kullanılmış<br>"
                     f"Değer: <b style='color:{DEGER_RENK[deger]}'>"
                     f"{deger}</b>"),
        })

    # Kopuk grup kümeleri dağılmasın: merkez çekimi yüksek, yaylar kısa
    _render(nodes, edges, height,
            hint="Lacivert: sosyal grup · yeşil/kırmızı: olumlu/olumsuz "
                 "sıfat · tıklayın",
            gravity=-3500, spring=90, central=1.2, min_scale=0.4)


# ---------------------------------------------------------------
# NESNE ALIŞVERİŞİ AĞI  (yönlü: veren → alan, ok uçlu)
# ---------------------------------------------------------------

# Eylemin yönü: bu eylemlerde nesnenin sahibi VEREN taraftır,
# diğerlerinde (Ganimet, Harac, Miras) karşı taraftan ALIR.
SAHIBI_VERIR = {"İsâr", "Gönderme", "Çeyiz", "Emanet"}


def object_vis(df, era: str = "Tümü", min_weight: int = 1, height=700):
    d = df if era == "Tümü" else df[df["Sultan"] == era]
    d = d.dropna(subset=["Sahibi", "Kime / Kimden"]).copy()
    for c in ["Sahibi", "Kime / Kimden", "Eylem", "Nesne"]:
        d[c] = d[c].astype(str).str.strip()
    d = d[d["Sahibi"] != d["Kime / Kimden"]]

    d["veren"] = d.apply(
        lambda r: r["Sahibi"] if r["Eylem"] in SAHIBI_VERIR
        else r["Kime / Kimden"], axis=1)
    d["alan"] = d.apply(
        lambda r: r["Kime / Kimden"] if r["Eylem"] in SAHIBI_VERIR
        else r["Sahibi"], axis=1)

    G = nx.DiGraph()
    for (veren, alan), rows in d.groupby(["veren", "alan"]):
        if len(rows) < min_weight:
            continue
        objs = rows["Nesne"].value_counts()
        liste = ", ".join(f"{o} ×{c}" if c > 1 else str(o)
                          for o, c in objs.head(15).items())
        if len(objs) > 15:
            liste += f" … (+{len(objs) - 15} tür daha)"
        eylem = ", ".join(f"{k} ({v})" for k, v in
                          rows["Eylem"].value_counts().items())
        G.add_edge(veren, alan, weight=len(rows),
                   info=(f"<b>Veren:</b> {veren} &nbsp;→&nbsp; "
                         f"<b>Alan:</b> {alan}<br>"
                         f"<b>{len(rows)} nesne:</b> {liste}<br>"
                         f"<span style='color:#8A8378'>Eylem türü: "
                         f"{eylem}</span>"),
                   title=f"{veren} → {alan}: {len(rows)} nesne")

    # 2 düğümlük kopuk adacıkları ele (ağın tamamı küçükse dokunma)
    und = G.to_undirected()
    comps = list(nx.connected_components(und))
    if comps and max(len(c) for c in comps) >= 3:
        for comp in comps:
            if len(comp) < 3:
                G.remove_nodes_from(comp)
    if len(G) == 0:
        _render([], [], height, hint="Bu filtreyle gösterilecek alışveriş yok")
        return

    sizes, deg = _node_sizes(G)
    wmax = max(d_["weight"] for *_, d_ in G.edges(data=True))

    nodes = []
    for n in G.nodes():
        renk = ERA_COLORS_SHORT.get(n, GRI)
        verdigi = G.out_degree(n, weight="weight")
        aldigi = G.in_degree(n, weight="weight")
        nodes.append({
            "id": n, "label": n, "size": round(sizes[n], 1),
            "color": {"background": renk, "border": "#ffffff",
                      "highlight": {"background": renk, "border": "#4A4238"}},
            "title": f"{n} — verdiği {verdigi}, aldığı {aldigi} nesne",
            "info": (f"<b>{n}</b><br>Verdiği nesne: <b>{verdigi}</b><br>"
                     f"Aldığı nesne: <b>{aldigi}</b>"),
        })

    edges = []
    for u, v, dd in G.edges(data=True):
        edges.append({
            "from": u, "to": v,
            "arrows": {"to": {"enabled": True, "scaleFactor": 0.7}},
            "width": round(1 + 5 * (dd["weight"] / wmax) ** 0.5, 1),
            "color": {"color": "#A08C6B", "opacity": 0.6},
            "title": dd["title"], "info": dd["info"],
        })
    _render(nodes, edges, height,
            hint="Ok yönü: veren → alan · bağlantıya tıklayın")
