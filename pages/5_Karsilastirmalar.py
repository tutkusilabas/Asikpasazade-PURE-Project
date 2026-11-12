import plotly.express as px
import streamlit as st

from src.llm_comparison import (
    BENCHMARK_CATEGORIES,
    CATEGORY_ORDER,
    MODEL_COLORS,
    MODEL_ORDER,
    benchmark_detail,
    benchmark_metrics,
    confusion_breakdown,
    ensemble_cumulative,
    falsepositive_membership,
    falsepositive_membership_items,
    gold_membership,
    gold_membership_items,
    record_counts,
)
from src.style import apply_theme


st.set_page_config(page_title="LLM Karşılaştırmaları", layout="wide")
apply_theme()

st.title("LLM Çıktı Karşılaştırmaları")
st.caption(
    "Aşıkpaşazade'nin ilk 20 bölümü için Claude Sonnet 5, GPT-4.1 mini ve "
    "Gemini 3.1 Flash-Lite çıktıları; iki ayrı altın veri seti referans alınarak "
    "karşılaştırılır. Model çıktıları aynıdır; yalnızca kıyaslanan referans değişir."
)


def render_comparison(refset: str, key: str) -> None:
    """Verilen altın referans setine (Eski / Modern) göre tüm karşılaştırma
    bölümünü çizer. key, sekmeler arasında benzersiz widget anahtarı sağlar."""

    # 1) Model çıktı hacmi (referanstan bağımsız — model çıktıları aynı)
    counts = record_counts()
    totals = counts.groupby("Model", observed=True)["Kayıt"].sum()
    cols = st.columns(3)
    for col, model in zip(cols, MODEL_ORDER):
        col.metric(f"{model} toplam kaydı", f"{int(totals.get(model, 0)):,}")

    st.subheader("Kategori bazında çıkarılan kayıtlar")
    count_fig = px.bar(
        counts, x="Kategori", y="Kayıt", color="Model", barmode="group", text="Kayıt",
        category_orders={"Kategori": CATEGORY_ORDER, "Model": MODEL_ORDER},
        color_discrete_map=MODEL_COLORS,
        labels={"Kayıt": "Çıkarılan kayıt sayısı"}, height=480,
    )
    count_fig.update_traces(textposition="outside", cliponaxis=False)
    count_fig.update_layout(xaxis_title="", legend_title="")
    st.plotly_chart(count_fig, width="stretch", key=f"{key}_count")

    # 2) Altın veriye göre başarı
    st.subheader(f"{refset} altın veri setine göre başarı")
    metric_label = st.radio(
        "Gösterilecek ölçüt", ["F1", "Duyarlılık", "Kesinlik"],
        horizontal=True, key=f"{key}_metric",
        help=(
            "Duyarlılık altın kayıtların ne kadarının bulunduğunu, kesinlik model "
            "çıktısının referansla ne kadar örtüştüğünü, F1 ise ikisinin dengesini "
            "gösterir."
        ),
    )
    metrics = benchmark_metrics(refset).copy()
    metrics["Skor"] = metrics[metric_label] * 100
    score_fig = px.bar(
        metrics, x="Kategori", y="Skor", color="Model", barmode="group", text="Skor",
        category_orders={"Kategori": BENCHMARK_CATEGORIES, "Model": MODEL_ORDER},
        color_discrete_map=MODEL_COLORS, labels={"Skor": f"{metric_label} (%)"}, height=480,
    )
    score_fig.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    score_fig.update_yaxes(range=[0, 105], ticksuffix="%")
    score_fig.update_layout(xaxis_title="", legend_title="")
    st.plotly_chart(score_fig, width="stretch", key=f"{key}_score")

    # 3) Modeller arası uyum ve birlikte kullanım
    st.divider()
    st.subheader("Modeller arası uyum ve birlikte kullanım")
    st.caption(
        "Grafikler o kategoride **hangi modellerin** doğruları bulduğunu, **yanlış "
        "çıkarımlarda** ne kadar örtüştüklerini ve **birlikte kullanıldıklarında** ne "
        "kazandırdıklarını gösterir. Her grafiğin kendi kategori seçimi vardır."
    )
    gold_category = st.selectbox(
        "Uyum grafikleri için kategori", BENCHMARK_CATEGORIES, index=0,
        key=f"{key}_gold_cat",
    )

    def _render_items(items, empty_note):
        if not items:
            st.info(empty_note)
            return
        st.markdown("\n".join(f"{i}. {value}" for i, value in enumerate(items, 1)))

    mem = gold_membership(gold_category, refset)
    fpm = falsepositive_membership(gold_category, refset)
    # İki grafik AYNI x ölçeğini paylaşsın; yoksa her grafik kendi maksimumuna
    # göre ölçeklenir ve soldaki 29 ile sağdaki 13 aynı uzunlukta görünür.
    _shared_max = max(int(mem["Kayıt"].max()) if len(mem) else 0,
                      int(fpm["Kayıt"].max()) if len(fpm) else 0)
    _shared_range = [0, _shared_max * 1.12 + 0.5]

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown("##### Doğruları hangi modeller buldu?")
        mem_fig = px.bar(
            mem, x="Kayıt", y="Kombinasyon", orientation="h", text="Kayıt", height=360,
            labels={"Kayıt": "Altın kayıt sayısı", "Kombinasyon": ""},
        )
        mem_fig.update_traces(marker_color=mem["Renk"], textposition="outside", cliponaxis=False)
        mem_fig.update_yaxes(categoryorder="array", categoryarray=mem["Kombinasyon"].tolist())
        mem_fig.update_xaxes(range=_shared_range)
        mem_fig.update_layout(showlegend=False, margin=dict(t=10, b=10))
        st.plotly_chart(mem_fig, width="stretch", key=f"{key}_mem")
        mem_label = st.selectbox(
            "Kayıtları görmek için grup seçin", options=mem["Kombinasyon"].tolist(),
            index=None, placeholder="Grup seçin…", key=f"{key}_mem_pick",
        )
        if mem_label:
            mem_items = gold_membership_items(gold_category, refset).get(mem_label, [])
            st.markdown(f"**{mem_label}** — {len(mem_items)} altın kayıt:")
            _render_items(mem_items, "Bu grupta kayıt yok.")

    with c_right:
        st.markdown("##### Yanlış / fazladan çıkarımları hangi modeller paylaşıyor?")
        fpm_fig = px.bar(
            fpm, x="Kayıt", y="Kombinasyon", orientation="h", text="Kayıt", height=360,
            labels={"Kayıt": "Referansta olmayan kayıt", "Kombinasyon": ""},
        )
        fpm_fig.update_traces(marker_color=fpm["Renk"], textposition="outside", cliponaxis=False)
        fpm_fig.update_yaxes(categoryorder="array", categoryarray=fpm["Kombinasyon"].tolist())
        fpm_fig.update_xaxes(range=_shared_range)
        fpm_fig.update_layout(showlegend=False, margin=dict(t=10, b=10))
        st.plotly_chart(fpm_fig, width="stretch", key=f"{key}_fpm")
        fpm_label = st.selectbox(
            "Kayıtları görmek için grup seçin", options=fpm["Kombinasyon"].tolist(),
            index=None, placeholder="Grup seçin…", key=f"{key}_fpm_pick",
        )
        if fpm_label:
            fpm_items = falsepositive_membership_items(gold_category, refset).get(fpm_label, [])
            st.markdown(f"**{fpm_label}** — {len(fpm_items)} fazladan kayıt:")
            _render_items(fpm_items, "Bu grupta kayıt yok.")

    # Her modelin tam tablosu
    st.divider()
    st.markdown("##### Her modelin tam tablosu")
    conf_category = st.selectbox(
        "Bu grafik için kategori", BENCHMARK_CATEGORIES, index=0, key=f"{key}_conf_cat",
    )
    conf = confusion_breakdown(conf_category, refset)
    conf_fig = px.bar(
        conf, x="Model", y="Sayı", color="Tür", barmode="stack", text="Sayı", height=420,
        category_orders={"Model": MODEL_ORDER,
                         "Tür": ["Doğru bulundu", "Kaçırıldı", "Fazladan / yanlış"]},
        color_discrete_map={"Doğru bulundu": "#2E7D32", "Kaçırıldı": "#8A8A8A",
                            "Fazladan / yanlış": "#8C1D18"},
        labels={"Sayı": "Kayıt sayısı"},
    )
    conf_fig.update_traces(textposition="inside")
    conf_fig.update_layout(xaxis_title="", legend_title="")
    st.plotly_chart(conf_fig, width="stretch", key=f"{key}_conf")

    # Modelleri birlikte kullanmanın kazancı (kümülatif)
    st.divider()
    st.markdown("##### Modelleri birlikte kullanmanın kazancı")
    ens_category = st.selectbox(
        "Bu grafik için kategori", BENCHMARK_CATEGORIES, index=0, key=f"{key}_ens_cat",
    )
    cum = ensemble_cumulative(ens_category, refset)
    total = int(cum["Toplam"].iloc[0])
    stage_order = cum.sort_values("Sıra")["Aşama"].drop_duplicates().tolist()
    cum_fig = px.bar(
        cum, x="Aşama", y="Sayı", color="Segment", height=460,
        category_orders={"Aşama": stage_order,
                         "Segment": ["Zaten bulunan", "Yeni eklenen"]},
        color_discrete_map={"Zaten bulunan": "#B7B0A3", "Yeni eklenen": "#2E7D32"},
        labels={"Sayı": "Bulunan altın kayıt", "Aşama": ""},
    )
    cum_fig.update_yaxes(range=[0, total + 2])
    cum_fig.update_layout(legend_title="", uniformtext_minsize=13, uniformtext_mode="show")
    cum_fig.add_hline(
        y=total, line_dash="dot", line_color="#8A8378",
        annotation_text=f"Toplam altın kayıt: {total}", annotation_position="top left",
    )
    for _, row in cum[cum["Segment"] == "Yeni eklenen"].iterrows():
        cum_fig.add_annotation(
            x=row["Aşama"], y=row["Kümülatif"], text=f"+{int(row['Eklenen'])} yeni",
            showarrow=False, yshift=12, textangle=0, font=dict(size=13, color="#2E5E4E"),
        )
    st.plotly_chart(cum_fig, width="stretch", key=f"{key}_cum")
    union_found = int(cum["Kümülatif"].max())
    best_single = int(cum[cum["Sıra"] == 0]["Kümülatif"].iloc[0])
    st.markdown(
        f"En iyi tek model **{stage_order[0]}** {total} kayıttan {best_single}'ini "
        f"buluyor. Diğer modeller eklendikçe kapsam **{union_found}**'e çıkıyor — yani "
        f"modelleri birlikte kullanmak **+{union_found - best_single} kayıt** "
        f"kazandırıyor. Her yeşil dilim, o modelin tek başına eklediği yeni kayıtlardır."
    )

    # Kayıt düzeyinde inceleme
    with st.expander("Altın veri eşleşmelerini kayıt düzeyinde incele"):
        left, right = st.columns(2)
        detail_category = left.selectbox(
            "Kategori", BENCHMARK_CATEGORIES, key=f"{key}_detail_cat",
        )
        detail_model = right.selectbox("Model", MODEL_ORDER, key=f"{key}_detail_model")
        details = benchmark_detail(detail_category, detail_model, refset).copy()
        details["Benzerlik"] = details["Benzerlik"].map(lambda v: f"%{v * 100:.0f}")
        st.dataframe(details, width="stretch", hide_index=True)


tab_old, tab_modern = st.tabs(
    ["Eski veri ile doğrulama", "Modern veri ile doğrulama"]
)
with tab_old:
    render_comparison("Eski", key="eski")
with tab_modern:
    render_comparison("Modern", key="modern")
