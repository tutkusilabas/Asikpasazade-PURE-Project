import streamlit as st
from src.style import apply_theme, ERA_COLORS_SHORT
from src.data import load_nesneler
from src.charts import colored_bar, era_composition

st.set_page_config(page_title="Nesneler", layout="wide")
apply_theme()
df = load_nesneler()

st.title("Nesneler ve Yaşamları")

# Ana grafik: tüm dönemler bir arada (eski Fig 5-8'in modern hali)
norm = st.toggle("Yüzde olarak göster")
st.plotly_chart(era_composition(df, "Sultan", "Nesnenin Niteliği",
                normalize=norm,
                title="Nesne niteliklerinin dönemler boyunca değişimi"),
                use_container_width=True)

st.divider()

boyut = st.radio("İncele:", ["Nesnenin Niteliği", "Eylem"], horizontal=True)

# Bu boyutun TÜM dönemlerdeki en yüksek tekil değeri → ortak eksen sınırı
global_max = (df.groupby("Sultan")[boyut]
              .value_counts().max())

col1, col2 = st.columns(2)

with col1:
    sultan = st.selectbox("Padişah", df["Sultan"].astype(str).unique())
    d = df[df["Sultan"].astype(str) == sultan][boyut].value_counts()
    st.plotly_chart(colored_bar(d, f"{sultan} — {boyut} dağılımı",
                                x_max=global_max),
                    use_container_width=True)

with col2:
    kategori = st.selectbox("Kategori seç → padişahlara dağılımı:",
                            sorted(df[boyut].dropna().unique()))
    d2 = df[df[boyut] == kategori]["Sultan"].astype(str).value_counts()
    # Sağdaki grafik farklı bir şey ölçüyor (padişah dağılımı), onun kendi maksimumu
    kat_max = (df.groupby(boyut)["Sultan"]
               .value_counts().max())
    st.plotly_chart(colored_bar(d2, f"'{kategori}' — padişah dağılımı",
                                color_map=ERA_COLORS_SHORT, x_max=kat_max),
                    use_container_width=True)