"""1.3 Shared metrics for every Mudrik model. One primary metric per model, see ml/results/metrics_plan.md.

Every function takes plain lists or arrays and returns plain Python numbers or dicts,
so notebooks, tests and the results table all use the same code.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from sklearn.metrics import (cohen_kappa_score, confusion_matrix, f1_score, mean_absolute_error,
                             precision_recall_fscore_support, silhouette_score)

CHANGE_LABELS = ['cosmetic', 'content', 'structural', 'feature', 'vague', 'question']
REQUIREMENT_LABELS = ['functional', 'non_functional', 'visual', 'constraint']
RESULTS_COLUMNS = ['model_id', 'owner', 'variant', 'split', 'language', 'metric', 'value',
                   'baseline_value', 'artifact_version', 'data_version', 'notes']


# ---------- classifiers (4.3 requirement, 4.4 change) ----------

def classification_metrics(y_true, y_pred, labels):
    """Macro F1 (primary), per-class precision/recall/F1/support, and the confusion matrix.

    ``labels`` fixes the class order, so a class the model never predicts still shows up with 0.
    """
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    return {
        'macro_f1': float(f1_score(y_true, y_pred, labels=labels, average='macro', zero_division=0)),
        'accuracy': float(np.mean(np.asarray(y_true) == np.asarray(y_pred))),
        'per_class': {lab: {'precision': float(p[i]), 'recall': float(r[i]), 'f1': float(f[i]), 'support': int(s[i])}
                      for i, lab in enumerate(labels)},
        'labels': list(labels),
        'confusion_matrix': confusion_matrix(y_true, y_pred, labels=labels).tolist(),  # rows = true, cols = predicted
    }


def missed_feature_rate(y_true, y_pred, costly_preds=('cosmetic',)):
    """Share of true 'feature' messages predicted as cosmetic: the costly error (skips the impact card).

    Report it before and after the diff guard. Returns None when the test set has no feature messages.
    """
    truth, pred = np.asarray(y_true), np.asarray(y_pred)
    mask = truth == 'feature'
    return float(np.isin(pred[mask], costly_preds).mean()) if mask.any() else None


def majority_baseline(y_train, n):
    """Predict the most common training label n times: the floor every classifier must beat."""
    values, counts = np.unique(np.asarray(y_train), return_counts=True)
    return [values[counts.argmax()]] * n


def kappa(labels_a, labels_b):
    """Cohen's kappa between two labellers on the same items (2.3 needs at least 0.7)."""
    return float(cohen_kappa_score(labels_a, labels_b))


# ---------- effort estimator (4.5) ----------

def regression_vs_baselines(y_train, y_true, y_pred):
    """MAE (primary) and median absolute error of the model next to mean and median baselines.

    Baselines use the *training* targets, never the test targets. Story points are not hours or SAR.
    """
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    out = {}
    for name, pred in [('model', y_pred),
                       ('mean_baseline', np.full(len(y_true), np.mean(y_train))),
                       ('median_baseline', np.full(len(y_true), np.median(y_train)))]:
        out[name] = {'mae': float(mean_absolute_error(y_true, pred)),
                     'mdae': float(np.median(np.abs(y_true - pred)))}
    out['beats_median_baseline'] = out['model']['mae'] < out['median_baseline']['mae']
    return out


def mae_vs_median(y_train, y_true, y_pred):
    """Short form kept for older notebooks: model MAE and median-baseline MAE."""
    r = regression_vs_baselines(y_train, y_true, y_pred)
    return {'model': r['model']['mae'], 'median_baseline': r['median_baseline']['mae']}


# ---------- UI detector (4.1) ----------

def iou_xyxy(a, b):
    """Intersection over union of two boxes [x1, y1, x2, y2]."""
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def detection_metrics(ground_truth, predictions, classes, iou_threshold=0.5):
    """mAP@0.5 (primary) and recall per class, the same way on every test set (RICO and modern).

    ``ground_truth``: {image_id: [(label, [x1,y1,x2,y2]), ...]}
    ``predictions``:  {image_id: [(label, confidence, [x1,y1,x2,y2]), ...]}
    Per class: sort predictions by confidence, match each to the best unused ground-truth box of the
    same class with IoU >= threshold, then AP = area under the precision-recall curve (all points).
    Classes with no ground truth in this test set get None and are left out of the mean.
    """
    per_class = {}
    for cls in classes:
        gt = {img: [box for lab, box in boxes if lab == cls] for img, boxes in ground_truth.items()}
        n_gt = sum(len(b) for b in gt.values())
        preds = sorted(((conf, img, box) for img, boxes in predictions.items()
                        for lab, conf, box in boxes if lab == cls), key=lambda t: -t[0])
        if n_gt == 0:
            per_class[cls] = {'ap50': None, 'recall': None, 'n_gt': 0, 'n_pred': len(preds)}
            continue
        used = {img: [False] * len(b) for img, b in gt.items()}
        tp = np.zeros(len(preds))
        for i, (_, img, box) in enumerate(preds):
            candidates = gt.get(img, [])
            best, best_j = 0.0, -1
            for j, g in enumerate(candidates):
                if not used[img][j]:
                    iou = iou_xyxy(box, g)
                    if iou > best:
                        best, best_j = iou, j
            if best_j >= 0 and best >= iou_threshold:
                used[img][best_j] = True
                tp[i] = 1
        cum_tp = np.cumsum(tp)
        recall_curve = cum_tp / n_gt
        precision_curve = cum_tp / np.arange(1, len(preds) + 1) if len(preds) else np.array([])
        # all-point interpolation: precision envelope, then sum over recall steps
        mrec = np.concatenate([[0.0], recall_curve, [1.0]])
        mpre = np.concatenate([[1.0], precision_curve, [0.0]])
        mpre = np.maximum.accumulate(mpre[::-1])[::-1]
        steps = np.where(mrec[1:] != mrec[:-1])[0]
        ap = float(np.sum((mrec[steps + 1] - mrec[steps]) * mpre[steps + 1]))
        per_class[cls] = {'ap50': ap, 'recall': float(cum_tp[-1] / n_gt) if len(preds) else 0.0,
                          'n_gt': n_gt, 'n_pred': len(preds)}
    aps = [v['ap50'] for v in per_class.values() if v['ap50'] is not None]
    return {'map50': float(np.mean(aps)) if aps else None, 'per_class': per_class}


# ---------- recommender (4.6) and feature matcher ----------

def precision_at_k(recommended, relevant, k=5):
    """Share of the top-k recommendations the client actually accepted."""
    top = list(recommended)[:k]
    return len(set(top) & set(relevant)) / k if k else 0.0


def recall_at_k(recommended, relevant, k=3):
    """Share of the relevant items found in the top k."""
    relevant = set(relevant)
    return len(set(list(recommended)[:k]) & relevant) / len(relevant) if relevant else None


def mean_at_k(fn, recommended_lists, relevant_lists, k):
    """Average precision_at_k / recall_at_k over many queries, skipping queries with no answer."""
    scores = [fn(r, t, k) for r, t in zip(recommended_lists, relevant_lists)]
    scores = [s for s in scores if s is not None]
    return float(np.mean(scores)) if scores else None


# ---------- style clustering (4.2) ----------

def purity(cluster_ids, true_labels):
    """Share of items that belong to their cluster's most common label (Enrico topics)."""
    clusters, labels = np.asarray(cluster_ids), np.asarray(true_labels)
    total = 0
    for c in np.unique(clusters):
        _, counts = np.unique(labels[clusters == c], return_counts=True)
        total += counts.max()
    return float(total / len(labels))


def clustering_metrics(embeddings, cluster_ids, true_labels=None):
    """Silhouette (primary, no labels needed) and purity when topic labels exist."""
    out = {'silhouette': float(silhouette_score(embeddings, cluster_ids))}
    if true_labels is not None:
        out['purity'] = purity(cluster_ids, true_labels)
    return out


# ---------- scope optimizer (5.4) ----------

def constraint_violations(selected_ids, features, budget_sar):
    """Count broken rules in one optimizer answer. Target: zero on all 30 over-budget scenarios.

    ``features``: list of dicts with id, priority, cost_max_sar, requires, variant_group.
    """
    chosen = set(selected_ids)
    by_id = {f['id']: f for f in features}
    v = {'over_budget': 0, 'missing_must': 0, 'missing_dependency': 0, 'two_variants': 0}
    if sum(by_id[i]['cost_max_sar'] for i in chosen) > budget_sar:
        v['over_budget'] = 1
    v['missing_must'] = sum(1 for f in features if f['priority'] == 'must' and f['id'] not in chosen)
    v['missing_dependency'] = sum(1 for i in chosen for r in by_id[i].get('requires', []) if r not in chosen)
    groups = [by_id[i].get('variant_group') for i in chosen if by_id[i].get('variant_group')]
    v['two_variants'] = len(groups) - len(set(groups))
    v['total'] = sum(v.values())
    return v


def value_kept(selected_ids, features, weights=None):
    """Share of priority value kept (must/should/could weights from build spec 9.4)."""
    weights = weights or {'must': 0, 'should': 10, 'could': 3}  # musts are forced, so they carry no choice value
    total = sum(weights[f['priority']] for f in features)
    kept = sum(weights[f['priority']] for f in features if f['id'] in set(selected_ids))
    return kept / total if total else 1.0


# ---------- whole system (3.3, 3.4, 7.1) ----------

def share(flags):
    """Share of True values, e.g. edits applied correctly or specs valid on the first try."""
    flags = list(flags)
    return float(np.mean(flags)) if flags else None


def latency_summary(seconds):
    """Median and 90th percentile of a list of timings in seconds."""
    s = np.asarray(seconds, float)
    return {'median_s': float(np.median(s)), 'p90_s': float(np.percentile(s, 90)), 'n': int(len(s))}


# ---------- results table (7.2) ----------

def append_result(path, **row):
    """Append one row to ml/results/results.csv. Unknown columns are an error; missing ones stay empty."""
    unknown = set(row) - set(RESULTS_COLUMNS)
    if unknown:
        raise ValueError(f'unknown results columns: {sorted(unknown)}')
    path = Path(path)
    new = not path.exists() or path.stat().st_size == 0
    with open(path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=RESULTS_COLUMNS)
        if new:
            writer.writeheader()
        writer.writerow({k: row.get(k, '') for k in RESULTS_COLUMNS})
