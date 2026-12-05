"""1.3: hand-checked cases for every metric in ml/metrics.py."""
import csv

import numpy as np
import pytest

from ml import metrics as m


def test_classification_metrics_counts_weak_classes():
    y_true = ['cosmetic', 'cosmetic', 'feature', 'feature', 'question']
    y_pred = ['cosmetic', 'cosmetic', 'cosmetic', 'feature', 'cosmetic']
    r = m.classification_metrics(y_true, y_pred, labels=['cosmetic', 'feature', 'question'])
    # cosmetic: P=2/4 R=1 F1=0.667; feature: P=1 R=0.5 F1=0.667; question: 0
    assert r['macro_f1'] == pytest.approx((2 / 3 + 2 / 3 + 0) / 3)
    assert r['per_class']['question']['support'] == 1
    assert r['confusion_matrix'] == [[2, 0, 0], [1, 1, 0], [1, 0, 0]]
    assert r['accuracy'] == pytest.approx(0.6)


def test_missed_feature_rate():
    assert m.missed_feature_rate(['feature', 'feature', 'cosmetic'], ['cosmetic', 'feature', 'cosmetic']) == 0.5
    assert m.missed_feature_rate(['cosmetic'], ['cosmetic']) is None


def test_majority_baseline_and_kappa():
    assert m.majority_baseline(['a', 'b', 'b'], 2) == ['b', 'b']
    assert m.kappa(['a', 'b', 'a', 'b'], ['a', 'b', 'a', 'b']) == pytest.approx(1.0)


def test_regression_uses_training_baselines():
    r = m.regression_vs_baselines(y_train=[1, 2, 3, 100], y_true=[2, 4], y_pred=[2, 4])
    assert r['model']['mae'] == 0
    assert r['median_baseline']['mae'] == pytest.approx(1.0)  # median of train = 2.5
    assert r['mean_baseline']['mae'] == pytest.approx(np.mean([abs(2 - 26.5), abs(4 - 26.5)]))
    assert r['beats_median_baseline']


def test_detection_perfect_and_missed():
    gt = {'a': [('Button', [0, 0, 10, 10]), ('Text', [20, 20, 30, 30])]}
    perfect = {'a': [('Button', 0.9, [0, 0, 10, 10]), ('Text', 0.8, [20, 20, 30, 30])]}
    r = m.detection_metrics(gt, perfect, ['Button', 'Text', 'TabBar'])
    assert r['map50'] == pytest.approx(1.0)
    assert r['per_class']['TabBar']['ap50'] is None  # no ground truth: left out of the mean
    shifted = {'a': [('Button', 0.9, [6, 6, 16, 16])]}  # IoU 16/184, below 0.5
    r = m.detection_metrics(gt, shifted, ['Button', 'Text'])
    assert r['per_class']['Button']['recall'] == 0 and r['map50'] == 0


def test_detection_false_positive_ranked_first_lowers_ap():
    gt = {'a': [('Button', [0, 0, 10, 10])]}
    preds = {'a': [('Button', 0.95, [50, 50, 60, 60]), ('Button', 0.5, [0, 0, 10, 10])]}
    r = m.detection_metrics(gt, preds, ['Button'])
    assert r['per_class']['Button']['recall'] == 1.0
    assert r['map50'] == pytest.approx(0.5)  # found at precision 1/2


def test_ranking_metrics():
    assert m.precision_at_k(['a', 'b', 'c', 'd', 'e'], ['a', 'e', 'z'], k=5) == pytest.approx(0.4)
    assert m.recall_at_k(['a', 'b', 'c'], ['c', 'z'], k=3) == 0.5
    assert m.mean_at_k(m.recall_at_k, [['a'], ['b']], [['a'], []], k=1) == 1.0


def test_purity():
    assert m.purity([0, 0, 1, 1], ['x', 'x', 'y', 'x']) == 0.75


def test_constraint_violations():
    feats = [
        {'id': 'login', 'priority': 'must', 'cost_max_sar': 5000, 'requires': []},
        {'id': 'loyalty', 'priority': 'could', 'cost_max_sar': 7000, 'requires': ['login']},
        {'id': 'track_a', 'priority': 'should', 'cost_max_sar': 2000, 'variant_group': 'track'},
        {'id': 'track_b', 'priority': 'should', 'cost_max_sar': 9000, 'variant_group': 'track'},
    ]
    assert m.constraint_violations(['login', 'track_a'], feats, 10000)['total'] == 0
    bad = m.constraint_violations(['loyalty', 'track_a', 'track_b'], feats, 10000)
    assert bad == {'over_budget': 1, 'missing_must': 1, 'missing_dependency': 1, 'two_variants': 1, 'total': 4}
    assert m.value_kept(['login', 'track_a'], feats) == pytest.approx(10 / 23)


def test_system_helpers_and_results_file(tmp_path):
    assert m.share([True, False, True, True]) == 0.75
    assert m.latency_summary([1, 2, 3])['median_s'] == 2
    path = tmp_path / 'results.csv'
    m.append_result(path, model_id='change_clf', metric='macro_f1', value=0.71, baseline_value=0.2)
    m.append_result(path, model_id='ui_detector', metric='map50', value=0.4)
    rows = list(csv.DictReader(open(path, encoding='utf-8')))
    assert [r['model_id'] for r in rows] == ['change_clf', 'ui_detector']
    with pytest.raises(ValueError):
        m.append_result(path, model='x')
