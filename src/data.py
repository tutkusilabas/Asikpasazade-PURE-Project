"""
Veri katmanı: her veri seti için tek yükleyici fonksiyon.
Kural: sayfalar HAM dosya okumaz; ne lazımsa buradan alır.
Böylece temizlik kuralları tüm sitede aynıdır.
"""
import pandas as pd
import streamlit as st
from src.style import ERA_ORDER

# @st.cache_data = fonksiyon ilk çağrıda çalışır, sonuç bellekte
# tutulur; widget her oynadığında Excel yeniden AÇILMAZ.
# (Eski Panel sitesinin yavaşlığının panzehiri.)

@st.cache_data
def load_conquests() -> pd.DataFrame:
    """Fetihler: data/data.csv (228 olay, 10 dönem, lat/lon hazır)."""
    df = pd.read_csv("data/data.csv")
    df.columns = df.columns.str.strip()          # sinsi baştaki/sondaki boşluklar

    # Eksik değer politikası
    df["Opponent leader"] = df["Opponent leader"].fillna("Bilinmiyor")
    df["Sene"] = df["Sene"].fillna("Bilinmiyor")

    # "685-M. 1286" gibi karışık metinden 4 haneli miladi yılı çek
    df["Yil"] = pd.to_numeric(
        df["Sene"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce")

    # Era'yı SIRALI kategori yap → groupby/grafik çıktıları
    # otomatik kronolojik sıralanır, "Murad II" < "Mehmed II" karşılaştırması çalışır
    df["Era"] = pd.Categorical(df["Era"].str.strip(),
                               categories=ERA_ORDER, ordered=True)

    # 1/0 → okunur etiket (hover ve legend'da "1" yazmasın)
    df["Sonuc"] = df["Success"].astype(str).map(
        {"1": "Başarılı", "0": "Başarısız"})

    df["Method"] = df["Method"].astype(str).str.strip().str.capitalize()

    # Koordinatı olmayan satır haritaya giremez
    return df.dropna(subset=["lat", "lon"])


@st.cache_data
def load_tipler() -> pd.DataFrame:
    """Aktörler/sıfatlar: data/Tipler_Revize.xlsx (955 kayıt)."""
    df = pd.read_excel("data/Tipler_Revize.xlsx")
    df.columns = df.columns.str.strip()
    df["Padişah Dönemi"] = df["Padişah Dönemi"].str.strip()
    df = df[~df["Sosyal Grup"].astype(str).str.strip().isin(["-", "", "n/a", "None"])]


    # Kirli etiket seti {Olumlu, Olumsuz, Nötr, nötr, n, -} → 3 temiz sınıf
    df["Sıfat Değeri"] = (df["Sıfat Değeri"].astype(str).str.strip()
                          .str.capitalize()
                          .replace({"N": "Nötr", "-": "Nötr", "Nan": pd.NA}))
    return df


# dataset.xlsx'teki Osmanlıca imlalı padişah adları → sitede kullanılan
# kısa dönem adları (ERA_ORDER_SHORT ile aynı). Bab aralıkları kronolojiyi
# doğrular: Osmân Gāzi 2-28, Orhan 28-41, ... Sultan Beyazid 156-165.
PADISAH_TO_ERA = {
    "?(Ertuğrul Gazi)": "Ertuğrul Gazi",
    "?(Süleyman Şah)":  "Ertuğrul Gazi",
    "Osmân Gāzi":       "Osman Gazi",
    "Orhan Gāzi":       "Orhan Gazi",
    "Murâd Han-ı Gāzi": "Murad I",
    "Bâyezıd Hân":      "Bayezid I",
    "Fetret Devri":     "Fetret",
    "Sultân Muhammed":  "Mehmed I",
    "Sultân Murâd":     "Murad II",
    "Sultan Mehmed":    "Mehmed II",
    "Sultan Beyazid":   "Bayezid II",
}


@st.cache_data
def load_faaliyetler() -> pd.DataFrame:
    """Faaliyetler: dataset.xlsx 'faaliyetler yeni' sayfası (630 olay).
    Karakter ağı için Padişah–Yoldaş–Karşı Taraf üçlüsü kullanılır."""
    df = pd.read_excel("data/dataset.xlsx", sheet_name="faaliyetler yeni")
    df.columns = df.columns.str.strip()
    df["Padişah"] = df["Padişah"].astype(str).str.strip()
    df["Dönem"] = df["Padişah"].map(PADISAH_TO_ERA)

    # Kişi sütunları: boşluk kırp, boş/soru işaretli değerleri at
    for c in ["Yoldaş", "Yoldaş 2. kişi", "Karşı Taraf"]:
        df[c] = (df[c].astype(str).str.strip()
                 .replace({"nan": pd.NA, "": pd.NA, "-": pd.NA, "?": pd.NA}))
    return df.dropna(subset=["Dönem"])


@st.cache_data
def load_nesneler() -> pd.DataFrame:
    """Nesneler: data/nesneler.xlsx (678 kayıt)."""
    df = pd.read_excel("data/nesneler.xlsx")
    df.columns = df.columns.str.strip()
    df["Sultan"] = df["Sultan"].str.strip()
    df["Nesnenin Niteliği"] = df["Nesnenin Niteliği"].str.strip()
    df["Eylem"] = df["Eylem"].str.strip()
    return df.dropna(subset=["Sultan"])