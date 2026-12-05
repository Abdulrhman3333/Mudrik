"""0.3 / 0.4: the frozen contract and the demo company must always agree."""
import csv
import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.schemas import AppSpec, CatalogRow, CompanyProfile, PastProject, RateRow

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / 'data' / 'demo_company'
EXAMPLE = json.loads((ROOT / 'contracts' / 'example_spec.json').read_text(encoding='utf-8'))


def load_catalog():
    with open(DEMO / 'catalog.csv', encoding='utf-8', newline='') as f:
        rows = []
        for row in csv.DictReader(f):
            for key in ('platforms', 'requires'):
                row[key] = json.loads(row[key])
            row['variant_group'] = row['variant_group'] or None
            rows.append(CatalogRow.model_validate(row))
    return rows


def test_example_spec_is_valid():
    AppSpec.model_validate(EXAMPLE)


@pytest.mark.parametrize('break_it', [
    lambda s: s['screens'][0]['components'].append({'id': 'x', 'type': 'IframeEmbed'}),  # unknown component
    lambda s: s['screens'][0]['components'][-1].update(action={'type': 'navigate', 'screen_id': 's_nowhere'}),
    lambda s: s['features'].append({'id': 'f_x', 'status': 'included', 'title': 'x'}),  # no catalog link
    lambda s: s['features'][0].update(requires=['f_missing']),
    lambda s: s['navigation'].update(initial_screen_id='s_missing'),
    lambda s: s['theme'].update(primary='red'),
    lambda s: s['constraints'].update(budget_sar_min=50000, budget_sar_max=1000),
    lambda s: s.update(html='<script>alert(1)</script>'),  # extra fields are forbidden
    lambda s: s['screens'][1]['components'][0].update(id='c_login_bar'),  # duplicate id
])
def test_invalid_specs_are_rejected(break_it):
    spec = deepcopy(EXAMPLE)
    break_it(spec)
    with pytest.raises(ValidationError):
        AppSpec.model_validate(spec)


def test_catalog_is_valid_and_self_consistent():
    rows = load_catalog()
    ids = [r.id for r in rows]
    assert len(ids) == len(set(ids))
    assert len(rows) >= 60
    for r in rows:
        assert set(r.requires) <= set(ids), r.id
    assert {r.category for r in rows} == {'shared', 'ordering', 'booking', 'listings'}


def test_example_features_exist_in_catalog():
    catalog = {r.id for r in load_catalog()}
    for feature in EXAMPLE['features']:
        if feature.get('catalog_id'):
            assert feature['catalog_id'] in catalog, feature['catalog_id']


def test_rates_company_and_past_projects():
    with open(DEMO / 'rates.csv', encoding='utf-8', newline='') as f:
        rates = [RateRow.model_validate(r) for r in csv.DictReader(f)]
    assert rates
    company = CompanyProfile.model_validate_json((DEMO / 'company.json').read_text(encoding='utf-8'))
    assert company.demo_data
    catalog = {r.id: r for r in load_catalog()}
    projects = [PastProject.model_validate(p)
                for p in json.loads((DEMO / 'past_projects.json').read_text(encoding='utf-8'))]
    assert len(projects) == 10
    for p in projects:
        assert p.demo_data
        assert set(p.features) <= set(catalog), p.id
        for fid in p.features:  # every dependency is in the project
            assert set(catalog[fid].requires) <= set(p.features), (p.id, fid)
