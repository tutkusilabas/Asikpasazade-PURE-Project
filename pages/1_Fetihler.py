import streamlit as st
import plotly.express as px
from src.style import apply_theme, ERA_COLORS, ERA_ORDER, MAP_STYLE
from src.data import load_conquests
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

st.set_page_config(page_title="Fetihler", layout="wide")
apply_theme()
df = load_conquests()

st.title("Erken Osmanlı Fetihleri")

tab1, tab2, tab3 = st.tabs(["Dönem Haritası", "Kümülatif Genişleme", "Isı Haritası"])


def temiz_deger(value):
    if value is None or str(value).lower() in ["nan", "none", "nat", ""]:
        return "Bilinmiyor"
    return value


# ---------------- TAB 1: Dönem Haritası (Folium, beyaz zemin, Wikipedia yok)
with tab1:
    era = st.selectbox("Padişah dönemi", ERA_ORDER)
    d = df[df["Era"] == era].dropna(subset=["lat", "lon"]).copy()
    st.caption(f"{era} döneminde kayıtlı {len(d)} olay")

    m = folium.Map(
        location=[40.5, 29.0],
        zoom_start=5,
        # Carto artık API anahtarı istiyor ("API KEY REQUIRED" filigranı).
        # Esri açık-gri kanvas anahtarsız, ücretsiz ve sade açık zemin verir.
        tiles=("https://server.arcgisonline.com/ArcGIS/rest/services/"
               "Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"),
        attr="Esri — Light Gray Canvas",
    )
    marker_cluster = MarkerCluster().add_to(m)

    for _, row in d.iterrows():
        popup_html = f"""
        <div style="font-family: Georgia, serif; font-size: 15px;
                    width: 300px; line-height: 1.35;">
            <h3 style="margin-bottom: 10px;">Fetih Hakkında</h3>
            <b>Dönem:</b> {temiz_deger(row.get("Era"))}<br>
            <b>Sene:</b> {temiz_deger(row.get("Sene"))}<br>
            <b>Yerin Adı:</b> {temiz_deger(row.get("Yerin Adı"))}<br>
            <b>Olay:</b> {temiz_deger(row.get("Sonuc"))} {temiz_deger(row.get("Niyet"))}<br>
            <b>Osmanlı Lideri:</b> {temiz_deger(row.get("Ottoman leaders"))}<br>
            <b>Düşman Lideri:</b> {temiz_deger(row.get("Opponent leader"))}<br>
            <b>Yöntem:</b> {temiz_deger(row.get("Method"))}
        </div>
        """
        folium.Marker(
            location=[row["lat"], row["lon"]],
            popup=folium.Popup(popup_html, max_width=340),
            tooltip=temiz_deger(row.get("Yerin Adı")),
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(marker_cluster)

    # width yerine use_container_width → telefonda ekrana sığar, taşmaz
    st_folium(m, use_container_width=True, height=560, key="donem_harita")


# ---------------- TAB 2: Kümülatif Genişleme animasyonu
with tab2:
    st.caption("▶ Oynat'a bas ya da alttaki dönem şeridinden seç — "
               "alan, o dönem sonunda Osmanlı hakimiyetindeki bölgeyi gösterir.")
    from src.charts import expansion_animation
    st.plotly_chart(expansion_animation(df), use_container_width=True)


# ---------------- TAB 3: Isı Haritası (tek padişah seçimi, beyaz zemin)
with tab3:
    era3 = st.selectbox("Padişah dönemi", ERA_ORDER, key="isi_secim")
    d3 = df[df["Era"] == era3].dropna(subset=["lat", "lon"]).copy()

    # Yerin "büyüklüğü" için vekil: o yer TÜM kronikte kaç olaya konu
    # olmuş (İstanbul/Bursa gibi merkezler defalarca geçer). Yoğunluk
    # bu ağırlıkla ölçeklenir; radius da alansal görünüm için geniş.
    onem = df["Yerin Adı"].value_counts()
    d3["Önem"] = d3["Yerin Adı"].map(onem).fillna(1)

    st.caption(f"{era3} döneminde {len(d3)} yerleşim — yoğunluk, yerin "
               "kronikteki toplam olay sayısıyla (önemiyle) ağırlıklı")
    fig = px.density_map(d3, lat="lat", lon="lon", z="Önem", radius=55,
                         zoom=5, height=620, map_style=MAP_STYLE,
                         color_continuous_scale="YlOrRd", opacity=0.8,
                         hover_name="Yerin Adı",
                         hover_data={"Önem": True, "lat": False,
                                     "lon": False})
    fig.update_layout(coloraxis_colorbar=dict(title="Önem"))
    st.plotly_chart(fig, use_container_width=True)