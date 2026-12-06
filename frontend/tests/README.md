# 7.1 Tests and replay tools

Scope from the plan: browser tests for the 3-screen fixture, cosmetic edits under 3 s, 100 scripted
edits, proposal lock, company review and RTL. Replay the 40 gold scenarios (spec F1, must-haves,
latency, correctness). User study with 6 to 8 consented participants. Do not claim results until they
are measured. Results go in `docs/eval_report.md`.

## What exists and how to run it
| Check | Where | Command | Needs |
|---|---|---|---|
| Runtime and theme unit tests | `frontend/tests/*.test.ts` | `npm run test:unit` (from `frontend/`) | Node 22+ (type stripping) |
| Browser tests 3.2–3.5 | `frontend/tests/e2e/` | `npm run test:e2e -- <names>` | built frontend on :3000; see `e2e/README.md` |
| 100 scripted edits | `scripts/replay_edits.py`, `data/scripted_edits.json` | `python -m scripts.replay_edits --in-process` or `--base-url http://127.0.0.1:8000` | backend only, no LLM |
| 40 gold scenarios | `scripts/replay_gold.py`, `data/gold_scenarios.json` | `python -m scripts.replay_gold --base-url http://127.0.0.1:8000 --out replay_gold.json` | backend **with an LLM provider** |
| Replay tools themselves | `backend/tests/test_replay_scripts.py` | `python -m pytest backend/tests -q` | nothing |

Run the Python commands from the repository root. Both replay scripts take `--out file.json` to save the rows and the summary.

### replay_edits
Each edit gets a fresh fixture session and is applied through `POST /sessions/{id}/patch`. An edit is
correct only if four checks hold: the expected props are set, nothing else changed, the version
records the edit's `change_type`, and Undo restores the component. The time measured is the patch
request. The script exits non-zero if any edit is wrong or takes 3 s or more. The patches are reference
answers, so this measures the pipeline, not an LLM.

### replay_gold
`--mode joined` (default) sends a scenario's client messages as one message. `--mode sequential`
sends them one per round; use it once the slot checker (5.1) decides when to generate. Without a
provider it prints "Not run" and exits 2, and it never writes numbers it did not measure. Rerun it after
every change to chat-to-spec, the prompt or the catalog.

### Adding scripted edits
Each entry needs `id`, `text`, `lang` (`ar`/`en`/`mixed`), `selected_component_id` (a component in
`contracts/example_spec.json`), `patch` (RFC 6902, props of that component only), `expect` (props
after the edit) and `change_type`. Use `add` when the prop is absent in the fixture and `replace`
when it is present. `backend/tests/test_patch.py` checks the set has 100 edits covering all three
change types and all three languages.

## Still open
- Deferred (needs an API key or a real LLM): gold replay, 3.3 live acceptance, NL edits through the LLM.
- Browser tests for proposal lock and company review (after 6.1 and 6.2).
- User study (needs participants, consent and the full loop).
