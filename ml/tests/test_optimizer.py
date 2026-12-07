"""5.4: the scope optimizer never breaks a rule, and is optimal on small problems."""
import itertools
import json
import random

import pytest

from ml.inference.optimizer import (VALUE, features_from_catalog, greedy_scope, optimize_scope, violations)
from scripts.check_gold import ROOT, load_catalog, mean_rate

FEATS = [
    {'id': 'login', 'priority': 'must', 'cost_max_sar': 5000, 'requires': []},
    {'id': 'menu', 'priority': 'must', 'cost_max_sar': 6000, 'requires': []},
    {'id': 'history', 'priority': 'should', 'cost_max_sar': 3000, 'requires': ['login']},
    {'id': 'loyalty', 'priority': 'could', 'cost_max_sar': 7000, 'requires': ['login', 'history']},
    {'id': 'track_status', 'priority': 'should', 'cost_max_sar': 2000, 'variant_group': 'track'},
    {'id': 'track_map', 'priority': 'should', 'cost_max_sar': 9000, 'variant_group': 'track'},
]


def zero(v):
    return all(n == 0 for n in v.values())


def test_three_options_and_rules():
    r = optimize_scope(FEATS, 16000)
    assert r['status'] == 'optimized'
    assert r['leanest_mvp']['feature_ids'] == ['login', 'menu']
    best = r['best_within_budget']['feature_ids']
    assert set(best) == {'login', 'menu', 'history', 'track_status'}  # 16,000 exactly
    assert zero(violations(best, FEATS, 16000))
    assert not r['original']['within_budget']  # original keeps both variants: shown as requested


def test_fits_and_infeasible():
    assert optimize_scope(FEATS[:3], 100000)['status'] == 'fits'
    r = optimize_scope(FEATS, 9000)  # musts alone cost 11,000
    assert r['status'] == 'infeasible' and r['best_within_budget'] is None
    assert r['leanest_mvp']['cost_max_sar'] == 11000


def test_bad_input_is_rejected():
    with pytest.raises(ValueError, match='not in the list'):
        optimize_scope([{'id': 'a', 'priority': 'must', 'cost_max_sar': 1, 'requires': ['ghost']}], 10)


def brute_force(features, budget):
    best_value, best_cost = None, None
    ids = [f['id'] for f in features]
    for n in range(len(ids) + 1):
        for combo in itertools.combinations(ids, n):
            if not zero(violations(combo, features, budget)):
                continue
            value = sum(VALUE[f['priority']] for f in features if f['id'] in combo)
            cost = sum(f['cost_max_sar'] for f in features if f['id'] in combo)
            if best_value is None or value > best_value or (value == best_value and cost < best_cost):
                best_value, best_cost = value, cost
    return best_value, best_cost


def random_problem(rng, n):
    feats = []
    for i in range(n):
        reqs = rng.sample([f['id'] for f in feats], k=min(len(feats), rng.choice([0, 0, 1, 2])))
        feats.append({'id': f'f{i}', 'priority': rng.choice(['must', 'should', 'should', 'could', 'could']),
                      'cost_max_sar': rng.randint(1, 20) * 1000, 'requires': reqs,
                      'variant_group': rng.choice([None, None, None, 'g1', 'g2'])})
    return feats, rng.randint(5, 80) * 1000


def test_matches_brute_force_on_200_random_problems():
    rng = random.Random(7)
    for _ in range(200):
        feats, budget = random_problem(rng, rng.randint(3, 9))
        r = optimize_scope(feats, budget)
        value, cost = brute_force(feats, budget)
        if r['status'] == 'fits':
            continue  # original already fits; may legally hold two variants the client asked for
        best = r['best_within_budget']
        if value is None:
            assert best is None, (feats, budget)
            continue
        assert best is not None, (feats, budget)
        assert zero(violations(best['feature_ids'], feats, budget))
        got = sum(VALUE[f['priority']] for f in feats if f['id'] in best['feature_ids'])
        assert got == value and best['cost_max_sar'] == pytest.approx(cost)


def over_budget_cases(n=30, seed=42):
    """Gold scenarios with a budget between the leanest MVP and the full request: over budget, MVP fits."""
    catalog = load_catalog()
    rate = mean_rate()
    scenarios = json.loads((ROOT / 'data' / 'gold_scenarios.json').read_text(encoding='utf-8'))
    rng = random.Random(seed)
    cases = []
    while len(cases) < n:
        s = rng.choice(scenarios)
        prios = {f: rng.choice(['should', 'could']) for f in s['expected_feature_ids']}
        feats = features_from_catalog(s['expected_feature_ids'], s['must_have_ids'], catalog, rate, priorities=prios)
        full = sum(f['cost_max_sar'] for f in feats)
        lean = optimize_scope(feats, full)['leanest_mvp']['cost_max_sar']
        budget = round(rng.uniform(lean, full), -2)
        if lean <= budget < full:  # over budget, but the MVP fits: the optimizer has a real choice
            cases.append((s['id'], feats, budget))
    return cases


def test_30_over_budget_scenarios_zero_violations():
    results = {'optimized': 0}
    for sid, feats, budget in over_budget_cases():
        r = optimize_scope(feats, budget)
        results[r['status']] += 1
        assert zero(violations(r['leanest_mvp']['feature_ids'], feats, float('inf'))), sid
        assert zero(violations(r['best_within_budget']['feature_ids'], feats, budget)), sid
        greedy = greedy_scope(feats, budget)
        value = lambda ids: sum(VALUE[f['priority']] for f in feats if f['id'] in ids)
        assert value(r['best_within_budget']['feature_ids']) >= value(greedy), sid
    assert results == {'optimized': 30}


def test_under_budget_still_respects_exclusive_variants():
    result = optimize_scope(FEATS, 100000)
    assert zero(violations(result['best_within_budget']['feature_ids'], FEATS, 100000))
    conflict = [dict(row, priority='must') for row in FEATS]
    impossible = optimize_scope(conflict, 100000)
    assert impossible['status'] == 'infeasible'
    assert impossible['best_within_budget'] is None and impossible['leanest_mvp'] is None
