"""M4 4.4: train the change-request classifier. Run: python -m ml.training.train_change

Data: human messages from data/change_requests/raw/ (test split made by change_data.build) plus
synthetic train-only messages from data/change_requests/generated.csv.
Models compared on a validation split carved from train (by group):
  majority class, TF-IDF word+char n-grams + Logistic Regression (baseline from the brief),
  TF-IDF + linear SVM (calibrated). The multilingual encoder runs in the notebook on Colab.
The confidence threshold is chosen on validation only. The human test split is scored once, at
the end, and only if it exists. Artifact: models/change_clf/model.joblib + manifest.json.
"""
from __future__ import annotations

import hashlib
import json
import platform
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from ml import metrics
from ml.training import change_data as cd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'change_requests' / 'raw'
GENERATED = ROOT / 'data' / 'change_requests' / 'generated.csv'
ARTIFACT = ROOT / 'models' / 'change_clf'
DEFAULT_THRESHOLD = 0.6


def load_dataset(raw_dir=RAW, generated=GENERATED, seed=42) -> pd.DataFrame:
    """Human messages (split train/test) + synthetic train-only messages."""
    try:
        data = cd.build(cd.load_raw(raw_dir), seed=seed)
    except (FileNotFoundError, ValueError) as e:
        if 'fix these rows' in str(e):
            raise
        data = pd.DataFrame(columns=cd.COLUMNS)
    if Path(generated).exists():
        data = cd.add_generated(data, pd.read_csv(generated, dtype=str))
    return data


def features():
    """Word n-grams catch meaning; character n-grams survive dialect spelling and typos."""
    return FeatureUnion([
        ('word', TfidfVectorizer(analyzer='word', ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
        ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), min_df=1, sublinear_tf=True)),
    ])


def candidates(seed=42):
    return {
        'majority': Pipeline([('f', features()), ('clf', DummyClassifier(strategy='most_frequent'))]),
        'tfidf_logreg': Pipeline([('f', features()), ('clf', LogisticRegression(max_iter=2000, C=5.0, class_weight='balanced'))]),
        'tfidf_svm': Pipeline([('f', features()), ('clf', CalibratedClassifierCV(LinearSVC(C=0.5, class_weight='balanced'), cv=3))]),
    }


def split_train_val(data, val_share=0.2, seed=42):
    train = data[data['split'] == 'train']
    gss = GroupShuffleSplit(n_splits=1, test_size=val_share, random_state=seed)
    tr, va = next(gss.split(train, groups=train['group_id']))
    return train.iloc[tr], train.iloc[va]


def choose_threshold(proba, y_true, labels, min_precision=0.85, min_rows=30):
    """Lowest threshold whose confident answers are at least min_precision correct (most coverage).

    Below the threshold Mudrik asks one question. With fewer than min_rows validation rows the
    estimate is too noisy, so the default 0.6 is kept.
    """
    if len(y_true) < min_rows:
        return DEFAULT_THRESHOLD, 'default (validation too small)'
    conf, pred = proba.max(1), np.asarray(labels)[proba.argmax(1)]
    for t in np.round(np.arange(0.30, 0.95, 0.05), 2):
        mask = conf >= t
        if mask.sum() >= 10 and (pred[mask] == np.asarray(y_true)[mask]).mean() >= min_precision:
            return float(t), f'lowest threshold with >= {min_precision:.0%} precision on validation'
    return DEFAULT_THRESHOLD, 'default (no threshold reached the precision target)'


def evaluate(model, frame):
    pred = model.predict(frame['text'])
    out = metrics.classification_metrics(frame['label'], pred, cd.LABELS)
    out['missed_feature_rate'] = metrics.missed_feature_rate(frame['label'], pred)
    return out


def train(data: pd.DataFrame, out_dir=ARTIFACT, seed=42) -> dict:
    tr, va = split_train_val(data, seed=seed)
    results = {}
    for name, model in candidates(seed).items():
        model.fit(tr['text'], tr['label'])
        results[name] = evaluate(model, va)
    best_name = max((n for n in results if n != 'majority'), key=lambda n: results[n]['macro_f1'])
    best = candidates(seed)[best_name]
    best.fit(tr['text'], tr['label'])
    proba = best.predict_proba(va['text'])
    threshold, rule = choose_threshold(proba, va['label'], list(best.classes_))
    best.fit(pd.concat([tr, va])['text'], pd.concat([tr, va])['label'])  # final model uses all train rows

    test = data[data['split'] == 'test']
    test_result = evaluate(best, test) if len(test) else None
    train_rows = data[data['split'] == 'train']
    version = f"change_clf-{date.today():%Y%m%d}-{hashlib.sha256(pd.util.hash_pandas_object(train_rows[['text', 'label']]).values.tobytes()).hexdigest()[:8]}"
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(best, out_dir / 'model.joblib')
    manifest = {
        'model_version': version, 'model': best_name, 'threshold': threshold, 'threshold_rule': rule,
        'labels': list(best.classes_),
        'train_rows': int(len(train_rows)), 'synthetic_share_of_train': float((train_rows['source'] != 'human').mean()),
        'human_test_rows': int(len(test)),
        'validation': {n: {'macro_f1': r['macro_f1'], 'missed_feature_rate': r['missed_feature_rate']} for n, r in results.items()},
        'validation_note': 'validation rows come from train; if train is synthetic, these are NOT test scores',
        'test': None if test_result is None else {k: test_result[k] for k in ('macro_f1', 'accuracy', 'missed_feature_rate', 'confusion_matrix', 'labels')},
        'python': platform.python_version(), 'sklearn': sklearn.__version__,
        'sha256': hashlib.sha256((out_dir / 'model.joblib').read_bytes()).hexdigest(),
        'trained_or_pretrained': 'trained from scratch (TF-IDF features)',
    }
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return {'manifest': manifest, 'validation': results, 'test': test_result}


def main():
    data = load_dataset()
    print(cd.audit(data) | {'labels_by_split': '...'})
    out = train(data)
    m = out['manifest']
    print(json.dumps({k: m[k] for k in ('model_version', 'model', 'threshold', 'threshold_rule', 'train_rows',
                                        'synthetic_share_of_train', 'human_test_rows', 'validation')}, indent=1))
    print('human test:', 'not available yet' if out['test'] is None else {k: out['test'][k] for k in ('macro_f1', 'missed_feature_rate')})


if __name__ == '__main__':
    main()
