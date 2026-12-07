"""R2.1: clean MOJ deals for Riyadh city, residential -> clean/sales_riyadh.parquet.

Rules (each counted in reports/moj_clean_counts.json):
- raw/moj/ holds the official open.data.gov.sa files. The mirror's 2025-Q2 file was a copy of
  2024-Q2; it was replaced by the real 2025-Q2 and kept in raw/moj/excluded/ (not read here).
  DUPLICATE_FILES stays as a guard if another bad file turns up.
- drop repeated reference numbers across files (keep the first)
- keep Riyadh city and residential class
- n_props > 1: keep the row but ppm2 is empty (one price for several properties)
- flags (rows are kept, never deleted): price_lt_10k, area_le_0, ppm2_outlier (outside the
  1st-99th percentile of its own district and quarter-year, single-property deals only)
"""
import json

import pandas as pd

from common import CLEAN, REPORTS, RIYADH_NAME, moj_files, read_moj

DUPLICATE_FILES: set[str] = set()
counts = {}

parts = []
for f in moj_files():
    if f.name in DUPLICATE_FILES:
        counts['dropped_duplicate_file_rows'] = int(len(read_moj(f)))
        continue
    parts.append(read_moj(f))
m = pd.concat(parts, ignore_index=True)
counts['rows_all_regions'] = int(len(m))
counts['q1_2025_rows_all_regions'] = int((m['file_quarter'] == '2025Q1').sum())
before = len(m)
m = m[m['ref_no'].ne('nan')].drop_duplicates('ref_no', keep='first')
counts['dropped_repeated_ref_no'] = int(before - len(m))

r = m[(m['city'] == RIYADH_NAME) & (m['class'] == 'سكني')].copy()
counts['riyadh_residential_rows'] = int(len(r))

names = pd.read_csv(CLEAN / 'district_names.csv', dtype={'district_id': str})
names = names[names['source'] == 'moj'].set_index('variant')['district_id']
r['district_id'] = r['district_raw'].map(names)
counts['district_id_match_rate'] = round(float(r['district_id'].notna().mean()), 4)

r['quarter'] = r['date'].dt.year.astype('Int64').astype(str) + 'Q' + r['date'].dt.quarter.astype('Int64').astype(str)
single = (r['n_props'] == 1) & (r['area_m2'] > 0)
r['ppm2'] = (r['price_sar'] / r['area_m2']).where(single)

flags = pd.DataFrame(index=r.index)
flags['multi_property'] = r['n_props'] > 1
flags['price_lt_10k'] = r['price_sar'] < 10_000
flags['area_le_0'] = ~(r['area_m2'] > 0)
key = [r['district_id'].fillna('?' + r['district_raw']), r['date'].dt.year]
lo = r.groupby(key)['ppm2'].transform(lambda s: s.quantile(0.01))
hi = r.groupby(key)['ppm2'].transform(lambda s: s.quantile(0.99))
flags['ppm2_outlier'] = r['ppm2'].notna() & ((r['ppm2'] < lo) | (r['ppm2'] > hi))
r['flag'] = flags.apply(lambda row: ';'.join(c for c in flags.columns if row[c]), axis=1)
for c in flags:
    counts[f'flag_{c}'] = int(flags[c].sum())

out = r.rename(columns={'prop_type': 'type_2023'})[
    ['ref_no', 'date', 'quarter', 'district_id', 'district_raw', 'class', 'type_2023', 'n_props',
     'price_sar', 'area_m2', 'ppm2', 'flag', 'source_file']].reset_index(drop=True)
out['ref_no'] = out['ref_no'].astype(str)
out.to_parquet(CLEAN / 'sales_riyadh.parquet', index=False)

# reproduce the plan's reference numbers for 2025 Q1
q = out[(out['source_file'] == 'MOJ-Sales-2025-Q1.csv') & (out['n_props'] == 1)]
counts['check_2025q1_single_rows'] = int(len(q))
counts['check_2025q1_median_ppm2'] = round(float(q['ppm2'].median()), 0)
counts['rows_per_quarter'] = out.groupby('quarter').size().to_dict()
counts['rows_out'] = int(len(out))
json.dump(counts, open(REPORTS / 'moj_clean_counts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(counts, ensure_ascii=False, indent=1))
