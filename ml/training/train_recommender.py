"""M3 4.6: evaluate the starter recommender. Run: python -m ml.training.train_recommender

Data: data/reference_apps.csv (54 apps, 18 per category). The split column is frozen in the file:
4 apps per category are `test`, never used to fit or choose anything.

Protocol (Precision@5, Recall@5): for each evaluated app, hide half of its features (5 random masks
per app), give the other half as `known`, and check how many of the top 5 suggestions are hidden
features. Not-offered catalog features are never suggested, but stay in the hidden set (honest misses).
Method choice: leave-one-app-out on the train apps. The test apps are scored once at the end.
Output: models/recommender/manifest.json (method, params, all scores).
"""
from __future__ import annotations

import json
import platform
import random
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from ml.inference.recommender import (METHODS, MANIFEST, REFERENCE, Recommender, load_catalog, load_reference)

SEED = 42
TEST_PER_CATEGORY = 4
MASKS = 5
COMMON = 0.8
PARAMS = {'min_support': 0.3, 'min_confidence': 0.6, 'neighbours': 5}


def freeze_split(path=REFERENCE, seed=SEED) -> pd.DataFrame:
    """Pick test apps once (seeded) and write them to the CSV, so the split never moves."""
    df = pd.read_csv(path, dtype=str)
    if (df['split'] == 'test').any():
        return df
    rng = random.Random(seed)
    for cat, part in df.groupby('category'):
        for i in rng.sample(list(part.index), TEST_PER_CATEGORY):
            df.loc[i, 'split'] = 'test'
    df.to_csv(path, index=False)
    return df


def masks(features: set, app_id: str, n=MASKS, seed=SEED):
    feats = sorted(features)
    for m in range(n):
        rng = random.Random(f'{seed}-{app_id}-{m}')
        shuffled = feats[:]
        rng.shuffle(shuffled)
        half = len(shuffled) // 2
        yield set(shuffled[:half]), set(shuffled[half:])


def score_app(model: Recommender, app: dict, method: str, k=5, common=0.0) -> tuple[float, float]:
    """common > 0: features in at least that share of the category's fitted apps count as already known
    (every app has a login and a profile), so the score is about the non-obvious suggestions."""
    basics = {f for f, v in model.popularity.get(app['category'], {}).items() if common and v >= common}
    p, r = [], []
    for known, hidden in masks(app['features'] - basics, app['app_id']):
        known = known | (basics & app['features'])
        top = [s['catalog_id'] for s in model.recommend(app['category'], known, k, method=method)]
        hits = len(set(top) & hidden)
        p.append(hits / k)
        r.append(hits / len(hidden) if hidden else 0.0)
    return float(np.mean(p)), float(np.mean(r))


def leave_one_out(apps: list[dict], catalog: dict, method: str, common=0.0) -> dict:
    ps, rs = [], []
    for i, app in enumerate(apps):
        model = Recommender(apps[:i] + apps[i + 1:], catalog, **PARAMS)
        p, r = score_app(model, app, method, common=common)
        ps.append(p)
        rs.append(r)
    return {'precision_at_5': float(np.mean(ps)), 'recall_at_5': float(np.mean(rs)), 'apps': len(apps)}


def test_scores(train: list[dict], test: list[dict], catalog: dict, method: str, common=0.0) -> dict:
    model = Recommender(train, catalog, **PARAMS)
    by_cat = {}
    for cat in sorted({a['category'] for a in test}):
        part = [score_app(model, a, method, common=common) for a in test if a['category'] == cat]
        by_cat[cat] = round(float(np.mean([p for p, _ in part])), 4)
    pr = [score_app(model, a, method, common=common) for a in test]
    return {'precision_at_5': float(np.mean([p for p, _ in pr])), 'recall_at_5': float(np.mean([r for _, r in pr])),
            'precision_at_5_by_category': by_cat, 'apps': len(test)}


def main():
    freeze_split()
    apps = load_reference()
    catalog = load_catalog()
    unknown = sorted({f for a in apps for f in a['features']} - set(catalog))
    if unknown:
        raise ValueError(f'reference_apps.csv uses ids missing from the catalog: {unknown}')
    train = [a for a in apps if a['split'] == 'train']
    test = [a for a in apps if a['split'] == 'test']
    print(f'{len(train)} train apps, {len(test)} test apps')
    results = {}
    for setting, common in [('all_features', 0.0), ('non_obvious', COMMON)]:
        loo = {m: leave_one_out(train, catalog, m, common) for m in METHODS}
        test_all = {m: test_scores(train, test, catalog, m, common) for m in METHODS}
        results[setting] = {'leave_one_out_train': loo, 'test': test_all}
        for m in METHODS:
            print(f'{setting:12s} {m:10s} LOO P@5={loo[m]["precision_at_5"]:.3f} | TEST P@5={test_all[m]["precision_at_5"]:.3f} '
                  f'R@5={test_all[m]["recall_at_5"]:.3f} {test_all[m]["precision_at_5_by_category"]}')
    # the method is chosen on the harder, more useful setting
    loo = results['non_obvious']['leave_one_out_train']
    test_all = results['non_obvious']['test']
    best = max(METHODS, key=lambda m: loo[m]['precision_at_5'])
    manifest = {
        'model_version': f'recommender-{date.today():%Y%m%d}-{best}',
        'method': best, 'method_rule': 'highest leave-one-out Precision@5 on train apps, non_obvious setting',
        'params': PARAMS,
        'data': 'data/reference_apps.csv (54 apps, 18 per category); feature lists drafted from general knowledge, '
                'verified column says which rows were checked against the store listing',
        'verified_rows': int(sum(a.get('verified') == 'yes' for a in apps)),
        'protocol': f'hide half of each app\'s features ({MASKS} seeded masks), top-5 suggestions vs hidden half. '
                    f'non_obvious: features in >= {COMMON:.0%} of the category\'s apps count as known and are not scored',
        'results': results, 'baseline': 'popularity',
        'beats_baseline_on_test': test_all[best]['precision_at_5'] > test_all['popularity']['precision_at_5'],
        'serving_data': 'all 54 reference apps + company past_projects.json as kNN neighbours',
        'python': platform.python_version(),
        'trained_or_pretrained': 'fitted from counts (no learned weights, no pickle)',
    }
    Path(MANIFEST).parent.mkdir(parents=True, exist_ok=True)
    Path(MANIFEST).write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('chosen:', best, '| beats popularity on test:', manifest['beats_baseline_on_test'])


if __name__ == '__main__':
    main()
