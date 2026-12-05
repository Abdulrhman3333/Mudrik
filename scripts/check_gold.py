"""2.4: check data/gold_scenarios.json against the demo catalog. Run: python -m scripts.check_gold

Cost rule (same as the scenario budgets): minimum = sum of feature minimum hours x mean hourly
rate; maximum = sum of maximum hours x mean rate x 1.35 (design, QA and PM overhead).
A scenario is over budget when the client's maximum budget is below the minimum cost.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / 'data' / 'demo_company'
OVERHEAD = 1.35


def load_catalog():
    with open(DEMO / 'catalog.csv', encoding='utf-8', newline='') as f:
        rows = {r['id']: r for r in csv.DictReader(f)}
    for r in rows.values():
        r['requires'] = json.loads(r['requires'])
        r['effort_hours_min'], r['effort_hours_max'] = float(r['effort_hours_min']), float(r['effort_hours_max'])
    return rows


def mean_rate():
    with open(DEMO / 'rates.csv', encoding='utf-8', newline='') as f:
        rates = [float(r['hourly_rate_sar']) for r in csv.DictReader(f)]
    return sum(rates) / len(rates)


def cost_range(feature_ids, catalog, rate):
    lo = sum(catalog[f]['effort_hours_min'] for f in feature_ids) * rate
    hi = sum(catalog[f]['effort_hours_max'] for f in feature_ids) * rate * OVERHEAD
    return lo, hi


def check(scenarios, catalog, rate):
    """Return a list of problems (empty = all good) and a summary dict."""
    problems = []
    ids = [s['id'] for s in scenarios]
    if len(ids) != len(set(ids)):
        problems.append('duplicate scenario ids')
    for s in scenarios:
        sid, feats = s['id'], s['expected_feature_ids']
        unknown = [f for f in feats if f not in catalog]
        if unknown:
            problems.append(f'{sid}: unknown catalog ids {unknown}')
            continue
        offered = [f for f in feats if catalog[f]['status'] == 'not_offered']
        if offered:
            problems.append(f'{sid}: expected features the studio does not offer {offered}')
        for f in feats:
            missing = [r for r in catalog[f]['requires'] if r not in feats]
            if missing:
                problems.append(f'{sid}: {f} requires {missing}')
        groups = [catalog[f]['variant_group'] for f in feats if catalog[f]['variant_group']]
        if len(groups) != len(set(groups)):
            problems.append(f'{sid}: two variants of the same group')
        if not set(s['must_have_ids']) <= set(feats):
            problems.append(f'{sid}: must-haves not in expected features')
        for u in s['expected_unsupported']:
            if u['catalog_id']:
                if catalog.get(u['catalog_id'], {}).get('status') != u['expected_status']:
                    problems.append(f"{sid}: {u['catalog_id']} is not {u['expected_status']} in the catalog")
            elif u['expected_status'] != 'needs_review':
                problems.append(f'{sid}: off-catalog requests must be needs_review')
        lo, _ = cost_range(feats, catalog, rate)
        over = s['budget_sar_max'] is not None and s['budget_sar_max'] < lo
        if over != ('over_budget' in s['tags']):
            problems.append(f"{sid}: over_budget tag wrong (budget {s['budget_sar_max']}, minimum cost {lo:,.0f})")
        if ('unsupported_feature' in s['tags']) != bool(s['expected_unsupported']):
            problems.append(f'{sid}: unsupported_feature tag does not match expected_unsupported')
        if (s['brief_type'] == 'vague') != ('discovery' in s['tags']):
            problems.append(f'{sid}: vague briefs need the discovery tag')
    tags = Counter(t for s in scenarios for t in s['tags'])
    summary = {'scenarios': len(scenarios),
               'brief_type': dict(Counter(s['brief_type'] for s in scenarios)),
               'category': dict(Counter(s['category'] for s in scenarios)),
               'language': dict(Counter(s['language'] for s in scenarios)),
               'over_budget': tags['over_budget'], 'unsupported_feature': tags['unsupported_feature']}
    targets = [(summary['scenarios'] == 40, '40 scenarios'),
               (summary['brief_type'].get('clear') == 30 and summary['brief_type'].get('vague') == 10, '30 clear, 10 vague'),
               (set(summary['category']) == {'ordering', 'booking', 'listings'}, 'all 3 categories'),
               (summary['over_budget'] >= 5, 'at least 5 over budget'),
               (summary['unsupported_feature'] >= 5, 'at least 5 unsupported')]
    problems += [f'target missed: {name}' for ok, name in targets if not ok]
    return problems, summary


def main():
    scenarios = json.loads((ROOT / 'data' / 'gold_scenarios.json').read_text(encoding='utf-8'))
    problems, summary = check(scenarios, load_catalog(), mean_rate())
    print(json.dumps(summary, indent=1))
    for p in problems:
        print('PROBLEM:', p)
    raise SystemExit(1 if problems else 0)


if __name__ == '__main__':
    main()
