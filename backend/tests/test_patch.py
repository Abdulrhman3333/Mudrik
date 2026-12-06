"""3.4: component patches, the allowlist, versions/undo, and the scripted edits (at least 20 cosmetic)."""
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import backend.main as main
from backend.repository import load_fixture_spec
from backend.services.llm import LLMError, LLMNotConfigured, LLMService
from backend.services.patch import COSMETIC_PROPS, PatchRejected, apply_edit, change_type, find_component

client = TestClient(main.app)
ROOT = Path(__file__).resolve().parents[2]
EDITS = json.loads((ROOT / 'data' / 'scripted_edits.json').read_text(encoding='utf-8'))
FIXTURE = load_fixture_spec().model_dump(mode='json')


def component(spec: dict, cid: str) -> dict:
    i, j = find_component(spec, cid)
    return spec['screens'][i]['components'][j]


# ---- apply_edit ---------------------------------------------------------
def test_relative_and_absolute_paths_are_equivalent():
    i, j = find_component(FIXTURE, 'c_prod_add')
    a = apply_edit(FIXTURE, [{'op': 'replace', 'path': '/props/size', 'value': 'md'}], 'c_prod_add')
    b = apply_edit(FIXTURE, [{'op': 'replace', 'path': f'/screens/{i}/components/{j}/props/size', 'value': 'md'}], 'c_prod_add')
    assert a == b and component(a, 'c_prod_add')['props']['size'] == 'md'


def test_input_spec_is_not_mutated():
    before = json.dumps(FIXTURE, sort_keys=True)
    apply_edit(FIXTURE, [{'op': 'replace', 'path': '/props/size', 'value': 'sm'}], 'c_prod_add')
    assert json.dumps(FIXTURE, sort_keys=True) == before


@pytest.mark.parametrize('patch, cid, reason', [
    ([{'op': 'replace', 'path': '/action', 'value': None}], 'c_prod_add', 'outside'),
    ([{'op': 'replace', 'path': '/type', 'value': 'Banner'}], 'c_prod_add', 'outside'),
    ([{'op': 'replace', 'path': '/id', 'value': 'x'}], 'c_prod_add', 'outside'),
    ([{'op': 'replace', 'path': '/screens/0/components/0/props/label', 'value': 'x'}], 'c_prod_add', 'outside'),
    ([{'op': 'remove', 'path': '/features/0'}], 'c_prod_add', 'outside'),
    ([{'op': 'replace', 'path': '/theme/primary', 'value': '#000000'}], 'c_prod_add', 'outside'),
    ([{'op': 'move', 'from': '/props/label', 'path': '/props/x'}], 'c_prod_add', 'not allowed'),
    ([{'op': 'replace', 'path': '/props/label', 'value': {'type': 'navigate'}}], 'c_prod_add', 'plain'),
    ([{'op': 'replace', 'path': '/props/label', 'value': 'https://evil.example'}], 'c_prod_add', 'URL'),
    ([{'op': 'replace', 'path': '/props/size', 'value': 'huge'}], 'c_prod_add', 'sm, md or lg'),
    ([{'op': 'replace', 'path': '/props/columns', 'value': 9}], 'c_home_grid', '1 to 3'),
    ([{'op': 'replace', 'path': '/props/data', 'value': 'other_pack'}], 'c_home_grid', 'cannot be edited'),
    ([{'op': 'replace', 'path': '/props/methods', 'value': ['apple_pay']}], 'c_chk_pay', 'cannot be edited'),
    ([{'op': 'add', 'path': '/props/onclick', 'value': 'x'}], 'c_prod_add', 'cannot be edited'),
    ([{'op': 'replace', 'path': '/props/label', 'value': 'x' * 301}], 'c_prod_add', 'longer'),
    ([{'op': 'replace', 'path': '/props/missing_key/x', 'value': 1}], 'c_prod_add', 'cannot be edited'),
    ([{'op': 'replace', 'path': '/props/label', 'value': 'أضف للسلة'}], 'c_prod_add', 'changes nothing'),
    ([{'op': 'replace', 'path': '/props/label', 'value': 'x'}] * 21, 'c_prod_add', 'more than'),
    ([], 'c_prod_add', 'non-empty'),
    ([{'op': 'replace', 'path': '/props/label', 'value': 'x'}], 'c_missing', 'Unknown component'),
])
def test_rejected_patches(patch, cid, reason):
    with pytest.raises(PatchRejected, match=reason):
        apply_edit(FIXTURE, patch, cid)


# ---- API ----------------------------------------------------------------
def new_session() -> str:
    return client.post('/sessions').json()['id']


def test_patch_endpoint_appends_version_and_undo_restores():
    sid = new_session()
    r = client.post(f'/sessions/{sid}/patch', json={'selected_component_id': 'c_prod_add', 'expected_version': 1,
                                                   'patch': [{'op': 'replace', 'path': '/props/size', 'value': 'sm'}]})
    assert r.status_code == 200 and r.json()['version'] == 2
    assert component(r.json()['spec'], 'c_prod_add')['props']['size'] == 'sm'
    u = client.post(f'/sessions/{sid}/undo', json={'expected_version': 2}).json()
    assert u['version'] == 3 and component(u['spec'], 'c_prod_add')['props']['size'] == 'lg'
    assert client.get(f'/sessions/{sid}/spec', params={'version': 2}).json()['spec_version'] == 2


def test_rejected_patch_is_422_and_keeps_version():
    sid = new_session()
    r = client.post(f'/sessions/{sid}/patch', json={'selected_component_id': 'c_prod_add', 'expected_version': 1,
                                                   'patch': [{'op': 'replace', 'path': '/action', 'value': None}]})
    assert r.status_code == 422
    assert client.get(f'/sessions/{sid}/versions').json()['latest'] == 1


def test_stale_patch_is_409():
    sid = new_session()
    body = {'selected_component_id': 'c_prod_add', 'expected_version': 1,
            'patch': [{'op': 'replace', 'path': '/props/size', 'value': 'sm'}]}
    assert client.post(f'/sessions/{sid}/patch', json=body).status_code == 200
    assert client.post(f'/sessions/{sid}/patch', json=body).status_code == 409


# ---- acceptance: 20 scripted cosmetic edits, each correct and < 3 s -------
COSMETIC = [e for e in EDITS if e['change_type'] == 'cosmetic']


def test_scripted_edits_include_20_truly_cosmetic_edits():
    """Plan 3.4 done-when: 20 scripted cosmetic edits. Cosmetic per docs/change_label_guide.md means
    look only (colour, size, radius, spacing); text, layout and navigation edits are labelled apart."""
    assert len({e['id'] for e in EDITS}) == len(EDITS)
    assert len(COSMETIC) >= 20


def test_scripted_edits_cover_the_7_1_set_of_100():
    """Plan 7.1: '100 scripted edits: applied correctly, and how fast' (timing: scripts/replay_edits.py)."""
    assert len(EDITS) == 100
    assert {e['change_type'] for e in EDITS} == {'cosmetic', 'content', 'structural'}
    assert {e['lang'] for e in EDITS} == {'ar', 'en', 'mixed'}
    for e in COSMETIC:
        assert {op['path'].split('/')[2] for op in e['patch']} <= COSMETIC_PROPS, e['id']


@pytest.mark.parametrize('edit', EDITS, ids=[e['id'] for e in EDITS])
def test_scripted_edit_label_matches_the_change(edit):
    after = apply_edit(FIXTURE, edit['patch'], edit['selected_component_id'])
    assert change_type(FIXTURE, after, edit['selected_component_id']) == edit['change_type']


@pytest.mark.parametrize('edit', EDITS, ids=[e['id'] for e in EDITS])
def test_scripted_edit_applies_correctly_and_fast(edit):
    sid = new_session()
    started = time.perf_counter()
    r = client.post(f'/sessions/{sid}/patch', json={'selected_component_id': edit['selected_component_id'],
                                                   'expected_version': 1, 'patch': edit['patch'],
                                                   'summary': edit['text']})
    elapsed = time.perf_counter() - started
    assert r.status_code == 200, r.text
    assert elapsed < 3.0
    history = client.get(f'/sessions/{sid}/versions').json()['versions']
    assert history[-1]['change_type'] == edit['change_type']  # recorded label, not a fixed 'cosmetic'
    after = r.json()['spec']
    props = component(after, edit['selected_component_id'])['props']
    for key, value in edit['expect'].items():
        assert props.get(key) == value
    # nothing else changed
    b, a = json.loads(json.dumps(FIXTURE)), json.loads(json.dumps(after))
    component(b, edit['selected_component_id'])['props'] = component(a, edit['selected_component_id'])['props'] = None
    b.pop('spec_version'), a.pop('spec_version')
    assert a == b
    # undo returns to the original component
    u = client.post(f'/sessions/{sid}/undo', json={'expected_version': 2}).json()
    assert component(u['spec'], edit['selected_component_id']) == component(FIXTURE, edit['selected_component_id'])


# ---- message path with an injected LLM ------------------------------------
class ScriptedLLM(LLMService):
    """Test double returning pre-written patches; stands in for a provider, never shipped."""
    name = 'scripted-test'

    def __init__(self, patches):
        self.patches, self.calls = list(patches), []

    def extract(self, messages, schema):
        raise NotImplementedError

    def patch(self, component, instruction, allowed_props):
        self.calls.append((component['id'], instruction, allowed_props))
        result = self.patches.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def send(sid, text, cid, monkeypatch, llm):
    monkeypatch.setattr(main, 'llm_factory', lambda: llm)
    return client.post(f'/sessions/{sid}/messages', json={'text': text, 'selected_component_id': cid}).json()


def test_message_edit_applies_llm_patch(monkeypatch):
    sid = new_session()
    llm = ScriptedLLM([[{'op': 'replace', 'path': '/props/size', 'value': 'sm'}]])
    body = send(sid, 'خل الزر أصغر', 'c_prod_add', monkeypatch, llm)
    assert body['route'] == 'patch' and body['version'] == 2
    assert llm.calls[0][2] == ['label', 'size', 'color', 'radius']


def test_message_edit_repairs_once_then_gives_up(monkeypatch):
    sid = new_session()
    bad = [{'op': 'replace', 'path': '/props/size', 'value': 'tiny'}]
    good = [{'op': 'replace', 'path': '/props/size', 'value': 'sm'}]
    assert send(sid, 'smaller', 'c_prod_add', monkeypatch, ScriptedLLM([bad, good]))['version'] == 2
    sid = new_session()
    llm = ScriptedLLM([bad, bad])
    body = send(sid, 'smaller', 'c_prod_add', monkeypatch, llm)
    assert body['route'] == 'rejected' and body['version'] == 1 and len(llm.calls) == 2
    assert 'rejected' in llm.calls[1][1]


def test_message_edit_without_provider_is_explicit(monkeypatch):
    sid = new_session()
    def not_configured():
        raise LLMNotConfigured('No LLM provider configured')
    monkeypatch.setattr(main, 'llm_factory', not_configured)
    body = client.post(f'/sessions/{sid}/messages', json={'text': 'smaller', 'selected_component_id': 'c_prod_add'}).json()
    assert body['route'] == 'not_configured' and body['version'] == 1


def test_default_build_has_no_provider(monkeypatch):
    monkeypatch.delenv('MUDRIK_LLM_PROVIDER', raising=False)
    sid = new_session()
    body = client.post(f'/sessions/{sid}/messages', json={'text': 'smaller', 'selected_component_id': 'c_prod_add'}).json()
    assert body['route'] == 'not_configured'


def test_llm_error_and_unknown_component(monkeypatch):
    sid = new_session()
    assert send(sid, 'x', 'c_prod_add', monkeypatch, ScriptedLLM([LLMError('timeout')]))['route'] == 'rejected'
    assert send(sid, 'x', 'c_nope', monkeypatch, ScriptedLLM([]))['route'] == 'rejected'


def test_change_type_mixed_edit_takes_the_most_expensive_label():
    cid = 'c_home_grid'
    look = apply_edit(FIXTURE, [{'op': 'add', 'path': '/props/radius', 'value': 8}], cid)
    both = apply_edit(FIXTURE, [{'op': 'add', 'path': '/props/radius', 'value': 8},
                                {'op': 'replace', 'path': '/props/columns', 'value': 1}], cid)
    assert change_type(FIXTURE, look, cid) == 'cosmetic' and change_type(FIXTURE, both, cid) == 'structural'


@pytest.mark.parametrize('key, value', [('color', 'red'), ('color', '#12345'), ('radius', 40), ('radius', -1),
                                        ('spacing', 'xl'), ('size', 'huge')])
def test_cosmetic_values_outside_the_renderer_domain_are_rejected(key, value):
    with pytest.raises(PatchRejected):
        apply_edit(FIXTURE, [{'op': 'add', 'path': f'/props/{key}', 'value': value}],
                   'c_home_banner' if key != 'spacing' else 'c_home_grid')
