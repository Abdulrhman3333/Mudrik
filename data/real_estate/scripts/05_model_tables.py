"""R2.2: final model tables in today's riyals.

price_index.csv: GASTAT real estate price index for Riyadh (2023 = 100, via KAPSARC) and the
construction cost index (monthly, averaged to quarters). Quarters after the last published value
carry the last value forward (marked in `filled`). "Today" = the latest quarter in our data (2026Q3).
ppm2_today = ppm2 * index(today) / index(quarter). Raw ppm2 is always kept next to it.
"""
import pandas as pd

from common import CLEAN, RAW, REPORTS

QUARTERS = [f'{y}Q{q}' for y in range(2023, 2027) for q in range(1, 5)][:15]   # 2023Q1..2026Q3
K = RAW / 'kapsarc'

re_ = pd.read_csv(K / 'KAPSARC-RE-Index-Regions-2023base.csv', sep=';', encoding='utf-8-sig')
re_ = re_[(re_.city == 'Riyadh') & (re_.measure == 'Index') & (re_.periodicity == 'Quarterly')]
re_ = re_.assign(quarter=re_.year.astype(str) + re_.quarter).set_index('quarter')['value']

cc = pd.read_csv(K / 'KAPSARC-Construction-Cost-Index.csv', sep=';', encoding='utf-8-sig')
cc = cc[cc.general_index_sector_and_section == 'General Index'].copy()
cc['quarter'] = pd.PeriodIndex(cc.time_period, freq='M').asfreq('Q').astype(str).str.replace('Q', 'Q')
cc = cc.groupby('quarter')['index'].mean()

idx = pd.DataFrame(index=pd.Index(QUARTERS, name='quarter'))
idx['re_index'] = re_.reindex(QUARTERS)
idx['build_cost_index'] = cc.reindex(QUARTERS)
idx['filled'] = ''
for c in ('re_index', 'build_cost_index'):
    miss = idx[c].isna()
    idx[c] = idx[c].ffill().bfill()
    idx.loc[miss, 'filled'] += c + ' carried from nearest published quarter;'
idx['source'] = 'GASTAT via KAPSARC (Riyadh RE price index 2023=100; construction cost general index)'
idx = idx.reset_index()
idx.to_csv(CLEAN / 'price_index.csv', index=False, lineterminator='\n')
today = idx.set_index('quarter')['re_index'].iloc[-1]
factor = (today / idx.set_index('quarter')['re_index']).to_dict()

names = pd.read_csv(CLEAN / 'district_names.csv', dtype={'district_id': str})
def with_id(df, source):
    m = names[names.source == source].set_index('variant')['district_id']
    return df.assign(district_id=df['district_raw'].map(m))

dp = with_id(pd.read_csv(REPORTS / 'rega_sales_long.csv'), 'sales')
dp['ppm2_today'] = dp['ppm2'] * dp['quarter'].map(factor)
dp = dp[['district_id', 'district_raw', 'type', 'quarter', 'deeds', 'value_sar', 'area_m2', 'ppm2', 'ppm2_today', 'thin', 'source']]
dp.to_csv(CLEAN / 'district_prices.csv', index=False, lineterminator='\n')

rt = with_id(pd.read_csv(REPORTS / 'rega_rent_long.csv'), 'rent')
rt = rt[['district_id', 'district_raw', 'type', 'quarter', 'contracts', 'avg_rent_sar', 'rent_ppm2', 'thin', 'source']]
rt.to_csv(CLEAN / 'rents.csv', index=False, lineterminator='\n')

s = pd.read_parquet(CLEAN / 'sales_riyadh.parquet')
s['ppm2_today'] = s['ppm2'] * s['quarter'].map(factor)
s.to_parquet(CLEAN / 'sales_riyadh.parquet', index=False)

print(idx.to_string(index=False))
print('district_prices rows', len(dp), 'with district_id', round(dp.district_id.notna().mean(), 3))
print('rents rows', len(rt), 'with district_id', round(rt.district_id.notna().mean(), 3))
