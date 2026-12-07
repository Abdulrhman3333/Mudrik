"""4.6: recommender contract, catalog rules and the frozen evaluation split."""
import json

import pytest

from ml.inference import recommender as rec
from ml.training import train_recommender as trn


@pytest.fixture(scope='module')
def model():
    return rec.Recommender(rec.load_reference(), rec.load_catalog(), **trn.PARAMS)


def test_reference_apps_use_catalog_ids_and_frozen_split():
    apps, catalog = rec.load_reference(), rec.load_catalog()
    assert not {f for a in apps for f in a['features']} - set(catalog)
    assert len({a['app_id'] for a in apps}) == len(apps) == 54
    for cat in ('ordering', 'booking', 'listings'):
        assert sum(a['category'] == cat and a['split'] == 'test' for a in apps) == trn.TEST_PER_CATEGORY


def test_never_suggests_known_or_unoffered_or_other_category(model):
    catalog = rec.load_catalog()
    known = ['menu_catalog', 'cart']
    for method in rec.METHODS:
        out = model.recommend('ordering', known, limit=10, method=method)
        assert len(out) == 10
        for s in out:
            row = catalog[s['catalog_id']]
            assert s['catalog_id'] not in known
            assert row['status'] != 'not_offered' and row['category'] in ('ordering', 'shared')
            assert s['reason']
        assert [s['score'] for s in out] == sorted((s['score'] for s in out), reverse=True)


def test_cold_start_falls_back_to_popularity(model):
    out = model.recommend('booking', [], method='knn')
    assert len(out) == 5 and all('booking apps have it' in s['reason'] for s in out)


def test_rules_are_real_conditional_shares():
    baskets = [{'a', 'b'}, {'a', 'b'}, {'a'}, {'c'}]
    r = rec.Recommender([], {}, min_support=0.25, min_confidence=0.5)._apriori(baskets)
    conf = {(tuple(sorted(lhs)), y): c for lhs, y, c, _ in r}
    assert conf[(('a',), 'b')] == pytest.approx(2 / 3) and conf[(('b',), 'a')] == 1.0


def test_served_recommend_contract():
    if not rec.MANIFEST.exists():
        pytest.skip('run python -m ml.training.train_recommender first')
    out = rec.recommend('ordering', ['menu_catalog'], limit=3)
    assert len(out) == 3 and set(out[0]) == {'catalog_id', 'score', 'reason'}
    with pytest.raises(ValueError):
        rec.recommend('spaceships', [])
    m = json.loads(rec.MANIFEST.read_text(encoding='utf-8'))
    assert m['method'] in rec.METHODS
