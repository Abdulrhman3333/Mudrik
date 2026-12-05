"""4.4: change classifier training, artifact checks and the predict_change contract."""
import json

import pandas as pd
import pytest

from ml.inference import change
from ml.training import change_data as cd
from ml.training import train_change as tc


@pytest.fixture(scope='module')
def trained(tmp_path_factory):
    out = tmp_path_factory.mktemp('change_clf')
    result = tc.train(tc.load_dataset(raw_dir=out / 'no_raw'), out_dir=out)
    change._load.cache_clear()
    return out, result


def test_trains_and_writes_manifest_with_both_test_slices(trained):
    out, result = trained
    m = json.loads((out / 'manifest.json').read_text())
    assert m['test_rows'] == 240 and m['cv_rows'] == 177 and m['test'] is not None
    assert set(m['test_by_source']) == {'llm_holdout', 'human_review_cv5'}
    assert 0 < m['synthetic_share_of_train'] < 1  # real reviews join the final training set
    assert m['model'] in {'tfidf_logreg', 'tfidf_svm'} and 0 < m['threshold'] < 1
    assert result['validation']['tfidf_logreg']['macro_f1'] > result['validation']['majority']['macro_f1']


def test_predict_change_contract(trained):
    out, _ = trained
    r = change.predict_change('خل الخلفية سوداء', artifact_dir=str(out))
    assert set(r) == {'label', 'confidence', 'model_version', 'ask_question'}
    assert r['label'] in cd.LABELS and 0 <= r['confidence'] <= 1
    with pytest.raises(ValueError):
        change.predict_change('   ', artifact_dir=str(out))


def test_missing_or_tampered_artifact_fails_clearly(trained, tmp_path):
    change._load.cache_clear()
    with pytest.raises(FileNotFoundError, match='train_change'):
        change.predict_change('hi', artifact_dir=str(tmp_path))
    out, _ = trained
    bad = tmp_path / 'bad'
    bad.mkdir()
    (bad / 'model.joblib').write_bytes((out / 'model.joblib').read_bytes() + b'x')
    (bad / 'manifest.json').write_text((out / 'manifest.json').read_text())
    with pytest.raises(ValueError, match='checksum'):
        change.predict_change('hi', artifact_dir=str(bad))
    change._load.cache_clear()


def test_generated_rows_never_enter_test():
    human = cd.build(pd.DataFrame([{'text': f'{l} msg {i}', 'label': l, 'language': 'en', 'writer': 'w'}
                                   for l in cd.LABELS for i in range(4)]))
    test_text = human.loc[human.split == 'test', 'text'].iloc[0]
    gen = pd.DataFrame({'text': [test_text, 'brand new message'], 'label': ['cosmetic', 'feature'], 'language': ['en', 'en']})
    out = cd.add_generated(human, gen)
    added = out[out.source == 'synthetic']
    assert list(added.text) == ['brand new message'] and set(added.split) == {'train'}
    assert cd.audit(out)['train_sources_in_test'] == 0


def test_test_slices_stay_out_of_train_and_near_duplicates_are_dropped():
    data = cd.add_test_slice(pd.DataFrame(columns=cd.COLUMNS),
                             pd.DataFrame({'text': ['make the order button green please'], 'label': ['cosmetic'], 'language': ['en']}),
                             'llm_holdout', 't')
    gen = pd.DataFrame({'text': ['make the order button green please!!', 'add apple pay at checkout'],
                        'label': ['cosmetic', 'feature'], 'language': ['en', 'en']})
    data = cd.add_generated(data, gen)
    data, dropped = cd.drop_near_duplicates(data)
    assert dropped == 0 or list(data.loc[data.split == 'train', 'text']) == ['add apple pay at checkout']
    assert list(data.loc[data.split == 'train', 'text']) == ['add apple pay at checkout']
    audit = cd.audit(data)
    assert audit['duplicate_text_leak'] == 0 and audit['train_sources_in_test'] == 0


def test_threshold_rule():
    import numpy as np
    labels = ['a', 'b']
    proba = np.array([[0.9, 0.1]] * 20 + [[0.55, 0.45]] * 20)
    y = ['a'] * 20 + ['b'] * 20  # confident rows right, unsure rows wrong
    t, _ = tc.choose_threshold(proba, y, labels)
    assert 0.55 < t <= 0.9
    assert tc.choose_threshold(proba[:5], y[:5], labels)[0] == tc.DEFAULT_THRESHOLD
