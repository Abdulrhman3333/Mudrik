"""M3 4.5: estimate_effort(features, catalog, rates) -> hours and SAR range from the company catalog.

Decision (ml/results/results.md, models/effort/manifest.json): on Deep-SE no learned model beat the
median baseline within projects, and story points can't be turned into hours without real company
history. So the numbers come from the catalog (fallback rule, build spec 9.3):

    hours_min = sum of effort_hours_min        sar_min = hours_min x mean hourly rate
    hours_max = sum of effort_hours_max x 1.35 sar_max = hours_max x mean hourly rate
(1.35 = design, QA and PM overhead, the same rule as scripts/check_gold.py and the optimizer.)

Each feature also gets a complexity class (low, medium, high) from its catalog midpoint, cut at the
terciles of the whole catalog. Features not in the catalog are not priced; they are listed in
`unpriced_ids` so the company reviews them.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

OVERHEAD = 1.35
MANIFEST = Path(__file__).resolve().parents[2] / 'models' / 'effort' / 'manifest.json'


def _model_version() -> str:
    if MANIFEST.exists():
        return 'catalog-fallback (' + json.loads(MANIFEST.read_text(encoding='utf-8'))['model_version'] + ' lost to median)'
    return 'catalog-fallback'


def _mean_rate(rates) -> float:
    """rates: {role: sar_per_hour} or rows like rates.csv [{role, hourly_rate_sar}]."""
    if isinstance(rates, dict):
        values = [float(v) for v in rates.values()]
    else:
        values = [float(r['hourly_rate_sar']) for r in rates]
    if not values or min(values) <= 0:
        raise ValueError('rates must hold at least one positive hourly rate')
    return float(np.mean(values))


def _feature_id(f) -> str:
    return f if isinstance(f, str) else f['id']


def complexity_cuts(catalog: list[dict]) -> tuple[float, float]:
    mids = [(float(r['effort_hours_min']) + float(r['effort_hours_max'])) / 2 for r in catalog]
    return float(np.quantile(mids, 1 / 3)), float(np.quantile(mids, 2 / 3))


def estimate_effort(features: list, catalog: list[dict], rates) -> dict:
    """features: catalog ids or dicts with an 'id'. Returns a range, never a single number."""
    by_id = {r['id']: r for r in catalog}
    rate = _mean_rate(rates)
    low_cut, high_cut = complexity_cuts(catalog)
    ids = list(dict.fromkeys(_feature_id(f) for f in features))  # drop repeats, keep order
    priced, unpriced, per_feature = [], [], []
    for i in ids:
        row = by_id.get(i)
        if row is None or row.get('status') == 'not_offered':
            unpriced.append(i)
            continue
        lo, hi = float(row['effort_hours_min']), float(row['effort_hours_max'])
        if lo > hi:
            raise ValueError(f'{i}: effort_hours_min is above effort_hours_max in the catalog')
        mid = (lo + hi) / 2
        level = 'low' if mid < low_cut else 'high' if mid > high_cut else 'medium'
        priced.append(i)
        per_feature.append({'id': i, 'hours_min': lo, 'hours_max': hi, 'complexity': level})
    hours_min = sum(p['hours_min'] for p in per_feature)
    hours_max = sum(p['hours_max'] for p in per_feature) * OVERHEAD
    return {
        'hours_min': round(hours_min, 1), 'hours_max': round(hours_max, 1),
        'sar_min': round(hours_min * rate, -1), 'sar_max': round(hours_max * rate, -1),
        'source': 'catalog', 'model_version': _model_version(),
        'per_feature': per_feature, 'unpriced_ids': unpriced,
    }
