"""3.2: the browser fixture that exercises every component type is a valid App Spec.

frontend/tests/e2e/all_components.spec.json is the coffee example plus one screen with the types
the example does not use (ProductCard, BottomTabs, TabBar) and the 3.4 cosmetic props. The e2e
test components.e2e.mjs renders it; this test keeps it valid against the canonical schema.
"""
import json
from pathlib import Path
from typing import get_args

from backend.schemas import AppSpec, ComponentType
from backend.services.patch import PROP_RULES

FIXTURE = Path(__file__).resolve().parents[2] / 'frontend' / 'tests' / 'e2e' / 'all_components.spec.json'


def test_fixture_is_a_valid_app_spec_with_every_component_type():
    spec = AppSpec.model_validate(json.loads(FIXTURE.read_text(encoding='utf-8')))
    used = {c.type for s in spec.screens for c in s.components}
    assert used == set(get_args(ComponentType))


def test_fixture_props_follow_the_edit_rules():
    spec = json.loads(FIXTURE.read_text(encoding='utf-8'))
    for screen in spec['screens']:
        for c in screen['components']:
            for key, value in c.get('props', {}).items():
                rule = PROP_RULES.get(key)
                assert rule is None or rule[0](value), (c['id'], key, value)
