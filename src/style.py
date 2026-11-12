"""
Görsel kimlik: renkler, sıralama, Plotly teması.
Renk veya font değişikliği SADECE bu dosyadan yapılır.
"""
import plotly.io as pio
import plotly.graph_objects as go
import streamlit as st

# Telefonda açıldığında bozulmayı önleyen responsive CSS. Her sayfa
# apply_theme() çağırdığı için otomatik uygulanır.
_MOBILE_CSS = """
<style>
/* Hiçbir öğe ekranı aşıp yatay kaydırma yaratmasın */
[data-testid="stAppViewContainer"] { overflow-x: hidden; }
/* Gömülü iframe'ler (Folium haritası, vis.js ağı) ekrana sığsın */
iframe { max-width: 100% !important; }
img, .js-plotly-plot, .plotly, .stPlotlyChart { max-width: 100% !important; }

@media (max-width: 640px) {
  /* Dar ekranda kenar boşluklarını küçült */
  .block-container { padding-left: 0.9rem !important; padding-right: 0.9rem !important;
                     padding-top: 3rem !important; }
  /* Yan yana kolonları alt alta diz (grafikler ezilmesin) */
  [data-testid="stColumn"] { min-width: 100% !important; flex: 1 1 100% !important; }
  /* Başlıklar taşmasın */
  h1 { font-size: 1.7rem !important; line-height: 1.2 !important; }
  h2 { font-size: 1.3rem !important; }
}
</style>
"""

# ---------------------------------------------------------------
# 1) KRONOLOJİK DÖNEM SIRASI
#    data.csv'deki "Era" değerleriyle BİREBİR aynı yazılmalı.
#    Grafiklerde alfabetik değil, tarihsel sıra bununla sağlanır.
# ---------------------------------------------------------------
ERA_ORDER = [
    "Ertuğrul Gazi",
    "Osman Gazi",
    "Orhan Gazi",
    "Murad I (Hüdavendigar)",
    "Bayezid I (Yıldırım)",
    "Fetret Dönemi",
    "Mehmed I (Çelebi)",
    "Murad II",
    "Mehmed II (Fatih)",
    "Bayezid II",
]

# ---------------------------------------------------------------
# 2) DÖNEM → RENK EŞLEMESİ
#    Bir dönem haritada hangi renkse çubukta da o renk.
#    Fetret gri = kriz dönemi görsel olarak da "soluk".
# ---------------------------------------------------------------
ERA_COLORS = {
    "Ertuğrul Gazi":          "#7A5C2E",
    "Osman Gazi":             "#8C1D18",
    "Orhan Gazi":             "#B4552D",
    "Murad I (Hüdavendigar)": "#C99700",
    "Bayezid I (Yıldırım)":   "#4A6B8A",
    "Fetret Dönemi":          "#8A8A8A",
    "Mehmed I (Çelebi)":      "#3E7C59",
    "Murad II":               "#2E5E4E",
    "Mehmed II (Fatih)":      "#1F3B57",
    "Bayezid II":             "#5D4A7E",
}

# Başarılı/Başarısız için sabit ikili (haritada yeşil/kırmızı)
SONUC_COLORS = {"Başarılı": "#3E7C59", "Başarısız": "#8C1D18"}

# Tek seride kullanılacak vurgu rengi (nesne/tip çubukları vb.)
ACCENT = "#8C1D18"

# Tüm haritalarda tek taban stil.
# NOT: Carto (carto-positron) artık basemap karoları için API anahtarı
# istiyor → "API KEY REQUIRED" filigranı çıkıyordu. OpenStreetMap anahtarsız
# ve ücretsiz çalışır.
MAP_STYLE = "open-street-map"

# ---------------------------------------------------------------
# 3) PLOTLY TEMASI
#    Her sayfanın başında apply_theme() çağrılır;
#    sonrasında üretilen HER grafik bu görünümü otomatik giyer.
# ---------------------------------------------------------------
def apply_theme():
    pio.templates["osmanli"] = go.layout.Template(layout=dict(
        font=dict(family="Source Sans 3, sans-serif",
                  size=14, color="#2B2B2B"),
        title=dict(font=dict(size=19), x=0, xanchor="left"),
        colorway=list(ERA_COLORS.values()),
        paper_bgcolor="white",
        plot_bgcolor="white",
        xaxis=dict(showgrid=False, showline=True,
                   linecolor="#D8D2C4", zeroline=False),
        yaxis=dict(showgrid=True, gridcolor="#EFEBE2", zeroline=False),
        margin=dict(l=50, r=20, t=70, b=50),
        hoverlabel=dict(bgcolor="white", font_size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, title=""),
    ))
    pio.templates.default = "osmanli"
    st.markdown(_MOBILE_CSS, unsafe_allow_html=True)   # telefonda bozulmayı önle

# Nesneler/Tipler'deki kısa dönem adları için renkler (aynı palet)
ERA_COLORS_SHORT = {
    "Pre-Osman":     "#B7A27A",
    "Ertuğrul Gazi": "#7A5C2E",
    "Osman Gazi":    "#8C1D18",
    "Orhan Gazi":    "#B4552D",
    "Murad I":       "#C99700",
    "Bayezid I":     "#4A6B8A",
    "Fetret":        "#8A8A8A",
    "Mehmed I":      "#3E7C59",
    "Murad II":      "#2E5E4E",
    "Mehmed II":     "#1F3B57",
    "Bayezid II":    "#5D4A7E",
}
ERA_ORDER_SHORT = list(ERA_COLORS_SHORT)

# Kategorik grafikler için canlı palet (nesne nitelikleri, sosyal gruplar...)
import plotly.express as _px
PALETTE = _px.colors.qualitative.Bold