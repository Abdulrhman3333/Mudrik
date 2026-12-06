"""Shared paths and helpers for the real estate data pipeline (R1/R2).

Run every script from the repository root, e.g.  python data/real_estate/scripts/01_audit_moj.py
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).absolute().parents[1]   # data/real_estate (absolute, not resolve: keeps short drive paths on Windows)
RAW, CLEAN, REPORTS, FIGURES = ROOT / 'raw', ROOT / 'clean', ROOT / 'reports', ROOT / 'figures'
for _d in (CLEAN, REPORTS, FIGURES):
    _d.mkdir(exist_ok=True)

RIYADH_CITY_ID = 3          # cities.csv in the national address data
RIYADH_NAME = 'الرياض'

# MOJ column names -> our names. 2023-Q2 onwards share one layout; 2023-Q1 differs.
MOJ_COLS = {
    'المنطقة': 'region', 'المدينة': 'city', 'المدينة / الحي': 'city_district',
    'الرقم المرجعي للصفقة': 'ref_no', 'تاريخ الصفقة ميلادي': 'date', 'تاريخ الصفقة هجري': 'date_hijri',
    'تصنيف العقار': 'class', 'نوع العقار': 'prop_type', 'عدد العقارات': 'n_props',
    'السعر': 'price_sar', 'المساحة': 'area_m2',
    # 2023-Q1 layout
    'رقم مرجعي': 'ref_no', 'الحي': 'district_raw', 'المخطط': 'plan_no', 'رقم القطعة': 'plot_no',
    'التاريخ': 'date', 'السعر بالريال السعودي': 'price_sar', 'سعر المتر المربع': 'ppm2_reported',
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def to_number(s: pd.Series) -> pd.Series:
    """'1,250,000' or ' 760.5 ' -> float. Anything unparseable -> NaN."""
    return pd.to_numeric(s.astype(str).str.replace(',', '', regex=False).str.strip(), errors='coerce')


def norm_name(s) -> str:
    """Normalize an Arabic district name so spellings from MOJ, REGA and the map can meet."""
    s = str(s).split('/')[-1]
    s = re.sub(r'[ً-ْـ]', '', s)          # harakat and tatweel
    s = s.strip()
    s = re.sub(r'^حي\s*', '', s)
    s = re.sub('[أإآ]', 'ا', s).replace('ة', 'ه').replace('ى', 'ي')
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def quarter_of(path: Path) -> str:
    m = re.search(r'(\d{4})-Q(\d)', path.name)
    return f'{m.group(1)}Q{m.group(2)}'


def read_moj(path: Path) -> pd.DataFrame:
    """One MOJ quarterly file in a single shape, numbers parsed, nothing filtered."""
    df = pd.read_csv(path, encoding='utf-8-sig', dtype=str)
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={k.strip(): v for k, v in MOJ_COLS.items()})
    for c in ('region', 'city', 'city_district', 'district_raw', 'class', 'prop_type'):
        if c in df:
            df[c] = df[c].astype(str).str.strip()
    if 'district_raw' not in df:
        df['district_raw'] = df['city_district'].str.split('/').str[-1].str.strip()
    for c in ('price_sar', 'area_m2', 'n_props', 'ppm2_reported'):
        if c in df:
            df[c] = to_number(df[c])
    df['date'] = pd.to_datetime(df['date'].astype(str).str.strip(), format='mixed', errors='coerce')
    df['ref_no'] = df['ref_no'].astype(str).str.strip()
    df['file_quarter'] = quarter_of(path)
    df['source_file'] = path.name
    return df


def moj_files() -> list[Path]:
    return sorted((RAW / 'moj').glob('MOJ-Sales-*.csv'))
