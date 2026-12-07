"""M3 4.3: requirement classifier. Run: python -m ml.training.train_requirements

Labels: functional, non_functional, visual, constraint (docs/INTEGRATION.md).

Data
  English  PROMISE_exp (data/local/text/PROMISE_exp.arff, git-ignored; see data/text/README.md).
           12 classes mapped to 4: F -> functional, LF -> visual, L and PO -> constraint, rest -> non_functional.
           Split by project (70/15/15, seed 42, same code as text_eda.ipynb), so no SRS is in two splits.
  Arabic   data/requirements/generated_ar.csv: synthetic, train only.
           data/requirements/gold_clauses_labelled.csv: human-written client messages (the 40 gold
           scenarios, cut into clauses) labelled by the team. Test only, never trained on. Until the team
           fills the labels, there is no Arabic score and the manifest says so.

Models: majority class, TF-IDF (word + char n-grams) + Logistic Regression, TF-IDF + linear SVM.
Validation (PROMISE val projects) picks the model; the test sets are scored once.
The multilingual encoder (XLM-R / multilingual-E5) runs on Colab in ml/notebooks/requirement_classifier.ipynb.
Artifact: models/req_clf/model.joblib + manifest.json.
"""
from __future__ import annotations

import hashlib
import json
import platform
import re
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

ROOT = Path(__file__).resolve().parents[2]
PROMISE = ROOT / 'data' / 'local' / 'text' / 'PROMISE_exp.arff'
REQ = ROOT / 'data' / 'requirements'
GENERATED_AR = REQ / 'generated_ar.csv'
GOLD = ROOT / 'data' / 'gold_scenarios.json'
TO_LABEL = REQ / 'gold_clauses_to_label.csv'
LABELLED = REQ / 'gold_clauses_labelled.csv'
ARTIFACT = ROOT / 'models' / 'req_clf'
LABELS = metrics.REQUIREMENT_LABELS
MAP_4 = {'F': 'functional', 'LF': 'visual', 'L': 'constraint', 'PO': 'constraint'}  # rest -> non_functional
THRESHOLD = 0.6  # integration default; there is no Arabic validation set to tune it on yet
SEED = 42


# ---------- data ----------

def read_promise_arff(path=PROMISE) -> pd.DataFrame:
    """Same parser as text_eda.ipynb."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f'{path} missing. Run ml/notebooks/text_eda.ipynb or see data/text/README.md')
    rows, in_data = [], False
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        s = line.strip()
        if not in_data:
            in_data = s.upper().startswith('@DATA')
            continue
        if not s or s.startswith('%'):
            continue
        project, rest = s.split(',', 1)
        text, label = rest.rsplit(',', 1)
        rows.append({'project_id': int(project), 'text': text.strip().strip("'").replace("\\'", "'"),
                     'label_12': label.strip()})
    df = pd.DataFrame(rows)
    df['label'] = df['label_12'].map(MAP_4).fillna('non_functional')
    df['language'] = 'en'
    df['source'] = 'promise'
    return df


def group_split(df: pd.DataFrame, group: str, seed: int = SEED) -> pd.Series:
    """70/15/15 by group. Same code as text_eda.ipynb."""
    split = pd.Series('train', index=df.index)
    rest_idx, test_idx = next(GroupShuffleSplit(1, test_size=0.15, random_state=seed).split(df, groups=df[group]))
    split.iloc[test_idx] = 'test'
    rest = df.iloc[rest_idx]
    tr, va = next(GroupShuffleSplit(1, test_size=0.15 / 0.85, random_state=seed).split(rest, groups=rest[group]))
    split.loc[rest.index[va]] = 'val'
    return split


def gold_clauses(gold=GOLD, min_words=3) -> pd.DataFrame:
    """Cut each gold-scenario message into clauses at commas and full stops (not inside numbers like 50,000)."""
    rows = []
    for s in json.loads(Path(gold).read_text(encoding='utf-8')):
        for m_i, msg in enumerate(s['messages']):
            for c_i, part in enumerate(re.split(r'(?:،|(?<!\d)[,.](?!\d)|[؟?!:\n])+', msg)):
                part = part.strip()
                if len(part.split()) >= min_words:
                    rows.append({'clause_id': f"{s['id']}-{m_i}-{c_i}", 'scenario_id': s['id'],
                                 'language': s['language'], 'text': part, 'label': '', 'labeller': ''})
    return pd.DataFrame(rows)


def write_label_file(path=TO_LABEL) -> Path:
    """The file the team fills in: one label per clause (functional, non_functional, visual, constraint)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        gold_clauses().to_csv(path, index=False, encoding='utf-8')
    return path


def load_labelled(path=LABELLED) -> pd.DataFrame | None:
    """Human labels for the gold clauses, or None if nobody has filled them yet."""
    path = Path(path)
    if not path.exists():
        return None
    df = pd.read_csv(path, dtype=str).fillna('')
    df = df[df['label'].str.strip() != '']  # rows the labeller marked as not a requirement (context, goal, vague)
    bad = sorted(set(df['label']) - set(LABELS))
    if bad:
        raise ValueError(f'{path.name}: unknown labels {bad}; use {LABELS}')
    return df.assign(source='gold_clauses') if len(df) else None


def load_dataset() -> tuple[pd.DataFrame, pd.DataFrame | None]:
    promise = read_promise_arff()
    promise['split'] = group_split(promise, 'project_id')
    gen = pd.read_csv(GENERATED_AR, dtype=str).assign(split='train', source='synthetic', project_id=-1)
    test_text = set()
    labelled = load_labelled()
    if labelled is not None:
        test_text = set(labelled['text'].str.strip())
    gen = gen[~gen['text'].str.strip().isin(test_text)]  # never train on a test sentence
    data = pd.concat([promise, gen], ignore_index=True)
    return data, labelled


# ---------- models ----------

def features():
    return FeatureUnion([
        ('word', TfidfVectorizer(analyzer='word', ngram_range=(1, 2), sublinear_tf=True)),
        ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), sublinear_tf=True)),
    ])


def candidates():
    return {
        'majority': Pipeline([('f', features()), ('clf', DummyClassifier(strategy='most_frequent'))]),
        'tfidf_logreg': Pipeline([('f', features()), ('clf', LogisticRegression(max_iter=3000, C=5.0, class_weight='balanced'))]),
        'tfidf_svm': Pipeline([('f', features()), ('clf', CalibratedClassifierCV(LinearSVC(C=0.5, class_weight='balanced'), cv=3))]),
    }


def evaluate(model, frame) -> dict:
    return metrics.classification_metrics(frame['label'], model.predict(frame['text']), LABELS)


def short(r: dict) -> dict:
    """macro_f1 averages all 4 labels; macro_f1_present only the labels that occur in this test set
    (the gold clauses have no visual or non_functional rows, so the 4-label mean would count two zeros)."""
    present = [v['f1'] for v in r['per_class'].values() if v['support'] > 0]
    cm = np.array(r['confusion_matrix'])
    absent = [i for i, v in enumerate(r['per_class'].values()) if v['support'] == 0]
    return {'macro_f1': round(r['macro_f1'], 4), 'macro_f1_present': round(float(np.mean(present)), 4) if present else None,
            'accuracy': round(r['accuracy'], 4),
            'share_predicted_as_absent_label': round(float(cm[:, absent].sum() / cm.sum()), 4) if absent and cm.sum() else 0.0,
            'per_class_f1': {k: round(v['f1'], 3) for k, v in r['per_class'].items()},
            'support': {k: v['support'] for k, v in r['per_class'].items()},
            'confusion_matrix': r['confusion_matrix']}


def train(data: pd.DataFrame, labelled: pd.DataFrame | None, out_dir=ARTIFACT) -> dict:
    en = data[data['source'] == 'promise']
    tr_en, va_en, te_en = (en[en['split'] == s] for s in ('train', 'val', 'test'))
    syn = data[data['source'] == 'synthetic']

    # 1) pick the model on English validation projects (trained on English train only)
    validation = {}
    for name, model in candidates().items():
        model.fit(tr_en['text'], tr_en['label'])
        validation[name] = evaluate(model, va_en)
    best_name = max((n for n in validation if n != 'majority'), key=lambda n: validation[n]['macro_f1'])

    # 2) English test, with and without the synthetic Arabic rows (does Arabic hurt English?)
    fit_en = pd.concat([tr_en, va_en])
    test = {}
    for variant, rows in [('en_only', fit_en), ('en_plus_synthetic_ar', pd.concat([fit_en, syn]))]:
        for name in ('majority', best_name):
            m = candidates()[name]
            m.fit(rows['text'], rows['label'])
            test[f'{variant}/{name}/promise_test'] = evaluate(m, te_en)
            if labelled is not None:
                for lang, part in labelled.groupby('language'):
                    test[f'{variant}/{name}/gold_{lang}'] = evaluate(m, part)

    # 3) final model: everything we may train on
    final_rows = pd.concat([fit_en, syn])
    final = candidates()[best_name]
    final.fit(final_rows['text'], final_rows['label'])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, out_dir / 'model.joblib')
    digest = hashlib.sha256(pd.util.hash_pandas_object(final_rows[['text', 'label']]).values.tobytes()).hexdigest()[:8]
    manifest = {
        'model_version': f'req_clf-{date.today():%Y%m%d}-{digest}', 'model': best_name, 'threshold': THRESHOLD,
        'threshold_rule': 'integration default 0.6; retune when an Arabic validation set exists',
        'labels': list(final.classes_), 'label_map_from_promise': MAP_4 | {'other': 'non_functional'},
        'train_rows': int(len(final_rows)), 'train_rows_by_source': final_rows['source'].value_counts().to_dict(),
        'synthetic_share_of_train': float((final_rows['source'] == 'synthetic').mean()),
        'validation_promise': {n: short(r) for n, r in validation.items()},
        'test': {k: short(r) for k, r in test.items()},
        'arabic_test_status': ('scored on human-labelled gold clauses (1 labeller; rows marked context/goal/vague '
                               'are not requirements and are left out)' if labelled is not None else
                               'PENDING: no human labels yet. Fill data/requirements/gold_clauses_to_label.csv, '
                               'save it as gold_clauses_labelled.csv and rerun'),
        'python': platform.python_version(), 'sklearn': sklearn.__version__,
        'sha256': hashlib.sha256((out_dir / 'model.joblib').read_bytes()).hexdigest(),
        'trained_or_pretrained': 'trained from scratch (TF-IDF features)',
    }
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return manifest


def main():
    print('label file for the team:', write_label_file())
    data, labelled = load_dataset()
    en = data[data['source'] == 'promise']
    print(f"PROMISE: {len(en)} rows, split {en['split'].value_counts().to_dict()}, labels {en['label'].value_counts().to_dict()}")
    print(f"synthetic Arabic train rows: {(data['source'] == 'synthetic').sum()}; human gold labels: "
          f"{0 if labelled is None else len(labelled)}")
    m = train(data, labelled)
    print(json.dumps({k: m[k] for k in ('model_version', 'model', 'train_rows_by_source', 'synthetic_share_of_train',
                                        'arabic_test_status')}, indent=1, ensure_ascii=False))
    for k, r in m['validation_promise'].items():
        print(f'val {k:14s} macro_f1={r["macro_f1"]:.3f}')
    for k, r in m['test'].items():
        print(f'test {k:45s} macro_f1={r["macro_f1"]:.3f} present={r["macro_f1_present"]} acc={r["accuracy"]:.3f} '
              f'absent_pred={r["share_predicted_as_absent_label"]} per_class={r["per_class_f1"]} n={sum(r["support"].values())}')


if __name__ == '__main__':
    main()
