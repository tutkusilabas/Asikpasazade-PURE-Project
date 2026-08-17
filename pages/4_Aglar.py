import streamlit as st
from src.style import apply_theme, ERA_ORDER_SHORT
from src.data import load_tipler, load_nesneler, load_faaliyetler
from src.netviz import character_vis, object_vis, adjective_vis

st.set_page_config(page_title="Ağlar", layout="wide")
apply_theme()

st.title("İlişki Ağları")
st.caption("Ağlarda düğümleri sürükleyebilir, tekerlek ya da sağ alttaki "
           "butonlarla yakınlaştırabilirsiniz. Bir bağlantıya tıklayınca "
           "ilişkinin ayrıntısı sol üstteki panelde açılır.")

tab1, tab2, tab3 = st.tabs(["Karakter Ağı", "Sıfatlar", "Nesne Alışverişi"])


# ---------------- TAB 1: Padişah - Yoldaş - Karşı Taraf ağı (interaktif)
with tab1:
    f = load_faaliyetler()
    # Yalnızca yoldaş/karşı taraf verisi girilmiş dönemler listelensin
    # (ör. Mehmed II ve Bayezid II bablarında bu sütunlar boş).
    iliskili = f[f[["Yoldaş", "Yoldaş 2. kişi", "Karşı Taraf"]]
                 .notna().any(axis=1)]
    donemler = ["Tümü"] + [e for e in ERA_ORDER_SHORT
                           if e in set(iliskili["Dönem"].dropna())]
    c1, c2 = st.columns([2, 3])
    era = c1.selectbox("Padişah dönemi", donemler)
    minw = c2.slider("En az kaç ortak olay olsun?", 1, 5, 1,
                     help="Kalabalığı azaltmak için nadir ilişkileri gizler.")
    st.caption("Yeşil çizgi yoldaşlık (müttefik), kırmızı çizgi karşı taraf "
               "(rakip), sarı çizgi hem dost hem düşman geçen çift — "
               "türü görmek için çizgiye tıklayın.")
    character_vis(f, era, minw)


# ---------------- TAB 2: Sosyal grup <-> sıfat ağı
with tab2:
    t = load_tipler()
    minadj = st.slider("Bir sıfatın ağa girmesi için en az kaç kez geçsin?",
                       2, 10, 3, key="sifat_min",
                       help="Kroniğin genelinde bu sayıdan az geçen "
                            "sıfatlar gösterilmez.")
    st.caption("Lacivert ana düğümler sosyal gruplar; çevrelerindeki alt "
               "düğümler o gruba yakıştırılan sıfatlar — yeşil olumlu, "
               "kırmızı olumsuz, gri nötr. Düğüm ya da bağlantıya "
               "tıklayınca ayrıntı panelde açılır.")
    adjective_vis(t, min_count=minadj)


# ---------------- TAB 3: Nesnelerin el değiştirme ağı (yönlü, interaktif)
with tab3:
    n = load_nesneler()
    donemler_n = ["Tümü"] + [e for e in ERA_ORDER_SHORT
                             if e in set(n["Sultan"].astype(str))]
    c1, c2 = st.columns([2, 3])
    era_n = c1.selectbox("Padişah dönemi", donemler_n, key="nesne_era")
    minw_n = c2.slider("En az kaç nesne el değiştirmiş olsun?", 1, 5,
                       2 if era_n == "Tümü" else 1, key="nesne_minw")
    st.caption("Ok, nesnenin gittiği yönü gösterir (veren → alan). "
               "Bağlantıya tıklayınca el değiştiren nesnelerin tam listesi "
               "ve eylem türleri panelde açılır.")
    object_vis(n, era_n, minw_n)
