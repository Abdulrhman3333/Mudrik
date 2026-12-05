"""M4 2.3: build data/change_requests.csv from the team's hand-written messages.

Flow (see docs/change_label_guide.md):
1. Each member writes messages in data/change_requests/raw/<name>.csv (text, label, language, writer).
2. ``build`` merges them, checks labels, removes duplicates and puts **half of the human messages
   (at most 300) in test**, stratified by label, before any generation.
3. ``agreement_sheet`` picks 200 human messages for a second person to label blind; ``kappa``
   scores the two labellers (target 0.7 or more).
4. ``add_synthetic`` adds checked LLM paraphrases of *train* messages only. A paraphrase keeps its
   parent's group_id, so a message and its paraphrases never sit in different splits.
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

LABELS = ['cosmetic', 'content', 'structural', 'feature', 'vague', 'question']
LANGUAGES = ['ar', 'en', 'mixed']
COLUMNS = ['id', 'text', 'label', 'language', 'source', 'split', 'group_id', 'writer']
MAX_TEST = 300


def normalize(text: str) -> str:
    """Key for duplicate checks: lower case, single spaces, no tatweel or trailing punctuation."""
    return ' '.join(str(text).replace('ـ', '').lower().split()).strip(' .!?،؟')


def load_raw(raw_dir: Path) -> pd.DataFrame:
    """Read every member file. The writer defaults to the file name."""
    frames = []
    for path in sorted(Path(raw_dir).glob('*.csv')):
        df = pd.read_csv(path, dtype=str).fillna('')
        if 'writer' not in df:
            df['writer'] = ''
        df['writer'] = df['writer'].replace('', path.stem)
        frames.append(df[['text', 'label', 'language', 'writer']])
    if not frames:
        raise FileNotFoundError(f'no member files in {raw_dir}')
    out = pd.concat(frames, ignore_index=True)
    for col in ('text', 'label', 'language'):
        out[col] = out[col].str.strip()
    out['label'] = out['label'].str.lower()
    out['language'] = out['language'].str.lower()
    return out


def problems_in(df: pd.DataFrame) -> list[str]:
    """Rows that break the guide: empty text, unknown label or language."""
    issues = []
    for i, r in df.iterrows():
        if not r['text']:
            issues.append(f'row {i} ({r["writer"]}): empty text')
        if r['label'] not in LABELS:
            issues.append(f'row {i} ({r["writer"]}): label "{r["label"]}" not in {LABELS}')
        if r['language'] not in LANGUAGES:
            issues.append(f'row {i} ({r["writer"]}): language "{r["language"]}" not in {LANGUAGES}')
    return issues


def build(raw: pd.DataFrame, seed: int = 42, max_test: int = MAX_TEST) -> pd.DataFrame:
    """Human messages -> table with ids, groups and a train/test split made before any generation."""
    issues = problems_in(raw)
    if issues:
        raise ValueError('fix these rows first:\n' + '\n'.join(issues[:20]))
    df = raw.copy()
    df['key'] = df['text'].map(normalize)
    dupes = df.duplicated('key', keep='first')
    if dupes.any():
        print(f'dropped {dupes.sum()} duplicate messages')
    df = df[~dupes].reset_index(drop=True)
    df['id'] = [f'h{i:04d}' for i in range(len(df))]
    df['group_id'] = df['id']
    df['source'] = 'human'
    n_test = min(max_test, len(df) // 2)
    rng = random.Random(seed)
    test_ids = set()
    for label, part in df.groupby('label'):  # stratified: each label keeps its share in test
        ids = sorted(part['id'])
        rng.shuffle(ids)
        test_ids.update(ids[:round(len(ids) * n_test / len(df))])
    df['split'] = ['test' if i in test_ids else 'train' for i in df['id']]
    return df[COLUMNS]


def agreement_sheet(data: pd.DataFrame, n: int = 200, seed: int = 42) -> pd.DataFrame:
    """n human messages with the writer's label as label_a and an empty label_b for a blind second labeller."""
    human = data[data['source'] == 'human']
    pick = human.sample(min(n, len(human)), random_state=seed)
    return pd.DataFrame({'id': pick['id'], 'text': pick['text'], 'label_a': pick['label'], 'label_b': ''})


def kappa(sheet: pd.DataFrame) -> dict:
    """Cohen's kappa on rows where both labels are filled, plus where the two disagree most."""
    done = sheet[(sheet['label_b'].fillna('') != '')]
    k = float(cohen_kappa_score(done['label_a'], done['label_b'], labels=LABELS))
    pairs = done[done['label_a'] != done['label_b']].groupby(['label_a', 'label_b']).size()
    return {'kappa': k, 'n': int(len(done)), 'agreement': float((done['label_a'] == done['label_b']).mean()),
            'top_confusions': pairs.sort_values(ascending=False).head(5).to_dict()}


def add_synthetic(data: pd.DataFrame, synthetic: pd.DataFrame) -> pd.DataFrame:
    """Append checked paraphrases. Each row needs parent_id (a train message), text, checked == 'yes'.

    The paraphrase copies the parent's label, language and group, and always goes to train.
    """
    parents = data.set_index('id')
    bad = [p for p in synthetic['parent_id'] if p not in parents.index or parents.loc[p, 'split'] != 'train']
    if bad:
        raise ValueError(f'paraphrases must come from train messages only; bad parents: {bad[:10]}')
    checked = synthetic[synthetic['checked'].str.lower() == 'yes']
    rows = pd.DataFrame({
        'id': [f's{i:05d}' for i in range(len(checked))],
        'text': checked['text'].values,
        'label': [parents.loc[p, 'label'] for p in checked['parent_id']],
        'language': [parents.loc[p, 'language'] for p in checked['parent_id']],
        'source': 'synthetic', 'split': 'train',
        'group_id': [parents.loc[p, 'group_id'] for p in checked['parent_id']],
        'writer': 'llm',
    })
    out = pd.concat([data, rows], ignore_index=True)
    test_keys = set(out.loc[out['split'] == 'test', 'text'].map(normalize))
    leaked = rows['text'].map(normalize).isin(test_keys)
    return out[~out['id'].isin(rows.loc[leaked, 'id'])].reset_index(drop=True)


def add_generated(data: pd.DataFrame, generated: pd.DataFrame, writer: str = 'llm', prefix: str = 'g') -> pd.DataFrame:
    """Append stand-alone synthetic messages (no human parent): train only, each its own group.

    Rows that repeat a test message are dropped, so synthetic text can never leak into test.
    """
    gen = generated.copy()
    for col in ('text', 'label', 'language'):
        gen[col] = gen[col].astype(str).str.strip()
    gen['label'], gen['language'] = gen['label'].str.lower(), gen['language'].str.lower()
    gen['writer'] = writer
    issues = problems_in(gen)
    if issues:
        raise ValueError('fix these generated rows first:\n' + '\n'.join(issues[:20]))
    test_keys = set(data.loc[data['split'] == 'test', 'text'].map(normalize))
    seen = set(data['text'].map(normalize))
    keep = [k not in test_keys and k not in seen for k in gen['text'].map(normalize)]
    gen = gen[keep].drop_duplicates('text').reset_index(drop=True)
    ids = [f'{prefix}{i:05d}' for i in range(len(gen))]
    rows = pd.DataFrame({'id': ids, 'text': gen['text'], 'label': gen['label'], 'language': gen['language'],
                         'source': 'synthetic', 'split': 'train', 'group_id': ids, 'writer': writer})
    return pd.concat([data, rows], ignore_index=True)


TEST_SOURCES = ('human', 'human_review', 'llm_holdout')


def add_test_slice(data: pd.DataFrame, frame: pd.DataFrame, source: str, prefix: str, split: str = 'test') -> pd.DataFrame:
    """Append a held-out slice. Each row is its own group.

    split 'test': never trained on. split 'cv': scored by k-fold cross-validation (each fold is
    predicted by a model that never saw it) and used for training the final model.

    source 'human_review': real app reviews relabelled into the 6 classes (two labellers, adjudicated).
    source 'llm_holdout': messages written by a different LLM than the training data, test only.
    """
    df = frame.copy()
    for col in ('text', 'label', 'language'):
        df[col] = df[col].astype(str).str.strip()
    df['label'], df['language'] = df['label'].str.lower(), df['language'].str.lower()
    df['writer'] = frame['writer'] if 'writer' in frame else source
    issues = problems_in(df)
    if issues:
        raise ValueError(f'fix these {source} rows first:\n' + '\n'.join(issues[:20]))
    seen = set(data['text'].map(normalize))
    df = df[~df['text'].map(normalize).isin(seen)].drop_duplicates('text').reset_index(drop=True)
    ids = [f'{prefix}{i:04d}' for i in range(len(df))]
    rows = pd.DataFrame({'id': ids, 'text': df['text'], 'label': df['label'], 'language': df['language'],
                         'source': source, 'split': split, 'group_id': ids, 'writer': df['writer']})
    return pd.concat([data, rows], ignore_index=True)


def drop_near_duplicates(data: pd.DataFrame, threshold: float = 0.85) -> tuple[pd.DataFrame, int]:
    """Remove train rows whose character n-gram cosine to any test row is >= threshold.

    Exact duplicates are caught by normalize(); this also catches the same sentence with one word changed.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    train, test = data[data['split'] == 'train'], data[data['split'] != 'train']
    if train.empty or test.empty:
        return data, 0
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5)).fit(data['text'])
    sim = (vec.transform(train['text']) @ vec.transform(test['text']).T).max(axis=1).toarray().ravel()
    drop = train.index[sim >= threshold]
    return data.drop(index=drop).reset_index(drop=True), int(len(drop))


def audit(data: pd.DataFrame) -> dict:
    """Leakage and balance checks for the final file. Every *_leak value must be 0."""
    groups = data.groupby('group_id')['split'].nunique()
    keys = data.assign(key=data['text'].map(normalize)).groupby('key')['split'].nunique()
    test = data[data['split'] != 'train']
    return {
        'rows': int(len(data)),
        'group_leak': int((groups > 1).sum()),
        'duplicate_text_leak': int((keys > 1).sum()),
        'train_sources_in_test': int((~test['source'].isin(TEST_SOURCES)).sum()),
        'test_rows_by_source': test['source'].value_counts().to_dict(),
        'test_rows': int((data['split'] == 'test').sum()),
        'cv_rows': int((data['split'] == 'cv').sum()),
        'synthetic_share_of_train': float((data.loc[data['split'] == 'train', 'source'] == 'synthetic').mean()),
        'train_rows_by_writer': data.loc[data['split'] == 'train', 'writer'].value_counts().to_dict(),
        'labels_by_split': data.groupby(['split', 'label']).size().unstack(fill_value=0).to_dict('index'),
    }
