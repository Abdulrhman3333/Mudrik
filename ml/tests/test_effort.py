"""4.5: the catalog estimate matches the shared cost rule and never invents a price."""
import pandas as pd
import pytest

from ml.inference.effort import estimate_effort
from ml.training.train_effort import add_counts, decide, summarize
from scripts.check_gold import DEMO, cost_range, load_catalog, mean_rate

CATALOG = list(load_catalog().values())
RATES = pd.read_csv(DEMO / 'rates.csv').to_dict('records')


def test_same_numbers_as_check_gold():
    ids = ['phone_otp_login', 'user_profile']
    r = estimate_effort(ids, CATALOG, RATES)
    lo, hi = cost_range(ids, load_catalog(), mean_rate())
    assert r['sar_min'] == pytest.approx(lo, abs=10)
    assert r['sar_max'] == pytest.approx(hi, abs=10)
    assert r['hours_min'] <= r['hours_max']
    assert r['source'] == 'catalog'


def test_dicts_repeats_and_unknown_ids():
    r = estimate_effort([{'id': 'user_profile'}, 'user_profile', 'teleport_button'], CATALOG, {'dev': 200})
    assert [p['id'] for p in r['per_feature']] == ['user_profile']
    assert r['unpriced_ids'] == ['teleport_button']
    assert r['sar_min'] == pytest.approx(8 * 200, abs=10)


def test_empty_scope_and_bad_rates():
    assert estimate_effort([], CATALOG, RATES)['sar_max'] == 0
    with pytest.raises(ValueError):
        estimate_effort(['user_profile'], CATALOG, {})


def test_complexity_levels():
    levels = {p['complexity'] for p in estimate_effort([r['id'] for r in CATALOG], CATALOG, RATES)['per_feature']}
    assert levels == {'low', 'medium', 'high'}


def test_counts_and_decision_rule():
    df = add_counts(pd.DataFrame({'title': ['Fix login'], 'description': ['call foo(); x = 1']}))
    assert df.loc[0, 'n_title_words'] == 2 and df.loc[0, 'has_desc'] == 1 and df.loc[0, 'n_code_tokens'] >= 3
    rows = []
    for p in range(16):
        rows.append({'setting': 'within', 'project_id': p, 'model': 'median', 'n_test': 10, 'mae': 2.0, 'mdae': 1.0, 'sum_abs_err': 20})
        rows.append({'setting': 'within', 'project_id': p, 'model': 'mean', 'n_test': 10, 'mae': 3.0, 'mdae': 1.0, 'sum_abs_err': 30})
        rows.append({'setting': 'within', 'project_id': p, 'model': 'xgb', 'n_test': 10, 'mae': 1.5, 'mdae': 1.0, 'sum_abs_err': 15})
    d = decide(summarize(pd.DataFrame(rows)))
    assert d['best_model'] == 'xgb' and d['use_model_for_complexity_hint'] and not d['use_model_for_numbers']
