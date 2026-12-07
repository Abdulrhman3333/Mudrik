"""R1.3: REGA sales and rental indicators for Riyadh city, district x type x quarter.

Sales: three column layouts. 2024 files call value 'مجموع سعر العقار' and repeat 'الربع';
2025 files add 'تصنيف العقار'; Q4 2025 and Q1 2026 are city-level only (no district) and are skipped.
Price per m2 is recomputed as value / area because REGA's own average is mostly empty.
Writes reports/rega_sales_long.csv and reports/rega_rent_long.csv (district names still raw;
03_districts.py adds district_id and writes the final clean files).
"""
import pandas as pd

from common import RAW, REPORTS, RIYADH_NAME

SALE_TYPES = {'قطعة أرض-سكنى': 'land', 'قطعة أرض-سكني': 'land', 'أرض': 'land', 'فيلا': 'villa',
              'شقة': 'apartment', 'دور': 'floor', 'دوبلكس': 'duplex', 'عمارة': 'building', 'مبنى': 'building'}
RENT_TYPES = {'شقة': 'apartment', 'استديو': 'studio', 'فيلا': 'villa', 'دور': 'floor',
              'دوبلاكس': 'duplex', 'دوبلكس': 'duplex'}
THIN = 3   # cells with fewer deeds than this are marked thin


def load(f):
    df = pd.read_csv(f, encoding='utf-8-sig')
    df.columns = [c.strip() for c in df.columns]
    return df.loc[:, ~df.columns.duplicated()]


# ---- sales
rows, skipped = [], []
for f in sorted((RAW / 'rega' / 'sales').glob('*.csv')):
    df = load(f).rename(columns={'مجموع سعر العقار': 'قيمة الصفقات'})
    if 'الحي' not in df.columns:
        skipped.append(f.name)
        continue
    df = df[df['المدينة'].astype(str).str.strip() == RIYADH_NAME]
    raw_type = df['نوع العقار'].astype(str).str.strip()
    df = df.assign(type=raw_type.map(SALE_TYPES), raw_type=raw_type,
                   quarter=df['السنة'].astype(int).astype(str) + 'Q' + df['الربع'].astype(int).astype(str),
                   district_raw=df['الحي'].astype(str).str.strip(), source_file=f.name)
    if 'تصنيف العقار' in df:          # 2025 files: keep residential land only (commercial land has its own row)
        df = df[~((df['type'] == 'land') & (df['تصنيف العقار'].astype(str).str.strip() != 'سكني'))]
    rows.append(df)
sales = pd.concat(rows, ignore_index=True)
dropped_types = sales.loc[sales['type'].isna(), 'raw_type'].value_counts()
sales = sales.dropna(subset=['type'])
g = (sales.groupby(['quarter', 'district_raw', 'type'], as_index=False)
     .agg(deeds=('عدد الصكوك', 'sum'), value_sar=('قيمة الصفقات', 'sum'), area_m2=('المساحة M2', 'sum'),
          source=('source_file', 'first')))
g = g[(g['area_m2'] > 0) & (g['value_sar'] > 0)]
g['ppm2'] = g['value_sar'] / g['area_m2']
g['thin'] = g['deeds'] < THIN
g.to_csv(REPORTS / 'rega_sales_long.csv', index=False, lineterminator='\n')

# ---- rent
rrows = []
for f in sorted((RAW / 'rega' / 'rental').glob('*.csv')):
    df = load(f)
    df.columns = [c.replace('ر.س', '').strip() for c in df.columns]
    df = df[(df['المدينة'].astype(str).str.strip() == RIYADH_NAME) & (df['تصنيف العقار'].astype(str).str.strip() == 'سكني')]
    df = df.assign(type=df['نوع العقار'].astype(str).str.strip().map(RENT_TYPES),
                   quarter=df['السنة'].astype(int).astype(str) + 'Q' + df['الربع'].astype(int).astype(str),
                   district_raw=df['الحي'].astype(str).str.strip(), source=f.name)
    rrows.append(df)
rent = pd.concat(rrows, ignore_index=True).dropna(subset=['type'])
rent = rent.rename(columns={'عدد الصفقات': 'contracts', 'متوسط الايجار': 'avg_rent_sar',
                            'متوسط الايجار لكل متر مربع': 'rent_ppm2'})
for c in ('avg_rent_sar', 'rent_ppm2'):
    rent[c] = pd.to_numeric(rent[c], errors='coerce').where(lambda s: s > 0)   # 0.0 means not published
rent = rent[['quarter', 'district_raw', 'type', 'contracts', 'avg_rent_sar', 'rent_ppm2', 'source']]
rent['thin'] = rent['contracts'] < THIN
rent.to_csv(REPORTS / 'rega_rent_long.csv', index=False, lineterminator='\n')

print('skipped (no district column):', skipped)
print('dropped sale types:', dropped_types.to_dict())
print('sales cells per quarter:', g.groupby('quarter').size().to_dict())
print('median ppm2 by type (unweighted):', g.groupby('type')['ppm2'].median().round(0).to_dict())
print('thin share:', round(g['thin'].mean(), 3))
print('rent rows per quarter:', rent.groupby('quarter').size().to_dict(),
      'missing rent_ppm2:', round(rent['rent_ppm2'].isna().mean(), 3))
