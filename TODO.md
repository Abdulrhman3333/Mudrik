# Mudrik TODO

Live list of open work, blockers and decisions. **Deadline: Wednesday 9 Dec 2026.**

**Rule:** every PR updates this file in the same PR. Move what you finished to "Recently done", add anything you started, found broken, or left open. Tick tasks on the plan page (`docs/source_plan.html`) as usual; this file does not replace it. Owners per the plan page: phases 0, 1, 4, 6 Omar; phase 2 Reham; phase 3 Rawan; phase 5 Abdulrhman; phase 7 everyone.

_Last updated: 6 Dec 2026 (Qwen adapter PR)_

## Decisions needed
- [ ] **LLM provider for 3.3.** Run `scripts/chat_to_spec_gold.py --n 10` once with `qwen` and once with `anthropic`, pick by valid-spec rate, feature F1 and latency (kickoff: "pick by Arabic quality and valid-JSON rate"). Owner: Omar + Rawan.
- [ ] **Approve the 3.3 design:** LLM writes a small extraction draft, backend builds the full App Spec deterministically (Rawan asked in #27). Owner: Omar.
- [ ] **Teacher OK on using an LLM for intake and edits**, with trained models making the decisions (open question in the build spec). Owner: Omar.
- [ ] **Arabic font** for the prototype; currently the system font stack (#26). Owner: Rawan.
- [ ] **Dark mode text color** `#F2F2F2` is a default, not from the spec (#26). Owner: Rawan.
- [ ] **"Open modal" action** needs a schema change (actions are only navigate, back, mock) (#29). Needs M1 approval.

## Blockers
- [ ] **3.3 live acceptance** needs a running model: either `ollama pull qwen3:8b` locally (free) or an Anthropic key with a spending limit. Then the 10 gold scenarios must produce valid specs.
- [ ] **Change classifier not loadable in the backend:** `models/change_clf/model.joblib` is on Drive, not in Git, and `joblib` is missing from `backend/requirements.txt`. Until both are fixed, unselected edit messages answer "classifier not available" (4.4 to 3.4 routing). Owner: Omar.

## Follow-ups from merged PRs
- [ ] `npm run test:unit` fails on Node 22: `node --test tests/` does not find the file. Use `node --test "tests/**/*.test.ts"` (#29). Owner: Rawan.
- [ ] Qwen adapter is only tested against a fake endpoint. Check on a real Ollama that strict `json_schema` output works with our draft schema and that Saudi-dialect extraction is usable. Owner: whoever runs the provider comparison.
- [ ] Default Anthropic model is `claude-opus-5-5`, the most expensive. Try a cheaper model via `MUDRIK_ANTHROPIC_MODEL` if Anthropic is chosen.
- [ ] `npm audit` reports 3 vulnerabilities (2 high, 1 critical) (#24). Owner: Rawan.
- [ ] Persistence is in memory; the Postgres repository for `backend/db/001_initial.sql` is not wired (6.3).
- [ ] `backend/tests/test_dependencies.py` is skipped until 5.2 has real assertions. Owner: Abdulrhman.
- [ ] Check that catalog feature mapping in `spec_builder.py` can use the trained feature matcher instead of LLM output alone.

## Tasks not ticked yet
- **Merged, owner to verify and tick:** 3.1, 3.2, 3.4, 3.5
- **Merged, acceptance pending:** 3.3 (see Blockers)
- **Open:** 4.2, 4.3, 4.5, 4.6, 5.1, 5.2, 5.3, 5.5, 6.1, 6.2, 6.3, 7.1, 7.2, 7.3, 7.4

## In progress
- Qwen adapter (`backend/services/llm_qwen.py`), `MUDRIK_LLM_PROVIDER=qwen`. This PR.

## Recently done
- 6 Dec: merged #24 (lockfile), #25 (3.1 backend), #26 (3.2 renderer), #29 (3.5 mock runtime), #28 (3.4 edits), #27 (3.3 chat to spec). Backend 171 passed after the merge.
- Ticked on the plan page before 6 Dec: 0.1 to 0.4, 1.1 to 1.3, 2.1 to 2.5, 4.1, 4.4, 5.4.
