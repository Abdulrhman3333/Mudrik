"""2.4: gold scenarios stay consistent with the demo catalog."""
import json

from scripts.check_gold import ROOT, check, load_catalog, mean_rate


def test_gold_scenarios_are_consistent():
    scenarios = json.loads((ROOT / 'data' / 'gold_scenarios.json').read_text(encoding='utf-8'))
    problems, summary = check(scenarios, load_catalog(), mean_rate())
    assert problems == [], problems
    assert summary['scenarios'] == 40


def test_checker_catches_a_broken_scenario():
    scenarios = json.loads((ROOT / 'data' / 'gold_scenarios.json').read_text(encoding='utf-8'))
    scenarios[0]['expected_feature_ids'].remove('push_notifications')  # order tracking needs it
    problems, _ = check(scenarios, load_catalog(), mean_rate())
    assert any('G001' in p and 'requires' in p for p in problems)
