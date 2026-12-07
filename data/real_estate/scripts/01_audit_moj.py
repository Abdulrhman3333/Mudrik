"""R1.2: check every MOJ file before combining anything.

For each file: rows, date range inside vs the quarter in its name, and how many of its
reference numbers already appear in an earlier file. Writes reports/moj_file_audit.csv
and raw_checksums.txt (sha256 of every raw file).
"""
import pandas as pd

from common import RAW, REPORTS, ROOT, moj_files, read_moj, sha256

rows, seen = [], {}
for f in moj_files():
    df = read_moj(f)
    q = df['file_quarter'].iloc[0]
    year, qn = int(q[:4]), int(q[-1])
    d = df['date']
    in_q = ((d.dt.year == year) & (d.dt.quarter == qn)).mean()
    refs = set(df['ref_no'])
    overlap = {k: len(refs & v) for k, v in seen.items() if refs & v}
    top = max(overlap.items(), key=lambda kv: kv[1]) if overlap else (None, 0)
    rows.append({'file': f.name, 'quarter': q, 'rows': len(df), 'unique_refs': len(refs),
                 'date_min': d.min().date(), 'date_max': d.max().date(),
                 'share_dates_in_named_quarter': round(float(in_q), 4),
                 'refs_seen_in_earlier_file': top[1], 'earlier_file': top[0]})
    seen[f.name] = refs

audit = pd.DataFrame(rows)
audit['verdict'] = 'ok'
audit.loc[audit['share_dates_in_named_quarter'] < 0.9, 'verdict'] = 'dates do not match name'
audit.loc[audit['refs_seen_in_earlier_file'] > 0.5 * audit['unique_refs'], 'verdict'] = 'duplicate of earlier file'
audit.to_csv(REPORTS / 'moj_file_audit.csv', index=False, lineterminator='\n')
print(audit.to_string(index=False))

with open(ROOT / 'raw_checksums.txt', 'w', encoding='utf-8', newline='\n') as fh:
    for p in sorted(RAW.rglob('*')):
        if p.is_file() and 'bayut_html' not in p.parts:
            fh.write(f'{sha256(p)}  {p.relative_to(ROOT).as_posix()}\n')
print('checksums written')
