"""M3 5.4: scope optimizer. When the client is over budget, offer 3 options instead of saying no.

Integer linear program (build spec 9.4), one binary x_f per feature:
    maximise   sum v_f * x_f            (should = 10, could = 3; musts are forced)
    subject to sum c_f * x_f <= B        (c_f = upper SAR estimate, B = client's maximum budget)
               x_f = 1 for every must-have
               x_a <= x_b when a requires b
               sum of x_f in a variant group <= 1
Ties on value go to the cheaper option.

Input features: dicts with id, priority (must/should/could), cost_max_sar, requires (ids in the
same list), variant_group (or None). Costs are upper estimates so the budget is never broken by
the estimate's own uncertainty.
"""
from __future__ import annotations

import pulp

VALUE = {'must': 0, 'should': 10, 'could': 3}


def _check(features):
    ids = [f['id'] for f in features]
    if len(ids) != len(set(ids)):
        raise ValueError('feature ids must be unique')
    known = set(ids)
    for f in features:
        if f['priority'] not in VALUE:
            raise ValueError(f"{f['id']}: priority must be must, should or could")
        if f['cost_max_sar'] < 0:
            raise ValueError(f"{f['id']}: negative cost")
        missing = set(f.get('requires') or []) - known
        if missing:
            raise ValueError(f"{f['id']} requires features not in the list: {sorted(missing)}")


def _option(name, chosen, by_id, budget):
    chosen = [i for i in by_id if i in set(chosen)]  # keep the input order
    cost = sum(by_id[i]['cost_max_sar'] for i in chosen)
    return {'name': name, 'feature_ids': chosen, 'cost_max_sar': round(cost, 2),
            'within_budget': cost <= budget + 1e-6,
            'dropped_ids': [i for i in by_id if i not in set(chosen)]}


def _closure(ids, by_id):
    out, stack = set(), list(ids)
    while stack:
        i = stack.pop()
        if i not in out:
            out.add(i)
            stack.extend(by_id[i].get('requires') or [])
    return out


def _solve(features, budget, by_id):
    """Best feasible set, or None when even the musts and their dependencies don't fit."""
    prob = pulp.LpProblem('mudrik_scope', pulp.LpMaximize)
    x = {f['id']: pulp.LpVariable(f"x_{n}", cat='Binary') for n, f in enumerate(features)}
    total_cost = sum(f['cost_max_sar'] for f in features) or 1.0
    # value first; tiny cost penalty only breaks ties (always smaller than one 'could' point)
    prob += pulp.lpSum(VALUE[f['priority']] * x[f['id']] for f in features) \
        - pulp.lpSum((f['cost_max_sar'] / total_cost) * x[f['id']] for f in features)
    prob += pulp.lpSum(f['cost_max_sar'] * x[f['id']] for f in features) <= budget
    groups = {}
    for f in features:
        if f['priority'] == 'must':
            prob += x[f['id']] == 1
        for req in f.get('requires') or []:
            prob += x[f['id']] <= x[req]
        if f.get('variant_group'):
            groups.setdefault(f['variant_group'], []).append(x[f['id']])
    for members in groups.values():
        prob += pulp.lpSum(members) <= 1
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[prob.status] != 'Optimal':
        return None
    return [i for i, var in x.items() if var.value() is not None and var.value() > 0.5]


def violations(feature_ids, features, budget_sar):
    """Broken rules in one option (0 everywhere is the target). Budget only counted when it should fit."""
    by_id = {f['id']: f for f in features}
    chosen = set(feature_ids)
    groups = [by_id[i].get('variant_group') for i in chosen if by_id[i].get('variant_group')]
    return {
        'missing_must': sum(1 for f in features if f['priority'] == 'must' and f['id'] not in chosen),
        'missing_dependency': sum(1 for i in chosen for r in by_id[i].get('requires') or [] if r not in chosen),
        'two_variants': len(groups) - len(set(groups)),
        'over_budget': int(sum(by_id[i]['cost_max_sar'] for i in chosen) > budget_sar + 1e-6),
    }


def optimize_scope(features: list[dict], budget_sar: float) -> dict:
    """Three options for the client.

    original: everything requested (may be over budget).
    best_within_budget: most priority value that fits, or None when nothing fits.
    leanest_mvp: must-haves and their dependencies only.
    status: 'fits' (original is within budget), 'optimized', or 'infeasible' (even the leanest
    MVP is over budget: the client must raise the budget or drop a must-have).
    """
    _check(features)
    by_id = {f['id']: f for f in features}
    original = _option('original', list(by_id), by_id, budget_sar)
    musts = [f['id'] for f in features if f['priority'] == 'must']
    leanest = _option('leanest_mvp', _closure(musts, by_id), by_id, budget_sar)
    if violations(leanest['feature_ids'], features, budget_sar)['two_variants']:
        return {'status': 'infeasible', 'budget_sar': budget_sar, 'original': original,
                'best_within_budget': None, 'leanest_mvp': None}
    if original['within_budget'] and not violations(original['feature_ids'], features, budget_sar)['two_variants']:
        return {'status': 'fits', 'budget_sar': budget_sar, 'original': original,
                'best_within_budget': original, 'leanest_mvp': leanest}
    best = _solve(features, budget_sar, by_id)
    return {'status': 'optimized' if best is not None else 'infeasible', 'budget_sar': budget_sar,
            'original': original,
            'best_within_budget': _option('best_within_budget', best, by_id, budget_sar) if best is not None else None,
            'leanest_mvp': leanest}


def greedy_scope(features: list[dict], budget_sar: float) -> list[str] | None:
    """Baseline: start from musts + dependencies, add the best value-per-SAR feature that still fits."""
    by_id = {f['id']: f for f in features}
    chosen = _closure([f['id'] for f in features if f['priority'] == 'must'], by_id)
    if sum(by_id[i]['cost_max_sar'] for i in chosen) > budget_sar:
        return None
    while True:
        best, best_ratio = None, -1.0
        for f in features:
            if f['id'] in chosen or VALUE[f['priority']] == 0:
                continue
            add = _closure([f['id']], by_id) - chosen
            groups = [by_id[i].get('variant_group') for i in chosen | add if by_id[i].get('variant_group')]
            cost = sum(by_id[i]['cost_max_sar'] for i in chosen | add)
            if len(groups) != len(set(groups)) or cost > budget_sar:
                continue
            ratio = sum(VALUE[by_id[i]['priority']] for i in add) / max(1.0, sum(by_id[i]['cost_max_sar'] for i in add))
            if ratio > best_ratio:
                best, best_ratio = add, ratio
        if best is None:
            return [i for i in by_id if i in chosen]
        chosen |= best


def features_from_catalog(feature_ids, must_ids, catalog, rate_sar, overhead=1.35, priorities=None):
    """Turn spec feature ids into optimizer input using the company catalog (cost = max hours x rate x overhead).

    ``catalog`` maps id -> row with effort_hours_max, requires (list), variant_group.
    Non-must features default to 'should' unless ``priorities`` says otherwise.
    """
    priorities = priorities or {}
    ids = set(feature_ids)
    out = []
    for i in feature_ids:
        row = catalog[i]
        out.append({'id': i,
                    'priority': 'must' if i in set(must_ids) else priorities.get(i, 'should'),
                    'cost_max_sar': float(row['effort_hours_max']) * rate_sar * overhead,
                    'requires': [r for r in row['requires'] if r in ids],
                    'variant_group': row.get('variant_group') or None})
    return out
