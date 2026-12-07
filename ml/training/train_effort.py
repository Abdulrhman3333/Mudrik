"""M3 4.5: effort estimator, regression vs ensembles. Run: python -m ml.training.train_effort

Data: Deep-SE story points (16 open-source Jira projects), downloaded by ml/notebooks/text_eda.ipynb
to data/local/text/deepse/ (git-ignored). Text = title + description.

Split (data/text/README.md): inside each project, issues ordered by issue-key number; oldest 60%
train, next 20% validation, newest 20% test. Nothing from the future is used to predict the past.

Two settings:
  within-project  one model per project, trained on that project's train+val, tested on its test part
  cross-project   leave one project out: train on all other projects, test on the held-out project's
                  test part (story points are team-relative, so this is expected to be worse)

Models: median and mean baselines, Ridge (TF-IDF), Random Forest, XGBoost (TF-IDF reduced by SVD +
simple counts) and a stacking ensemble of the three. Primary metric: MAE in story points.
Validation picks Ridge alpha only; the test part is scored once.

Artifact: models/effort/complexity.joblib (pooled Ridge used only for a low/medium/high complexity
hint) + manifest.json with every result and the use-the-model-or-fallback decision.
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
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import RandomForestRegressor, StackingRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge, RidgeCV
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

ROOT = Path(__file__).resolve().parents[2]
DEEPSE = ROOT / 'data' / 'local' / 'text' / 'deepse'
ARTIFACT = ROOT / 'models' / 'effort'
COUNT_COLS = ['n_title_words', 'n_desc_words', 'has_desc', 'n_code_tokens']
SEED = 42


# ---------- data ----------

def _key_number(key: str) -> int:
    m = re.search(r'(\d+)$', str(key))
    return int(m.group(1)) if m else -1


def add_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Simple counts next to the text: length and how 'technical' the issue looks."""
    df = df.copy()
    desc = df['description'].fillna('')
    df['text'] = df['title'].fillna('') + ' . ' + desc
    df['n_title_words'] = df['title'].fillna('').str.split().str.len()
    df['n_desc_words'] = desc.str.split().str.len()
    df['has_desc'] = (desc.str.strip() != '').astype(int)
    df['n_code_tokens'] = desc.str.count(r'[{}();=<>/\\_]')
    return df


def load_deepse(folder=DEEPSE) -> pd.DataFrame:
    """All projects with a time split per project (oldest 60% train, 20% val, newest 20% test)."""
    folder = Path(folder)
    files = sorted(folder.glob('*.csv'))
    if not files:
        raise FileNotFoundError(f'No Deep-SE CSVs in {folder}. Run ml/notebooks/text_eda.ipynb or see data/text/README.md')
    parts = []
    for f in files:
        df = pd.read_csv(f)
        df['project_id'] = f.stem
        df['order'] = df['issuekey'].map(_key_number)
        df = df.dropna(subset=['storypoint']).sort_values('order').reset_index(drop=True)
        n = len(df)
        cut1, cut2 = int(n * 0.6), int(n * 0.8)
        df['split'] = ['train'] * cut1 + ['val'] * (cut2 - cut1) + ['test'] * (n - cut2)
        parts.append(df)
    data = pd.concat(parts, ignore_index=True)
    data = data.rename(columns={'storypoint': 'story_points'})
    return add_counts(data)


# ---------- models ----------

def text_tfidf(max_features=5000):
    return TfidfVectorizer(max_features=max_features, ngram_range=(1, 2), min_df=2, sublinear_tf=True,
                           stop_words='english')


def ridge_model(alpha=10.0):
    feats = ColumnTransformer([('text', text_tfidf(), 'text'), ('counts', StandardScaler(), COUNT_COLS)])
    return Pipeline([('f', feats), ('reg', Ridge(alpha=alpha))])


def dense_features(n_components=100):
    """Trees work badly on 5000 sparse columns, so the text is squeezed to 100 SVD dimensions."""
    text = Pipeline([('tfidf', text_tfidf()), ('svd', TruncatedSVD(n_components=n_components, random_state=SEED))])
    return ColumnTransformer([('text', text, 'text'), ('counts', 'passthrough', COUNT_COLS)])


def rf_model():
    return Pipeline([('f', dense_features()),
                     ('reg', RandomForestRegressor(n_estimators=200, min_samples_leaf=3, n_jobs=-1, random_state=SEED))])


def xgb_model():
    return Pipeline([('f', dense_features()),
                     ('reg', XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                                          colsample_bytree=0.8, objective='reg:absoluteerror', n_jobs=2,
                                          random_state=SEED))])


def stacking_model(alpha=10.0):
    return StackingRegressor(
        estimators=[('ridge', ridge_model(alpha)), ('rf', rf_model()), ('xgb', xgb_model())],
        final_estimator=RidgeCV(alphas=[0.1, 1.0, 10.0]), cv=3, n_jobs=1)


MODELS = ['median', 'mean', 'ridge', 'rf', 'xgb', 'stacking']


def fit_predict(name, train, test, alpha=10.0):
    y = train['story_points'].to_numpy(float)
    if name == 'median':
        return np.full(len(test), np.median(y))
    if name == 'mean':
        return np.full(len(test), np.mean(y))
    model = {'ridge': lambda: ridge_model(alpha), 'rf': rf_model, 'xgb': xgb_model,
             'stacking': lambda: stacking_model(alpha)}[name]()
    model.fit(train, y)
    return np.clip(model.predict(test), 0, None)  # negative story points make no sense


def pick_alpha(train, val, alphas=(1.0, 10.0, 30.0, 100.0)):
    """The only tuning: Ridge alpha on the validation part."""
    scores = {a: mean_absolute_error(val['story_points'], fit_predict('ridge', train, val, a)) for a in alphas}
    return min(scores, key=scores.get)


# ---------- experiments ----------

def within_project(data: pd.DataFrame, models=MODELS, verbose=False) -> pd.DataFrame:
    rows = []
    for pid, df in data.groupby('project_id'):
        train, val, test = (df[df['split'] == s] for s in ('train', 'val', 'test'))
        alpha = pick_alpha(train, val)
        fit = pd.concat([train, val])
        for name in models:
            pred = fit_predict(name, fit, test, alpha)
            err = np.abs(test['story_points'].to_numpy(float) - pred)
            rows.append({'setting': 'within', 'project_id': pid, 'model': name, 'n_test': len(test),
                         'mae': float(err.mean()), 'mdae': float(np.median(err)), 'sum_abs_err': float(err.sum())})
        if verbose:
            best = min((r for r in rows if r['project_id'] == pid), key=lambda r: r['mae'])
            print(f'{pid:20s} n_test={len(test):4d} alpha={alpha:<5} best={best["model"]} mae={best["mae"]:.2f}')
    return pd.DataFrame(rows)


def cross_project(data: pd.DataFrame, models=('median', 'mean', 'ridge', 'xgb'), verbose=False) -> pd.DataFrame:
    """Leave one project out. Stacking and RF are skipped here to keep the run under a few minutes."""
    rows = []
    for pid in sorted(data['project_id'].unique()):
        fit = data[data['project_id'] != pid]
        test = data[(data['project_id'] == pid) & (data['split'] == 'test')]
        for name in models:
            pred = fit_predict(name, fit, test)
            err = np.abs(test['story_points'].to_numpy(float) - pred)
            rows.append({'setting': 'cross', 'project_id': pid, 'model': name, 'n_test': len(test),
                         'mae': float(err.mean()), 'mdae': float(np.median(err)), 'sum_abs_err': float(err.sum())})
        if verbose:
            print(f'cross {pid:20s} done')
    return pd.DataFrame(rows)


def summarize(res: pd.DataFrame) -> pd.DataFrame:
    """Per model: pooled MAE over all test issues, mean of per-project MAE, and projects won vs the median."""
    pooled = res.groupby(['setting', 'model']).apply(
        lambda g: pd.Series({'pooled_mae': g['sum_abs_err'].sum() / g['n_test'].sum(),
                             'mean_project_mae': g['mae'].mean(),
                             'mean_project_mdae': g['mdae'].mean()}), include_groups=False)
    med = res[res['model'] == 'median'].set_index(['setting', 'project_id'])['mae']
    wins = res.assign(med=res.set_index(['setting', 'project_id']).index.map(med))
    wins = wins.assign(beats=wins['mae'] < wins['med']).groupby(['setting', 'model'])['beats'].sum()
    return pooled.assign(projects_beating_median=wins).reset_index()


def decide(summary: pd.DataFrame) -> dict:
    """Use a model only if it beats the median baseline on pooled MAE AND in most projects."""
    w = summary[summary['setting'] == 'within'].set_index('model')
    base = float(w.loc['median', 'pooled_mae'])
    learned = w.drop(index=['median', 'mean'])
    best = learned['pooled_mae'].idxmin()
    gain = (base - float(learned.loc[best, 'pooled_mae'])) / base
    majority = int(learned.loc[best, 'projects_beating_median']) > 8  # more than half of 16 projects
    use = gain > 0.05 and majority
    return {
        'best_model': best, 'best_pooled_mae': float(learned.loc[best, 'pooled_mae']), 'median_pooled_mae': base,
        'relative_gain_vs_median': round(gain, 4),
        'projects_where_best_beats_median': int(learned.loc[best, 'projects_beating_median']),
        'use_model_for_numbers': False,  # Mudrik's SAR ranges always come from the company catalog (see note)
        'use_model_for_complexity_hint': bool(use),
        'note': ('Story points are team-relative and Mudrik has no real company history to convert them to hours, '
                 'so SAR ranges come from the catalog (fallback rule, build spec 9.3). The model is used only as a '
                 'low/medium/high complexity hint when it beats the median baseline by more than 5% pooled MAE and '
                 'in more than half of the projects.'),
    }


# ---------- final artifact ----------

def fit_complexity_model(data: pd.DataFrame, alpha=10.0):
    """Pooled Ridge on every project's train+val, target = story points ranked inside each project.

    Ranks (0..1) remove the team-specific scale, so one model can say 'this looks harder than most'.
    Cut points: below 1/3 low, above 2/3 high.
    """
    fit = data[data['split'] != 'test'].copy()
    fit['target'] = fit.groupby('project_id')['story_points'].rank(pct=True)
    model = ridge_model(alpha)
    model.fit(fit, fit['target'].to_numpy(float))
    test = data[data['split'] == 'test'].copy()
    test['target'] = test.groupby('project_id')['story_points'].rank(pct=True)
    pred = model.predict(test)
    to_class = lambda v: np.where(v < 1 / 3, 'low', np.where(v > 2 / 3, 'high', 'medium'))
    acc = float((to_class(pred) == to_class(test['target'].to_numpy())).mean())
    base_acc = float((to_class(test['target'].to_numpy()) == 'medium').mean())  # always say 'medium'
    return model, {'complexity_class_accuracy': acc, 'always_medium_accuracy': base_acc, 'test_rows': int(len(test))}


def save(model, manifest: dict, out_dir=ARTIFACT) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out_dir / 'complexity.joblib')
    manifest['sha256'] = hashlib.sha256((out_dir / 'complexity.joblib').read_bytes()).hexdigest()
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return manifest


def main():
    data = load_deepse()
    print(f'{len(data)} issues, {data.project_id.nunique()} projects; split sizes: {data.split.value_counts().to_dict()}')
    within = within_project(data, verbose=True)
    cross = cross_project(data, verbose=True)
    res = pd.concat([within, cross], ignore_index=True)
    out_csv = ROOT / 'ml' / 'results' / 'effort_by_project.csv'
    res.round(4).to_csv(out_csv, index=False)
    summary = summarize(res)
    print(summary.round(3).to_string(index=False))
    decision = decide(summary)
    print(json.dumps(decision, indent=1))
    model, cx = fit_complexity_model(data)
    print('complexity hint:', cx)
    data_hash = hashlib.sha256(pd.util.hash_pandas_object(data[['issuekey', 'story_points']]).values.tobytes()).hexdigest()[:8]
    manifest = {
        'model_version': f'effort-{date.today():%Y%m%d}-{data_hash}',
        'data': 'Deep-SE 16 projects, time split per project 60/20/20 by issue-key number',
        'rows': int(len(data)),
        'summary': summary.round(4).to_dict(orient='records'),
        'decision': decision,
        'complexity_hint': cx | {'model': 'ridge tfidf+counts on per-project story-point rank'},
        'fallback': 'catalog effort_hours_min/max x mean rate; max x 1.35 overhead (same rule as scripts/check_gold.py)',
        'python': platform.python_version(), 'sklearn': sklearn.__version__,
        'trained_or_pretrained': 'trained from scratch (TF-IDF features)',
        'synthetic_share_of_train': 0.0,
    }
    save(model, manifest)
    print('saved', ARTIFACT)


if __name__ == '__main__':
    main()
