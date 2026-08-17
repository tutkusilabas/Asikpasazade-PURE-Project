import streamlit as st
import pandas as pd
from src.style import apply_theme, ERA_COLORS_SHORT, ERA_ORDER_SHORT
from src.data import load_tipler
from src.charts import colored_bar, diverging_sentiment

st.set_page_config(page_title="Tipler", layout="wide")
apply_theme()
df = load_tipler()

st.title("Aktörler ve Sıfatlar")

# 1) Dönemlere göre kayıt yoğunluğu (eski Fig 17 stili, dönem renkleriyle)
d = df["Padişah Dönemi"].astype(str).value_counts()
d = d.reindex([e for e in ERA_ORDER_SHORT if e in d.index])
st.plotly_chart(colored_bar(d, "Dönemlere göre aktör/sıfat kayıtları",
                            color_map=ERA_COLORS_SHORT),
                use_container_width=True)

# 2) Olumlu / Olumsuz ayrışan grafik (eski Fig 11'in güçlü hali)
st.plotly_chart(diverging_sentiment(df, order=ERA_ORDER_SHORT),
                use_container_width=True)

# 3) Sosyal gruplar (eski Fig 12 stili, çok renkli)
st.divider()
g = df["Sosyal Grup"].value_counts()
g = g[g >= 3]
st.plotly_chart(colored_bar(g, "Sosyal gruplara yapılan atıflar"),
                use_container_width=True)