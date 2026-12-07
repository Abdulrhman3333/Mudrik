"""R1.4: Riyadh district boundaries and the name map (MOJ / REGA spelling -> district_id).

Exact match on a normalized name first, then a short hand-checked alias list (MANUAL).
No automatic fuzzy matching: every non-exact match below was checked by a person.
Writes clean/riyadh_districts.geojson, clean/district_names.csv, reports/district_unmatched.csv.
"""
import json

import pandas as pd

from common import CLEAN, RAW, REPORTS, RIYADH_CITY_ID, RIYADH_NAME, moj_files, norm_name, read_moj

# normalized source spelling -> normalized map spelling (checked by hand against the map)
MANUAL = {
    'الصفاء': 'الصفا', 'الشفاء': 'الشفا', 'سدره': 'السدره',
    'المعيزليه': 'المعيزله', 'المعيزيله': 'المعيزله',
    'غبيراء': 'غبيره', 'غبيرا': 'غبيره',
    'مطار الملك خالد الدولي': 'مطار الملك خالد', 'اشبيليا': 'اشبيليه',
    'الملك عبد الله': 'الملك عبدالله', 'مغرزات': 'المغرزات',
    'العريجاء الاوسط': 'العريجاء الوسطي', 'الوسيطا': 'الوسيطاء',
    'المنصوره (خنشليله)': 'المنصوره', 'خنشليله': 'المنصوره',   # REGA itself writes "المنصوره (خنشليله)"
}
# Left unmatched on purpose: النسيم and ام الحمام (the map splits them east/west), and
# non-districts such as شرق الرياض, اخري, خارج حدود الاحياء, طريق الحجاز.

d = pd.read_csv(RAW / 'geo' / 'districts.csv', dtype={'district_id': str})
cities = pd.read_csv(RAW / 'geo' / 'cities.csv')
assert cities.loc[cities.city_id == RIYADH_CITY_ID, 'name_ar'].item() == RIYADH_NAME
d = d[d.city_id == RIYADH_CITY_ID].copy()
d['norm'] = d['name_ar'].map(norm_name)
dups = d[d['norm'].duplicated(keep=False)]
by_norm = d.drop_duplicates('norm').set_index('norm')['district_id']

# every spelling seen in the sources, with how many deals / cells use it
moj = pd.concat([read_moj(f)[['city', 'district_raw', 'ref_no']] for f in moj_files()])
moj = moj[moj['city'] == RIYADH_NAME].drop_duplicates('ref_no')
seen = [moj.groupby('district_raw').size().rename('n').reset_index().assign(source='moj')]
for name in ('rega_sales_long.csv', 'rega_rent_long.csv'):
    r = pd.read_csv(REPORTS / name)
    seen.append(r.groupby('district_raw').size().rename('n').reset_index().assign(source=name.split('_')[1]))
seen = pd.concat(seen, ignore_index=True)
seen['norm'] = seen['district_raw'].map(norm_name)
seen['target'] = seen['norm'].map(lambda s: MANUAL.get(s, s))
seen['district_id'] = seen['target'].map(by_norm)
seen['match'] = seen['district_id'].notna().map({True: 'exact', False: 'none'})
seen.loc[seen['norm'].isin(MANUAL) & seen['district_id'].notna(), 'match'] = 'manual'

out = seen.rename(columns={'district_raw': 'variant'})[['variant', 'source', 'district_id', 'match', 'n']]
out.to_csv(CLEAN / 'district_names.csv', index=False, lineterminator='\n')
un = seen[seen['district_id'].isna()].groupby(['norm', 'source'])['n'].sum().unstack(fill_value=0)
un['total'] = un.sum(axis=1)
un.sort_values('total', ascending=False).to_csv(REPORTS / 'district_unmatched.csv', lineterminator='\n')

for src, g in seen.groupby('source'):
    print(f"{src}: match rate by count {g.loc[g.district_id.notna(), 'n'].sum() / g['n'].sum():.3f}"
          f"  ({g.district_id.notna().sum()}/{len(g)} spellings)")
print('duplicate normalized names in map:', dups[['district_id', 'name_ar']].values.tolist())
print(un.sort_values('total', ascending=False).head(40).to_string())

gj = json.load(open(RAW / 'geo' / 'districts.geojson', encoding='utf-8'))
ids = set(d['district_id'])
feats = [f for f in gj['features'] if str(f['properties'].get('district_id')) in ids]
json.dump({'type': 'FeatureCollection', 'features': feats}, open(CLEAN / 'riyadh_districts.geojson', 'w', encoding='utf-8'),
          ensure_ascii=False)
print('riyadh districts in map:', len(d), 'polygons kept:', len(feats))
