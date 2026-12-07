"""R2.13: typical unit size per district and type, from REGA rent data.

REGA publishes, per district x type x quarter, the average yearly rent per contract and the
average yearly rent per m2. Their ratio is the average rented unit area:

    unit_m2 = avg_rent_sar / rent_ppm2

Writes clean/unit_sizes.csv (one row per Riyadh district x type) and
reports/unit_sizes_moj_check.csv (apartments vs MOJ 2023 labelled apartment deals).

Run from the repository root:  python data/real_estate/scripts/07_unit_sizes.py
"""
from __future__ import annotations

import json

import pandas as pd

from common import CLEAN, REPORTS

TYPES = ['apartment', 'studio', 'floor', 'duplex', 'villa']   # studios stay separate from apartments
MIN_RECORDS = 2   # a district needs at least 2 non-thin quarters of its own, else it falls back to the city

rents = pd.read_csv(CLEAN / 'rents.csv')
r = rents[~rents['thin'] & rents['district_id'].notna()
          & (rents['avg_rent_sar'] > 0) & (rents['rent_ppm2'] > 0)].copy()
r['district_id'] = r['district_id'].astype('int64')
r['unit_m2'] = r['avg_rent_sar'] / r['rent_ppm2']


def summarise(g: pd.DataFrame) -> pd.Series:
    return pd.Series({
        'unit_m2': g['unit_m2'].median(),
        'p25_m2': g['unit_m2'].quantile(0.25),
        'p75_m2': g['unit_m2'].quantile(0.75),
        'n_records': len(g),
        'contracts': g['contracts'].sum(),
        'quarters': ' '.join(sorted(g['quarter'].unique())),
    })


city = r.groupby('type').apply(summarise, include_groups=False)
dist = r.groupby(['district_id', 'type']).apply(summarise, include_groups=False)

geo = json.load(open(CLEAN / 'riyadh_districts.geojson', encoding='utf-8'))
districts = sorted(
    ((f['properties']['district_id'], f['properties']['name_ar'].removeprefix('حي ').strip())
     for f in geo['features']),
)

rows = []
for did, name in districts:
    for t in TYPES:
        own = dist.loc[(did, t)] if (did, t) in dist.index else None
        if own is not None and own['n_records'] >= MIN_RECORDS:
            src, vals, n, c, q = 'district', own, own['n_records'], own['contracts'], own['quarters']
        else:
            # thin or missing: city median, but keep the district's own record count visible
            src, vals = 'city', city.loc[t]
            n = 0 if own is None else own['n_records']
            c = 0 if own is None else own['contracts']
            q = '' if own is None else own['quarters']
        rows.append({
            'district_id': did, 'name_ar': name, 'type': t,
            'unit_m2': round(vals['unit_m2']), 'p25_m2': round(vals['p25_m2']), 'p75_m2': round(vals['p75_m2']),
            'n_records': int(n), 'contracts': int(c), 'quarters': q, 'source': src,
        })

out = pd.DataFrame(rows)
out.to_csv(CLEAN / 'unit_sizes.csv', index=False, lineterminator='\n')

# Cross-check apartments with MOJ 2023 Q1-Q3, the only quarters where MOJ labels the property type.
s = pd.read_parquet(CLEAN / 'sales_riyadh.parquet', columns=['type_2023', 'n_props', 'area_m2', 'district_id'])
apt = s[(s['type_2023'] == 'شقة') & (s['n_props'] == 1) & (s['area_m2'] > 0)].copy()
moj_city = apt['area_m2'].median()
apt['district_id'] = pd.to_numeric(apt['district_id'], errors='coerce')
moj = (apt.dropna(subset=['district_id'])
       .assign(district_id=lambda d: d['district_id'].astype('int64'))
       .groupby('district_id')['area_m2'].agg(moj_median_m2='median', moj_deals='size'))
moj = moj[moj['moj_deals'] >= 10]
chk = (out[(out['type'] == 'apartment') & (out['source'] == 'district')]
       .set_index('district_id')[['name_ar', 'unit_m2', 'n_records']]
       .join(moj, how='inner'))
chk['moj_over_rega'] = (chk['moj_median_m2'] / chk['unit_m2']).round(2)
chk.round(1).to_csv(REPORTS / 'unit_sizes_moj_check.csv', lineterminator='\n')

print('city medians (m2):', city['unit_m2'].round(0).astype(int).to_dict())
print('rows:', len(out), '| source:', out['source'].value_counts().to_dict())
print(out.groupby('type')['source'].apply(lambda x: (x == 'district').sum()).rename('districts with own value').to_dict())
print(f'MOJ 2023 labelled apartments: {len(apt)} deals, city median {moj_city:.0f} m2; '
      f'{len(chk)} districts compared, median MOJ/REGA ratio {chk["moj_over_rega"].median():.2f}, '
      f'rank correlation {chk["moj_median_m2"].corr(chk["unit_m2"], method="spearman"):.2f}')
