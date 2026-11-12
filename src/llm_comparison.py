"""İlk 20 bölüm için LLM çıktıları ile manuel veri karşılaştırması.

İki altın referans seti desteklenir:
- "Eski"   : 2023 elle çıkarılmış veri setleri (Tipler_Revize, nesneler, conquests…)
- "Modern" : gözden geçirilerek üretilen "Modern_" uzantılı veri setleri

Model çıktıları her iki sette de aynıdır; yalnızca kıyaslanan altın referans değişir.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

# Model çıktılarının kapsadığı bölüm sayısı (referanslar da buna göre kesilir)
CHAPTER_LIMIT = 20

# Altın referans setleri
REFERENCE_SETS = ["Eski", "Modern"]

# Kullanılan gerçek modeller (dosya adlarından)
MODEL_ORDER = ["Sonnet 5", "GPT-4.1 mini", "Gemini 3.1 Flash-Lite"]
MODEL_COLORS = {
    "Sonnet 5": "#B4552D",
    "GPT-4.1 mini": "#3E7C59",
    "Gemini 3.1 Flash-Lite": "#4A6B8A",
}

CATEGORY_ORDER = [
    "Figürler",
    "Yer Adları",
    "Olaylar",
    "Fetihler",
    "Özellikler",
    "Nesneler",
    "İlişkiler",
]

# Türkçe sayfalı (Sonnet, GPT) dosyalarda ortak sayfa eşlemesi
_TR_SHEETS = {
    "Figürler": "Figürler",
    "Yer Adları": "Yer Adları",
    "Olaylar": "Zaman Çizelgesi",
    "Fetihler": "Fetihler",
    "Özellikler": "Özellikler",
    "Nesneler": "Nesneler",
    "İlişkiler": "İlişkiler",
}

MODEL_SPECS = {
    "Sonnet 5": {
        "path": ROOT / "data/llm/ortak_agents_sonnet5_ilk20bolum.xlsx",
        "header": 3,
        "sheets": dict(_TR_SHEETS),
    },
    "GPT-4.1 mini": {
        "path": ROOT / "data/llm/ortak_agents_gpt41mini_ilk20bolum.xlsm",
        "header": 3,
        "sheets": dict(_TR_SHEETS),
    },
    "Gemini 3.1 Flash-Lite": {
        "path": ROOT / "data/llm/ortak_agents_gemini_3-1_flash-lite_ilk20bolum.xlsx",
        "header": 0,
        "sheets": {
            "Figürler": "person",
            "Yer Adları": "place",
            "Olaylar": "timeline",
            "Fetihler": "conquest",
            "Özellikler": "attribute",
            "Nesneler": "object",
            "İlişkiler": "relation",
        },
    },
}

# Kategori değeri için model başına sütun adı
VALUE_COLUMNS = {
    "Figürler": {"Sonnet 5": "Ad", "GPT-4.1 mini": "Ad", "Gemini 3.1 Flash-Lite": "name"},
    "Yer Adları": {
        "Sonnet 5": "Tarihî Ad",
        "GPT-4.1 mini": "Tarihî Ad",
        "Gemini 3.1 Flash-Lite": "name",
    },
    "Olaylar": {
        "Sonnet 5": "Olay Özeti",
        "GPT-4.1 mini": "Olay Özeti",
        "Gemini 3.1 Flash-Lite": "summary",
    },
    "Fetihler": {"Sonnet 5": "Yer", "GPT-4.1 mini": "Yer", "Gemini 3.1 Flash-Lite": "place"},
    "Özellikler": {
        "Sonnet 5": "Sıfat / Özellik",
        "GPT-4.1 mini": "Sıfat / Özellik",
        "Gemini 3.1 Flash-Lite": "adjective",
    },
    "Nesneler": {
        "Sonnet 5": "Nesne",
        "GPT-4.1 mini": "Nesne",
        "Gemini 3.1 Flash-Lite": "object_name",
    },
}

# İlişki (nesne aktarımı) için model başına sütun kümesi
RELATION_COLUMNS = {
    "Sonnet 5": ["Nesne", "Veren", "Alan", "Aktarım Türü"],
    "GPT-4.1 mini": ["Nesne", "Veren", "Alan", "Aktarım Türü"],
    "Gemini 3.1 Flash-Lite": ["object_name", "giver", "receiver", "object_type"],
}


_CHAR_MAP = str.maketrans(
    {
        "ı": "i", "İ": "i", "ñ": "n", "Ñ": "n", "ş": "s", "Ş": "s",
        "ğ": "g", "Ğ": "g", "ç": "c", "Ç": "c", "ö": "o", "Ö": "o",
        "ü": "u", "Ü": "u",
    }
)


def _clean_cell(value) -> str:
    if value is None or pd.isna(value):
        return ""
    text = str(value).strip()
    if text.lower() in {"", "-", "n/a", "na", "nan", "none", "null", "bilinmiyor"}:
        return ""
    return text


def normalize_text(value, category: str | None = None) -> str:
    """Osmanlıca/Türkçe imla ve biçim farklarını karşılaştırma için azaltır."""
    text = _clean_cell(value)
    if not text:
        return ""
    text = text.translate(_CHAR_MAP)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    text = text.replace("eynegol", "inegol").replace("bilecuk", "bilecik")
    text = text.replace("yinecesi", "yenicesi").replace("irıneni", "irmeni")
    text = text.replace("ertonrul", "ertugrul").replace("ertongrul", "ertugrul")
    text = text.replace("saru yatu", "sari yati").replace("sari yatu", "sari yati")
    text = re.sub(r"\s*\+\s*$", "", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [t for t in text.split() if t]

    if category == "Figürler":
        honorifics = {
            "gazi", "bey", "beg", "han", "sultan", "seyyid",
            "seyh", "pasa", "alp", "hatun", "hoca", "fakih",
        }
        tokens = [t for t in tokens if t not in honorifics]
    elif category in {"Yer Adları", "Fetihler"}:
        place_types = {
            "vilayeti", "vilayet", "hisari", "hisar", "kalesi", "kale",
            "dagi", "daglari", "tagi", "taglari", "koyu", "koy", "sehri",
            "sehir", "irmagi", "irmak", "nehri", "nehir", "ulkesi", "ulke",
            "ovasi", "ova", "bolgesi", "bolge",
        }
        tokens = [t for t in tokens if t not in place_types]

    return " ".join(tokens)


def _token_fuzzy(left: str, right: str) -> float:
    """Anlamlı sözcükleri (≥4 harf) tek tek en yakın karşılığıyla eşler ve
    ortalamasını alır. Böylece 'Tururoglı' ~ 'Derviş Tururoğlu' veya
    'Bayıcar' ~ 'Bayıncar Tatar' gibi imla/ek farkları yakalanır; 'bir',
    'kara' gibi kısa parçacıklar tek başına eşleşme tetikleyemez."""
    left_tokens = [t for t in left.split() if len(t) >= 4]
    right_tokens = [t for t in right.split() if len(t) >= 4]
    if not left_tokens or not right_tokens:
        return 0.0
    short, long = (
        (left_tokens, right_tokens)
        if len(left_tokens) <= len(right_tokens)
        else (right_tokens, left_tokens)
    )
    scores = [
        max(SequenceMatcher(None, token, other).ratio() for other in long)
        for token in short
    ]
    return sum(scores) / len(scores)


def _similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    if left == right:
        return 1.0
    left_tokens, right_tokens = set(left.split()), set(right.split())
    token_union = left_tokens | right_tokens
    intersection = left_tokens & right_tokens
    jaccard = len(intersection) / len(token_union) if token_union else 0.0
    # Örtme katsayısı: biri diğerinin alt kümesiyse (çok sözcüklü adlarda)
    overlap = 0.0
    if len(left_tokens) >= 2 and len(right_tokens) >= 2:
        overlap = len(intersection) / min(len(left_tokens), len(right_tokens))
    sequence = SequenceMatcher(None, left, right).ratio()
    token_fuzzy = _token_fuzzy(left, right)
    containment = 0.0
    if min(len(left), len(right)) >= 5 and (left in right or right in left):
        containment = 0.92
    return max(sequence, jaccard, overlap, token_fuzzy, containment)


def _threshold(category: str) -> float:
    return {
        "Olaylar": 0.58,
        "İlişkiler": 0.66,
        "Özellikler": 0.78,
        "Fetihler": 0.80,
        "Yer Adları": 0.80,
    }.get(category, 0.82)


def _column(df: pd.DataFrame, name: str) -> pd.Series:
    if name not in df.columns:
        return pd.Series(dtype="object")
    return df[name].map(_clean_cell)


@st.cache_data(show_spinner=False)
def load_model_tables() -> dict[str, dict[str, pd.DataFrame]]:
    tables: dict[str, dict[str, pd.DataFrame]] = {}
    for model, spec in MODEL_SPECS.items():
        tables[model] = {}
        for category, sheet in spec["sheets"].items():
            df = pd.read_excel(spec["path"], sheet_name=sheet, header=spec["header"])
            df.columns = [str(c).strip() for c in df.columns]
            tables[model][category] = df.dropna(how="all").reset_index(drop=True)
    return tables


def category_items(model: str, category: str) -> list[str]:
    df = load_model_tables()[model][category]
    if category == "İlişkiler":
        cols = [c for c in RELATION_COLUMNS[model] if c in df.columns]
        values = df[cols].apply(
            lambda row: " — ".join(v for v in row.map(_clean_cell) if v), axis=1
        )
    else:
        values = _column(df, VALUE_COLUMNS[category][model])
    return [value for value in values.tolist() if value]


def _unique_items(values: list[str], category: str) -> dict[str, str]:
    unique: dict[str, str] = {}
    for value in values:
        key = normalize_text(value, category)
        if key and key not in unique:
            unique[key] = value
    return unique


@st.cache_data(show_spinner=False)
def record_counts() -> pd.DataFrame:
    rows = []
    for model in MODEL_ORDER:
        for category in CATEGORY_ORDER:
            items = category_items(model, category)
            rows.append(
                {
                    "Model": model,
                    "Kategori": category,
                    "Kayıt": len(items),
                    "Benzersiz": len(_unique_items(items, category)),
                }
            )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------
# ALTIN REFERANSLAR (Eski / Modern)
# ---------------------------------------------------------------

def _le_limit(df: pd.DataFrame, col: str) -> pd.DataFrame:
    return df[pd.to_numeric(df[col], errors="coerce").le(CHAPTER_LIMIT)]


def _relation_triples(sahibi, nesne, kime) -> list[str]:
    return [
        " — ".join(part for part in triple if part)
        for triple in zip(sahibi.map(_clean_cell), nesne.map(_clean_cell), kime.map(_clean_cell))
        if triple[0] and triple[2]
    ]


def _toponyms_from(places: list[str], mekan: pd.Series) -> list[str]:
    mekan_clean = (
        mekan.map(_clean_cell)
        .str.replace(r"\s*\(kuruluş yöresi\)", "", regex=True)
        .str.strip()
    )
    return [v for v in (places + mekan_clean.tolist()) if v]


def _col_pairs(df, orig_col: str, modern_col: str) -> list[tuple[str, str]]:
    """Satır satır (özgün, günümüz-TR) çifti. Özgün boşsa satır atlanır;
    günümüz-TR boşsa ikinci eleman '' olur."""
    orig = df[orig_col].map(_clean_cell) if orig_col in df.columns else pd.Series([])
    modern = df[modern_col].map(_clean_cell) if modern_col in df.columns else pd.Series([])
    out = []
    for o, m in zip(list(orig), list(modern)):
        if o:
            out.append((o, m))
    return out


def _singles(values) -> list[tuple[str, str]]:
    """İkinci biçimi olmayan (tek biçim) kayıtlar."""
    return [(v, "") for v in values if v]


@st.cache_data(show_spinner=False)
def _pairs_old() -> dict[str, list[tuple[str, str]]]:
    tipler = pd.read_excel(ROOT / "data/Tipler_Revize.xlsx")
    tipler.columns = tipler.columns.map(lambda c: str(c).strip())
    tipler = _le_limit(tipler, "Bab")

    nesneler = pd.read_excel(ROOT / "data/nesneler.xlsx")
    nesneler.columns = nesneler.columns.map(lambda c: str(c).strip())
    nesneler = _le_limit(nesneler, "Bâb")

    fetihler = pd.read_excel(ROOT / "data/conquests.xlsx")
    fetihler.columns = fetihler.columns.map(lambda c: str(c).strip())
    fetihler = _le_limit(fetihler, "Bab")

    faaliyet = pd.read_excel(ROOT / "data/dataset.xlsx", sheet_name="faaliyetler yeni")
    faaliyet.columns = faaliyet.columns.map(lambda c: str(c).strip())
    faaliyet = _le_limit(faaliyet, "Bab")

    conquest_places = fetihler["Yerin Adı"].map(_clean_cell).tolist()
    return {
        "Figürler": _singles(tipler["Kişi"].map(_clean_cell).tolist()),
        "Yer Adları": _singles(_toponyms_from(conquest_places, faaliyet["Mekan"])),
        "Fetihler": _singles(conquest_places),
        "Özellikler": _singles(tipler["Sıfat-Söylem"].map(_clean_cell).tolist()),
        "Nesneler": _singles(nesneler["Nesne"].map(_clean_cell).tolist()),
        "İlişkiler": _singles(_relation_triples(
            nesneler["Sahibi"], nesneler["Nesne"], nesneler["Kime / Kimden"])),
    }


@st.cache_data(show_spinner=False)
def _pairs_modern() -> dict[str, list[tuple[str, str]]]:
    # Figürler + Özellikler golü: kullanıcının düzeltilmiş kontrol dosyası.
    # Gerçek başlık 2. satırda (header=1); 1. satır Excel-tablo artığı.
    # Tek biçim (Günümüz-TR ikinci sütunu yok) → _singles ile tek biçim eşleşme.
    figur = pd.read_excel(ROOT / "data/Tipler_Revize_duzeltilmis.xlsx",
                          sheet_name="Sheet1_Düzeltilmiş", header=1)
    figur.columns = figur.columns.map(lambda c: str(c).strip())
    figur = _le_limit(figur, "Bab")

    yer = pd.read_excel(ROOT / "data/Modern_Ilk_20_Bolum_Yer_Isimleri.xlsx")
    yer.columns = yer.columns.map(lambda c: str(c).strip())
    yer = _le_limit(yer, "Bab")

    fetih = pd.read_excel(ROOT / "data/Modern_Ilk_20_Bolum_Fetihler.xlsx")
    fetih.columns = fetih.columns.map(lambda c: str(c).strip())
    fetih = _le_limit(fetih, "Bab")

    nesne = pd.read_excel(ROOT / "data/Modern_Ilk_20_Bolum_Nesneler_Ilişkiler.xlsx",
                          sheet_name="Nesneler 1-20")
    nesne.columns = nesne.columns.map(lambda c: str(c).strip())
    nesne = _le_limit(nesne, "Bâb")

    # Özgün + günümüz-TR biçimlerinin İKİSİ de kabul edilir; model bir vasfı
    # farklı (eş anlamlı) kelimeyle yazsa da altın kaydın modern biçmine eşleşir.
    return {
        "Figürler": _singles(figur["Kişi"].map(_clean_cell).tolist()),
        "Yer Adları": _col_pairs(yer, "Yer ismi (eski dil)",
                                 "Yer ismi (günümüz Türkçesiyle)"),
        "Fetihler": _singles(fetih["Yerin Adı"].map(_clean_cell).tolist()),
        "Özellikler": _singles(figur["Sıfat-Söylem"].map(_clean_cell).tolist()),
        "Nesneler": _singles(nesne["Nesne"].map(_clean_cell).tolist()),
        "İlişkiler": _singles(_relation_triples(
            nesne["Sahibi"], nesne["Nesne"], nesne["Kime / Kimden"])),
    }


def _reference_pairs(refset: str) -> dict[str, list[tuple[str, str]]]:
    return _pairs_modern() if refset == "Modern" else _pairs_old()


def load_manual_references(refset: str) -> dict[str, list[str]]:
    """Yalnız birincil (özgün) biçimler — kayıt sayımı ve tekilleştirme için."""
    return {cat: [p for p, _ in pairs]
            for cat, pairs in _reference_pairs(refset).items()}


def _build_reference(category: str, refset: str):
    """Altın referansı iki biçimle kurar:
    reference = {anahtar: görünen ad}, ref_forms = {anahtar: kabul edilen
    normalize biçimler kümesi (özgün + varsa günümüz-TR)}. Bir model kaydı bu
    biçimlerden HERHANGİ birine benziyorsa o altın kayıt yakalanmış sayılır."""
    reference: dict[str, str] = {}
    ref_forms: dict[str, set] = {}
    for primary, alt in _reference_pairs(refset)[category]:
        pkey = normalize_text(primary, category)
        if not pkey:
            continue
        if pkey not in reference:
            reference[pkey] = primary
            ref_forms[pkey] = {pkey}
        if alt:
            akey = normalize_text(alt, category)
            if akey:
                ref_forms[pkey].add(akey)
    return reference, ref_forms


# Altın referansı olan (kıyaslanabilen) kategoriler
BENCHMARK_CATEGORIES = [
    "Figürler",
    "Yer Adları",
    "Fetihler",
    "Özellikler",
    "Nesneler",
    "İlişkiler",
]


def _greedy_match(
    reference: dict[str, str], predicted: dict[str, str], category: str,
    ref_forms: dict[str, set] | None = None,
) -> list[dict]:
    """ref_forms verilirse her altın kayıt birden çok kabul edilen biçim taşır
    (özgün + günümüz-TR); model kaydı bunlardan HERHANGİ birine benziyorsa eşleşir."""
    candidates = []
    for ref_key, ref_value in reference.items():
        forms = ref_forms[ref_key] if ref_forms else (ref_key,)
        for pred_key, pred_value in predicted.items():
            score = max(_similarity(form, pred_key) for form in forms)
            if score >= _threshold(category):
                candidates.append((score, ref_key, pred_key, ref_value, pred_value))
    candidates.sort(reverse=True)
    used_ref, used_pred, matches = set(), set(), []
    for score, ref_key, pred_key, ref_value, pred_value in candidates:
        if ref_key in used_ref or pred_key in used_pred:
            continue
        used_ref.add(ref_key)
        used_pred.add(pred_key)
        matches.append(
            {
                "Manuel kayıt": ref_value,
                "Model kaydı": pred_value,
                "Benzerlik": score,
                "ref_key": ref_key,
                "pred_key": pred_key,
            }
        )
    return matches


@st.cache_data(show_spinner=False)
def benchmark_metrics(refset: str) -> pd.DataFrame:
    rows = []
    for category in load_manual_references(refset):
        reference, ref_forms = _build_reference(category, refset)
        for model in MODEL_ORDER:
            predicted = _unique_items(category_items(model, category), category)
            matches = _greedy_match(reference, predicted, category, ref_forms)
            true_positive = len(matches)
            precision = true_positive / len(predicted) if predicted else 0.0
            recall = true_positive / len(reference) if reference else 0.0
            f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
            rows.append(
                {
                    "Model": model,
                    "Kategori": category,
                    "Eşleşen": true_positive,
                    "Model benzersiz": len(predicted),
                    "Manuel benzersiz": len(reference),
                    "Kesinlik": precision,
                    "Duyarlılık": recall,
                    "F1": f1,
                }
            )
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def benchmark_detail(category: str, model: str, refset: str) -> pd.DataFrame:
    reference, ref_forms = _build_reference(category, refset)
    predicted = _unique_items(category_items(model, category), category)
    matches = _greedy_match(reference, predicted, category, ref_forms)
    by_reference = {match["ref_key"]: match for match in matches}
    rows = []
    for ref_key, ref_value in reference.items():
        match = by_reference.get(ref_key)
        rows.append(
            {
                "Durum": "Yakalandı" if match else "Kaçırıldı",
                "Manuel kayıt": ref_value,
                "Model kaydı": match["Model kaydı"] if match else "—",
                "Benzerlik": match["Benzerlik"] if match else 0.0,
            }
        )
    return pd.DataFrame(rows).sort_values(
        ["Durum", "Benzerlik", "Manuel kayıt"], ascending=[False, False, True]
    )


# ---------------------------------------------------------------
# Altın veri temelli uyum analizleri
# ---------------------------------------------------------------

@st.cache_data(show_spinner=False)
def _gold_match_sets(category: str, refset: str) -> dict:
    reference, ref_forms = _build_reference(category, refset)
    per_model: dict[str, dict] = {}
    for model in MODEL_ORDER:
        predicted = _unique_items(category_items(model, category), category)
        matches = _greedy_match(reference, predicted, category, ref_forms)
        matched_pred = {m["pred_key"] for m in matches}
        per_model[model] = {
            "found_ref": {m["ref_key"] for m in matches},
            "false_pos": {
                key: value for key, value in predicted.items() if key not in matched_pred
            },
        }
    return {"reference": reference, "models": per_model}


def _combo_label(models: tuple) -> str:
    n = len(models)
    if n == 0:
        return "Hiçbiri"
    if n == len(MODEL_ORDER):
        return "Üçü de"
    if n == 1:
        return f"Yalnız {models[0]}"
    return " + ".join(models)


_COMBO_COLORS = {3: "#2E7D32", 2: "#7CB342", 1: "#C99700", 0: "#8C1D18"}


@st.cache_data(show_spinner=False)
def gold_membership(category: str, refset: str) -> pd.DataFrame:
    data = _gold_match_sets(category, refset)
    reference, models = data["reference"], data["models"]
    counter: Counter[tuple] = Counter()
    for ref_key in reference:
        combo = tuple(m for m in MODEL_ORDER if ref_key in models[m]["found_ref"])
        counter[combo] += 1
    rows = []
    for combo, n in counter.items():
        if n == 0:
            continue
        rows.append(
            {
                "Kombinasyon": _combo_label(combo),
                "Model sayısı": len(combo),
                "Kayıt": n,
                "Renk": _COMBO_COLORS[len(combo)],
            }
        )
    frame = pd.DataFrame(rows)
    return frame.sort_values(["Model sayısı", "Kayıt"], ascending=[True, True]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def gold_membership_items(category: str, refset: str) -> dict[str, list[str]]:
    data = _gold_match_sets(category, refset)
    reference, models = data["reference"], data["models"]
    groups: dict[str, list[str]] = defaultdict(list)
    for ref_key, ref_value in reference.items():
        combo = tuple(m for m in MODEL_ORDER if ref_key in models[m]["found_ref"])
        groups[_combo_label(combo)].append(ref_value)
    return {label: sorted(values) for label, values in groups.items()}


def _cluster_false_positives(category: str, refset: str) -> list[dict]:
    data = _gold_match_sets(category, refset)
    fp = {model: data["models"][model]["false_pos"] for model in MODEL_ORDER}
    clusters: list[dict] = []
    for model in MODEL_ORDER:
        for key, value in fp[model].items():
            placed = False
            for cluster in clusters:
                if model in cluster["members"]:
                    continue
                if any(
                    _similarity(key, other) >= _threshold(category)
                    for other in cluster["keys"].values()
                ):
                    cluster["members"][model] = value
                    cluster["keys"][model] = key
                    placed = True
                    break
            if not placed:
                clusters.append({"members": {model: value}, "keys": {model: key}})
    return clusters


@st.cache_data(show_spinner=False)
def falsepositive_membership(category: str, refset: str) -> pd.DataFrame:
    clusters = _cluster_false_positives(category, refset)
    counter: Counter[tuple] = Counter()
    for cluster in clusters:
        combo = tuple(m for m in MODEL_ORDER if m in cluster["members"])
        counter[combo] += 1
    rows = []
    for combo, n in counter.items():
        rows.append(
            {
                "Kombinasyon": _combo_label(combo),
                "Model sayısı": len(combo),
                "Kayıt": n,
                "Renk": _COMBO_COLORS[len(combo)],
            }
        )
    frame = pd.DataFrame(rows)
    return frame.sort_values(["Model sayısı", "Kayıt"], ascending=[True, True]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def falsepositive_membership_items(category: str, refset: str) -> dict[str, list[str]]:
    clusters = _cluster_false_positives(category, refset)
    groups: dict[str, list[str]] = defaultdict(list)
    for cluster in clusters:
        combo = tuple(m for m in MODEL_ORDER if m in cluster["members"])
        variants = list(dict.fromkeys(cluster["members"].values()))
        label_value = variants[0] if len(variants) == 1 else " / ".join(variants)
        groups[_combo_label(combo)].append(label_value)
    return {label: sorted(values) for label, values in groups.items()}


@st.cache_data(show_spinner=False)
def confusion_breakdown(category: str, refset: str) -> pd.DataFrame:
    metrics = benchmark_metrics(refset)
    subset = metrics[metrics["Kategori"] == category]
    rows = []
    for _, row in subset.iterrows():
        tp = int(row["Eşleşen"])
        fn = int(row["Manuel benzersiz"]) - tp
        fp = int(row["Model benzersiz"]) - tp
        rows.append({"Model": row["Model"], "Tür": "Doğru bulundu", "Sayı": tp})
        rows.append({"Model": row["Model"], "Tür": "Kaçırıldı", "Sayı": fn})
        rows.append({"Model": row["Model"], "Tür": "Fazladan / yanlış", "Sayı": fp})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def ensemble_cumulative(category: str, refset: str) -> pd.DataFrame:
    """Modeller tek tek eklendikçe altın kapsamının büyümesi (kümülatif)."""
    data = _gold_match_sets(category, refset)
    reference, models = data["reference"], data["models"]
    total = len(reference)
    found = {model: models[model]["found_ref"] for model in MODEL_ORDER}
    order = sorted(MODEL_ORDER, key=lambda m: len(found[m]), reverse=True)

    rows: list[dict] = []
    covered: set = set()
    label = ""
    for index, model in enumerate(order):
        previous = len(covered)
        added = len(found[model] - covered)
        covered |= found[model]
        label = model if index == 0 else f"{label} + {model}"
        rows.append(
            {"Aşama": label, "Sıra": index, "Segment": "Zaten bulunan",
             "Sayı": previous, "Eklenen": added, "Kümülatif": len(covered), "Toplam": total}
        )
        rows.append(
            {"Aşama": label, "Sıra": index, "Segment": "Yeni eklenen",
             "Sayı": added, "Eklenen": added, "Kümülatif": len(covered), "Toplam": total}
        )
    return pd.DataFrame(rows)
