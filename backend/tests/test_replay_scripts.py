"""7.1 tools: scripts/replay_edits.py and scripts/replay_gold.py.

The gold replay is only checked as a pipeline here (oracle drafts stand in for the LLM, as in
test_spec_builder.py); its real numbers come from a run with a configured provider.
"""
import json

import pytest

import backend.main as main
from backend.services.llm import LLMService
from backend.tests.test_spec_builder import GOLD, oracle_draft
from scripts import replay_edits, replay_gold


def test_replay_edits_all_100_correct_and_fast(tmp_path):
    out = tmp_path / 'edits.json'
    assert replay_edits.main(['--in-process', '--out', str(out)]) == 0
    summary = json.loads(out.read_text(encoding='utf-8'))['summary']
    assert summary['edits'] == 100 and summary['correct'] == 100 and summary['under_3s'] == 100


def test_replay_gold_without_provider_is_not_run(monkeypatch, capsys, tmp_path):
    monkeypatch.delenv('MUDRIK_LLM_PROVIDER', raising=False)
    out = tmp_path / 'gold.json'
    assert replay_gold.main(['--in-process', '--n', '2', '--out', str(out)]) == 2
    assert 'Not run' in capsys.readouterr().out
    assert not out.exists()  # nothing is written when nothing was measured


class OracleLLM(LLMService):
    """Returns the expected draft for whichever scenario is in the conversation (test double)."""
    name = 'oracle-test'

    def extract(self, messages, schema):
        text = messages[-1]['text']
        return oracle_draft(next(s for s in GOLD if s['messages'][0] in text))

    def patch(self, component, instruction, allowed_props):
        raise NotImplementedError


@pytest.mark.parametrize('mode, rounds', [('joined', 1.0), ('sequential', 1.0)])
def test_replay_gold_pipeline_with_oracle_drafts(monkeypatch, tmp_path, mode, rounds):
    monkeypatch.setattr(main, 'llm_factory', lambda: OracleLLM())
    out = tmp_path / 'gold.json'
    assert replay_gold.main(['--in-process', '--mode', mode, '--out', str(out)]) == 0
    summary = json.loads(out.read_text(encoding='utf-8'))['summary']
    assert summary['scenarios'] == 40 and summary['valid_specs'] == 40
    assert summary['recall'] == 1.0 and summary['must_haves_captured'] == '40/40'
    assert summary['unsupported_flagged'] == '4/4'  # G037 (AR preview) is off-catalog: no catalog id to check
    assert summary['rounds_to_prototype_mean'] == rounds


def test_score_counts_dependencies_as_expected_features():
    s = next(g for g in GOLD if g['id'] == 'G001')
    spec = {'features': [{'catalog_id': c, 'status': 'included', 'source': 'dependency'} for c in s['expected_feature_ids']],
            'screens': []}
    assert replay_gold.score(s, spec)['recall'] == 1.0
