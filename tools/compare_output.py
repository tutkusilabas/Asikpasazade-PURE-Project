#!/usr/bin/env python3
"""Bir model çıktı Excel'ini (export_excel_book.py ürünü) elimizdeki altın
(gold) veriyle karşılaştırır ve her kategori için Kesinlik/Duyarlılık/F1 basar.

App'i açmadan, terminalden Claude (ya da başka model) çıktısını gold'a karşı ölçer.
App'in KENDİ eşleştirme mantığını (dual-form, eşikler, normalize) kullanır.

Kullanım (PURE_Asikpasazade klasöründen):
  venv/bin/python tools/compare_output.py <cikti.xlsx> [Modern|Eski]
Örnek:
  venv/bin/python tools/compare_output.py \
      /Users/tutkusilabas/Desktop/PURE_agents/output/ciktim.xlsx Modern
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # PURE_Asikpasazade/
sys.path.insert(0, str(ROOT))

import pandas as pd
from src.llm_comparison import (
    _TR_SHEETS, VALUE_COLUMNS, RELATION_COLUMNS, _column, _clean_cell,
    _unique_items, _build_reference, _greedy_match, BENCHMARK_CATEGORIES,
)

XLSX = sys.argv[1] if len(sys.argv) > 1 else \
    "/Users/tutkusilabas/Desktop/PURE_agents/output/ciktim.xlsx"
REFSET = sys.argv[2] if len(sys.argv) > 2 else "Modern"
COLKEY = "Sonnet 5"   # export_excel_book.py çıktısı bu sütun adlarını kullanır

def cat_items(category: str) -> list[str]:
    """ciktim.xlsx'ten o kategorinin model değerlerini çıkarır (app ile aynı yol)."""
    df = pd.read_excel(XLSX, sheet_name=_TR_SHEETS[category], header=3)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    if category == "İlişkiler":
        cols = [c for c in RELATION_COLUMNS[COLKEY] if c in df.columns]
        vals = df[cols].apply(
            lambda row: " — ".join(v for v in row.map(_clean_cell) if v), axis=1)
    else:
        vals = _column(df, VALUE_COLUMNS[category][COLKEY])
    return [v for v in vals.tolist() if v]

print(f"=== {Path(XLSX).name}  vs  {REFSET} altın veri ===\n")
print(f"{'Kategori':12s} {'F1':>5} {'Kesinlik':>9} {'Duyarlılık':>10} "
      f"{'Eşleşen':>8} {'Gold':>5} {'Model':>6}")
print("-" * 62)
for cat in BENCHMARK_CATEGORIES:
    ref, forms = _build_reference(cat, REFSET)
    pred = _unique_items(cat_items(cat), cat)
    matches = _greedy_match(ref, pred, cat, forms)
    tp = len(matches)
    prec = tp / len(pred) if pred else 0.0
    rec = tp / len(ref) if ref else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    print(f"{cat:12s} {f1*100:>4.0f}% {prec*100:>8.0f}% {rec*100:>9.0f}% "
          f"{tp:>8} {len(ref):>5} {len(pred):>6}")
