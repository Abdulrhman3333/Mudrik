# Mudrik TODO

Live list of open work, blockers and decisions. **Deadline: Wednesday 9 Dec 2026.**

**Rule:** every PR updates this file in the same PR. Move what you finished to "Recently done", add anything you started, found broken, or left open. Tick tasks on the plan page (`docs/source_plan.html`) as usual; this file does not replace it. Owners per the plan page: phases 0, 1, 4, 6 Omar; phase 2 Reham; phase 3 Rawan; phase 5 Abdulrhman; phase 7 everyone.

_Last updated: 6 Dec 2026 (Qwen adapter PR, after merging #33 to #37)_

## Decisions needed
- [ ] **LLM provider for 3.3.** Run `scripts/chat_to_spec_gold.py --n 10` once with `qwen` and once with `anthropic`, pick by valid-spec rate, feature F1 and latency (kickoff: "pick by Arabic quality and valid-JSON rate"). Owner: Omar + Rawan.
- [ ] **Approve the 3.3 design:** LLM writes a small extraction draft, backend builds the full App Spec deterministically (Rawan asked in #27). Owner: Omar.
- [ ] **Teacher OK on using an LLM for intake and edits**, with trained models making the decisions (open question in the build spec). Owner: Omar.
- [ ] **Dark mode text color** `#F2F2F2` is a default, not from the spec (#26). Owner: Rawan.
- [ ] **"Open modal" action** needs a schema change (actions are only navigate, back, mock) (#29). Needs M1 approval.

## Blockers
- [ ] The UI detector weight file is tracked in `mudrik_data/models/ui_detector/weights.pt` even though `AGENTS.md` says weights stay out of Git. Agree on the artifact storage policy with the lead before changing history or deployment packaging.
- [ ] **3.3 live acceptance** needs a running model: either `ollama pull qwen3:8b` locally (free) or an Anthropic key with a spending limit. Then the 10 gold scenarios must produce valid specs.
- [ ] **Change classifier not loadable in the backend:** `models/change_clf/model.joblib` is on Drive, not in Git, and `joblib` is missing from `backend/requirements.txt`. Until both are fixed, unselected edit messages answer "classifier not available" (4.4 to 3.4 routing). Owner: Omar.

## Follow-ups from merged PRs
- [ ] Qwen adapter is only tested against a fake endpoint. Check on a real Ollama that strict `json_schema` output works with our draft schema and that Saudi-dialect extraction is usable. Owner: whoever runs the provider comparison.
- [ ] Default Anthropic model is `claude-opus-5-5`, the most expensive. Try a cheaper model via `MUDRIK_ANTHROPIC_MODEL` if Anthropic is chosen.
- [ ] Persistence is in memory; the Postgres repository for `backend/db/001_initial.sql` is not wired (6.3).
- [ ] Phase 5 acceptance: 5.1 needs live provider evidence, 5.3 needs the agreed 300-message set and clustered style directions, and 5.5 uses measured pixel colors while the palette adapter remains a stub. Owner: Abdulrhman with dependent model owners.
- [ ] Check that catalog feature mapping in `spec_builder.py` can use the trained feature matcher instead of LLM output alone.
- [ ] **#32 (phase 5) is under review.** The branch has been merged with current main and the orchestrator conflict resolved. Verify the full suite after that merge, then confirm the Phase 5 acceptance evidence. Owner: Abdulrhman + Rawan.
- [ ] `next build` downloads Noto Sans Arabic from Google Fonts (#34). A build without internet (offline demo machine, locked-down Docker build) fails. Build once with internet before demo day. Owner: Rawan.
- [ ] Real estate clean CSVs are written with Windows line endings, so `clean_checksums.txt` fails when rebuilt on Mac or Linux (the data itself is identical). Pass `lineterminator="\n"` to `to_csv` in `data/real_estate/scripts/`. Owner: Reham.
- [ ] Riyadh's share of MOJ sales in the raw files drops from 24% (2025 Q1) to 9% (2026 Q1); the cause is unknown. Note it in `data/real_estate/README.md` and keep it in mind for MOJ trend findings. Owner: Reham.
- [ ] Bayut scraper stopped on HTTP 401, so `listings_riyadh.csv` does not exist yet (R1.7). Owner: Reham.
- [ ] `zoning_rules.json`: every rule is `verified: false` until a second person checks it against the PDF; MOMAH 2024 and the Amanah form disagree on villa coverage and height. Owner: Reham + one reviewer.

## Tasks not ticked yet
- **Merged, owner to verify and tick:** 3.1, 3.2, 3.4, 3.5
- **Merged, acceptance pending:** 3.3 (see Blockers)
- **Merged, acceptance pending:** 7.1 (replay tools and report merged in #36; LLM runs deferred until a provider is chosen)
- **Open:** 4.2, 4.3, 4.5, 4.6, 5.1, 5.2, 5.3, 5.5, 6.1, 6.2, 6.3, 7.2, 7.3, 7.4

## In progress
- Phase 5 wiring and current ownership audit in draft PR #32.

## Recently done
- 6 Dec: merged #33 (3.5 follow-up), #34 (3.2 follow-up: Arabic font, Next 15.5.29, `npm audit` now 0 for production deps), #35 (3.4 follow-up, 100 scripted edits), #36 (7.1 replay tools, 100/100 edits reproduced), #37 (real estate data R1 to R2: raw and clean data, EDA, data cards; raw real estate data now allowed in Git). Before merging: backend 366 passed, frontend typecheck, 13 unit tests and 5 browser test files passed.
- 6 Dec: merged #24 (lockfile), #25 (3.1 backend), #26 (3.2 renderer), #29 (3.5 mock runtime), #28 (3.4 edits), #27 (3.3 chat to spec). Backend 171 passed after the merge.
- Ticked on the plan page before 6 Dec: 0.1 to 0.4, 1.1 to 1.3, 2.1 to 2.5, 4.1, 4.4, 5.4.
