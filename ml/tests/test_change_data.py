"""2.3: change-request data pipeline on a small fake team."""
import pandas as pd
import pytest

from ml.training import change_data as cd


def fake_raw(n_per_label=10):
    rows = []
    for label in cd.LABELS:
        for i in range(n_per_label):
            rows.append({'text': f'{label} message {i}', 'label': label, 'language': 'ar', 'writer': f'w{i % 4}'})
    return pd.DataFrame(rows)


def test_build_splits_half_stratified_and_human_only():
    data = cd.build(fake_raw())
    assert len(data) == 60
    assert (data['split'] == 'test').sum() == 30
    assert set(data.groupby('label')['split'].apply(lambda s: (s == 'test').sum())) == {5}
    assert cd.audit(data)['train_sources_in_test'] == 0


def test_test_size_caps_at_300():
    data = cd.build(fake_raw(n_per_label=120))  # 720 human messages
    assert (data['split'] == 'test').sum() == 300


def test_bad_rows_and_duplicates():
    raw = fake_raw(2)
    raw.loc[0, 'label'] = 'colour'
    with pytest.raises(ValueError, match='not in'):
        cd.build(raw)
    raw = fake_raw(2)
    raw.loc[len(raw)] = {'text': 'Cosmetic Message 0!', 'label': 'cosmetic', 'language': 'en', 'writer': 'x'}
    assert len(cd.build(raw)) == 12


def test_synthetic_only_from_train_and_kept_in_group():
    data = cd.build(fake_raw())
    train_id = data.loc[data.split == 'train', 'id'].iloc[0]
    test_id = data.loc[data.split == 'test', 'id'].iloc[0]
    with pytest.raises(ValueError, match='train messages only'):
        cd.add_synthetic(data, pd.DataFrame({'parent_id': [test_id], 'text': ['x'], 'checked': ['yes']}))
    test_text = data.loc[data.id == test_id, 'text'].iloc[0]
    synth = pd.DataFrame({'parent_id': [train_id, train_id, train_id],
                          'text': ['para one', 'para two', test_text.upper()], 'checked': ['yes', 'no', 'yes']})
    out = cd.add_synthetic(data, synth)
    added = out[out.source == 'synthetic']
    assert list(added['text']) == ['para one']  # unchecked dropped, copy of a test message dropped
    assert added['group_id'].iloc[0] == train_id
    report = cd.audit(out)
    assert report['group_leak'] == 0 and report['duplicate_text_leak'] == 0


def test_kappa_sheet():
    data = cd.build(fake_raw())
    sheet = cd.agreement_sheet(data, n=40)
    sheet['label_b'] = sheet['label_a']
    sheet.loc[sheet.index[:4], 'label_b'] = 'vague'
    r = cd.kappa(sheet)
    assert r['n'] == 40 and 0.8 < r['kappa'] < 1.0


def test_load_raw_reads_member_files(tmp_path):
    (tmp_path / 'omar.csv').write_text('text,label,language\nخل الزر أخضر,Cosmetic, AR\n', encoding='utf-8')
    (tmp_path / 'rawan.csv').write_text('text,label,language,writer\nadd apple pay,feature,en,Rawan A\n', encoding='utf-8')
    raw = cd.load_raw(tmp_path)
    assert list(raw['writer']) == ['omar', 'Rawan A']
    assert list(raw['label']) == ['cosmetic', 'feature'] and list(raw['language']) == ['ar', 'en']
