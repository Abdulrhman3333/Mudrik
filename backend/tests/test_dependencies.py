import pytest

from backend.rules.dependencies import with_dependencies
from backend.rules.feasibility import check_feasibility
from backend.services.spec_builder import load_catalog


def test_dependencies_precede_dependents_once():
    catalog = load_catalog()
    ids = with_dependencies(['order_tracking_live_map', 'search_basic', 'order_tracking_live_map'], catalog)
    assert len(set(ids)) == len(ids)
    assert 'google_maps_view' in ids and 'search_basic' in ids
    for row in catalog:
        if row['id'] in ids:
            assert all(ids.index(dep) < ids.index(row['id']) for dep in row['requires'])


@pytest.mark.parametrize('rows,requested,problem', [
    ([('a', ['b']), ('b', ['a'])], [], 'cycle'),
    ([('a', ['b'])], [], 'unknown'),
    ([('a', []), ('a', [])], [], 'Duplicate'),
    ([('a', [])], ['b'], 'Unknown'),
])
def test_invalid_catalog_or_request(rows, requested, problem):
    with pytest.raises(ValueError, match=problem):
        with_dependencies(requested, [dict(id=cid, requires=deps) for cid, deps in rows])


def test_feasibility_uses_catalog_evidence():
    ids = ['menu_catalog', 'mada_payment', 'driver_app', 'unlisted']
    result = check_feasibility(ids, load_catalog())
    assert [r['status'] for r in result] == ['supported', 'needs_provider_setup', 'not_offered', 'unknown']
    assert [r['source'] for r in result] == [f'catalog:{i}' for i in ids[:-1]] + [None]
    assert 'web' in check_feasibility(['phone_otp_login'], load_catalog(), ['web'])[0]['reason']
