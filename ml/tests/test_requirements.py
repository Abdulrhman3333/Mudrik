"""4.3: requirement classifier data rules, artifact checks and the predict_requirement contract."""
import json

import pandas as pd
import pytest

from ml.inference import requirements as req
from ml.training import train_requirements as tr


def test_gold_clauses_keep_numbers_whole():
    clauses = tr.gold_clauses()
    assert len(clauses) > 150 and clauses['clause_id'].is_unique
    assert not clauses['text'].str.fullmatch(r'0+.*').any()  # '50,000' is not cut into '50' and '000'
    assert clauses['text'].str.contains('50,000').any()


def test_synthetic_file_is_clean():
    gen = pd.read_csv(tr.GENERATED_AR)
    assert set(gen['label']) == set(tr.LABELS)
    assert gen['text'].is_unique
    gold = set(tr.gold_clauses()['text'])
    assert not gold & set(gen['text'])  # no test sentence in the training file


def test_labelled_file_rejects_unknown_labels(tmp_path):
    p = tmp_path / 'x.csv'
    pd.DataFrame({'text': ['a b c'], 'label': ['pretty'], 'language': ['ar']}).to_csv(p, index=False)
    with pytest.raises(ValueError, match='unknown labels'):
        tr.load_labelled(p)
    pd.DataFrame({'text': ['a b c'], 'label': [''], 'language': ['ar']}).to_csv(p, index=False)
    assert tr.load_labelled(p) is None  # nothing labelled yet


needs_promise = pytest.mark.skipif(not tr.PROMISE.exists(), reason='PROMISE_exp not downloaded (see data/text/README.md)')


@pytest.fixture(scope='module')
def trained(tmp_path_factory):
    if not tr.PROMISE.exists():
        pytest.skip('PROMISE_exp not downloaded')
    out = tmp_path_factory.mktemp('req_clf')
    data, labelled = tr.load_dataset()
    manifest = tr.train(data, labelled, out_dir=out)
    req._load.cache_clear()
    return out, manifest


@needs_promise
def test_project_split_has_no_shared_projects():
    df = tr.read_promise_arff()
    df['split'] = tr.group_split(df, 'project_id')
    groups = df.groupby('split')['project_id'].apply(set)
    assert not (groups['train'] & groups['test']) and not (groups['val'] & groups['test'])


@needs_promise
def test_beats_majority_and_writes_manifest(trained):
    out, m = trained
    saved = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    assert saved['model_version'] == m['model_version']
    best = m['model']
    assert m['test'][f'en_only/{best}/promise_test']['macro_f1'] > m['test']['en_only/majority/promise_test']['macro_f1']
    assert 0 < m['synthetic_share_of_train'] < 1


@needs_promise
def test_predict_contract_and_tamper_check(trained, tmp_path):
    out, _ = trained
    r = req.predict_requirement('أبي الألوان تكون هادية', artifact_dir=str(out))
    assert set(r) == {'label', 'confidence', 'model_version', 'ask_question'}
    assert r['label'] in tr.LABELS and 0 <= r['confidence'] <= 1
    with pytest.raises(ValueError):
        req.predict_requirement(' ', artifact_dir=str(out))
    req._load.cache_clear()
    with pytest.raises(FileNotFoundError, match='train_requirements'):
        req.predict_requirement('hi', artifact_dir=str(tmp_path))
    bad = tmp_path / 'bad'
    bad.mkdir()
    (bad / 'model.joblib').write_bytes((out / 'model.joblib').read_bytes() + b'x')
    (bad / 'manifest.json').write_text((out / 'manifest.json').read_text(encoding='utf-8'), encoding='utf-8')
    with pytest.raises(ValueError, match='checksum'):
        req.predict_requirement('hi', artifact_dir=str(bad))
    req._load.cache_clear()
