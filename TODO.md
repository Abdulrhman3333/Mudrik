# Mudrik TODO

Live list of open work, blockers and decisions. **Deadline: Wednesday 9 Dec 2026.**

**Rule:** every PR updates this file in the same PR. Move what you finished to "Recently done", add anything you started, found broken, or left open. Tick tasks on the plan page (`docs/source_plan.html`) as usual; this file does not replace it. Owners per the plan page: phases 0, 1, 4, 6 Omar; phase 2 Reham; phase 3 Rawan; phase 5 Abdulrhman; phase 7 everyone.

_Last updated: 7 Dec 2026 (6.1 and 6.2 built; 6.3 sign-in, export and deploy configs)_

## Decisions needed
- [ ] **LLM provider for 3.3.** Run `scripts/chat_to_spec_gold.py --n 10` once with `qwen` and once with `anthropic`, pick by valid-spec rate, feature F1 and latency (kickoff: "pick by Arabic quality and valid-JSON rate"). Owner: Omar + Rawan.
- [ ] **Approve the 3.3 design:** LLM writes a small extraction draft, backend builds the full App Spec deterministically (Rawan asked in #27). Owner: Omar.
- [ ] **Teacher OK on using an LLM for intake and edits**, with trained models making the decisions (open question in the build spec). Owner: Omar.
- [ ] **Dark mode text color** `#F2F2F2` is a default, not from the spec (#26). Owner: Rawan.
- [ ] **"Open modal" action** needs a schema change (actions are only navigate, back, mock) (#29). Needs M1 approval.
- [ ] **UI detector weights in Git:** `mudrik_data/models/ui_detector/weights.pt` is tracked although `AGENTS.md` says weights stay out of Git (raised in #32). Decide: keep it as an approved exception (write it in `AGENTS.md`) or move it to Drive. Owner: Omar.

## Blockers
- [ ] **3.3 live acceptance** needs a running model: either `ollama pull qwen3:8b` locally (free) or an Anthropic key with a spending limit. Then the 10 gold scenarios must produce valid specs. 5.1 and 7.1 wait on the same run.
- [ ] **Change classifier not loadable in the backend:** `models/change_clf/model.joblib` is on Drive, not in Git (`joblib` is now in `backend/requirements.txt`). Until the model is available, unselected edit messages answer "classifier not available" (4.4 to 3.4 routing). Owner: Omar.
- [ ] **5.3 acceptance needs the 300-message routing set.** Only 240 held-out rows exist; #32 routed 211 of 240 (87.9%) with a reproduced classifier, and no feature message reached the direct patch path. Owner: Reham (data) + Abdulrhman.

## Follow-ups from merged PRs
- [ ] Qwen adapter is only tested against a fake endpoint. Check on a real Ollama that strict `json_schema` output works with our draft schema and that Saudi-dialect extraction is usable. Owner: whoever runs the provider comparison.
- [ ] Default Anthropic model is `claude-opus-5-5`, the most expensive. Try a cheaper model via `MUDRIK_ANTHROPIC_MODEL` if Anthropic is chosen.
- [ ] Persistence is in memory; the Postgres repository for `backend/db/001_initial.sql` and `002_company.sql` is not wired (6.3). A free Render instance sleeps and loses all projects and submissions: warm it up before the demo.
- [ ] 6.1: "email the company on send" is not built (no mail provider); the studio sees new proposals in its inbox. 6.3: no rate limits on the LLM routes yet.
- [ ] 6.3 deploy: nothing is deployed. Steps in `docs/deployment.md` (Render blueprint `render.yaml` + Vercel root `frontend`). Needs Omar's Render and Vercel accounts. Then record the backup video (7.4).
- [ ] Check that catalog feature mapping in `spec_builder.py` can use the trained feature matcher instead of LLM output alone.
- [ ] #32: demo company rates are invented examples, and the backend Docker image with the detector runtime was never built. Build it once before demo day. Owner: Abdulrhman + Omar.
- [ ] #32 wired requirement tagging and style directions to the phase 4 adapters before phase4-models was merged. Now that 4.2 and 4.3 are in main, run the app once and check that the real adapters load (req_clf `model.joblib` and style `clusters.npz` live on Drive). Owner: Abdulrhman + Omar.
- [ ] 4.2: `models/style/manifest.json` is not in Git yet (only the results.csv rows from the Colab run). Commit the manifest. Clusters mostly follow screen type, not visual style (Enrico purity 0.283); say so on the slide. Owner: Omar.
- [ ] 4.6: 42 of 54 reference apps are unverified AI drafts, and test P@5 on non-obvious features (0.167) shows they do not transfer. Verify more train rows if time allows. Owner: Omar.
- [ ] R2.12 (was R5.3): 12 real estate gold scenarios need review by Abdulrhman (rules owner), including the 30 m street setback question in RE009.
- [ ] `next build` downloads Noto Sans Arabic from Google Fonts (#34). A build without internet (offline demo machine, locked-down Docker build) fails. Build once with internet before demo day. Owner: Rawan.
- [ ] `zoning_rules.json` (R2.16): checklist ready (`data/real_estate/reports/zoning_checklist.csv`, 36 values with pages). Needs a 20-minute screen share where Abdulrhman or Rawan checks each value, then `09_zoning_checklist.py apply`. Until the Amanah answers the MOMAH vs Amanah conflict (question in `zoning_rules.json` → `_meta.stricter_until_answered`), the engine should use the stricter value. Owner: Reham + Abdulrhman or Rawan.
- [ ] Riyadh almost disappears from MOJ after 2025-Q1 (24% of KSA deals in 2025-Q1, 9% in 2026-Q1, 1 deal in 2026-Q3); cause unknown. REGA district prices stop at 2025-Q3. A source for Riyadh deals after 2025-Q3 is the main real estate data gap. Owner: Reham + Omar.

- [ ] R1.2 interviews: add the 5 questions in `data/real_estate/clean/dev_assumptions.json` → `interview_questions` (design fees, marketing %, build time, off-plan payment stages, bank margin). Their answers fill the `null` items. Owner: Omar + Reham.

## Tasks not ticked yet
- **Merged, acceptance pending:** 3.3 (live LLM run), 5.1 (40 scripted scenarios pass; live provider run missing), 5.3 (300-message set), 7.1 (LLM runs and user study)
- **Built, acceptance pending:** 6.3 (needs the public URL and a teammate running `start.bat` from a fresh clone)
- **Open:** 7.2, 7.3, 7.4

## In progress
- R2.15 (was R5.6) real estate edit messages: label addendum `docs/change_label_guide_real_estate.md` and build script are ready; **the ~300 messages must be written by people** (team and classmates) into `data/real_estate/change_requests_re/raw/<name>.csv`, then `08_change_requests_re.py build`, a second person fills `label_b`, then `kappa`. Open question in the guide: is "parking to the basement" `structural` or `feature` when the basement is new? Owner: Reham + Omar.
- Real estate module plan: `docs/real_estate_plan.html` (switch to it from the App Maker plan header). Tasks renumbered into the same 8 phases (old R1 to R5 numbers map is on the page). Phase 2 is mostly done; phases 0, 1 and 3 to 7 are open. Decision taken: real estate lives in the same app, the same company dashboard and the same deployment as App Maker, with an App Maker | Real estate switch (R3.1, R6.1, R6.3). Build App Maker 6.2 and 6.3 with a `sector` field so this needs no rework.
- For 9 Dec only the tasks tagged "9 Dec" on that page: R1.3, R2.12 review, R4.1 baseline valuation, R7.3 (done), R7.4 demo close.
- **Platform design (Rawan, #48, merged 7 Dec):** shared identity, collapsible sidebar, landing, inner pages (projects, preview, editor, versions, settings), and UI-only pages for proposal (6.1), company dashboard (6.2) and login (visual only, no accounts). Editor and AI chat are in Arabic and English. Open items below.
  - `ImpactCard` and `ReferenceUpload` (teammates' components) are still English; translating them needs their owners.

## Recently done
- 7 Dec: 6.1 and 6.2 (Omar), on the proposal and company pages from #48. 6.1: review checkbox, lock warning dialog, `POST /submit` freezes the version as an immutable submission; the API refuses messages, patches, undo and restore on a sent version (409); withdraw only before the studio opens it; reopen after changes requested or decline. 6.2: studio sign-in (`POST /auth/login`, accounts from `MUDRIK_COMPANY_USERS`, local demo `studio@demo.sa` / `mudrik-demo`, none in production), inbox with budget fit, risk flags and days waiting, App Maker | Real estate sector switch, review page (locked prototype, feasibility, estimate, similar past projects by feature overlap, history), decisions with comments pinned to features or screens and optional estimate override kept with the original; onboarding with all-or-nothing catalog CSV import and editable rates. Each company only sees its own data (404 for others, tested). 6.3 parts: JSON export (client and studio), print-to-PDF stylesheet, production Dockerfiles, `render.yaml`, `docs/deployment.md`. Evidence: `backend/tests/test_company_side.py` 15 tests; backend + ml 520 passed, 4 skipped; frontend typecheck, 13 unit tests, all 8 browser test files pass, including the new `proposal.e2e.mjs`.
- 7 Dec: 6.3 part 1 (Omar): `start.bat` (Windows) and `scripts/run_local.sh` take a fresh clone to a running app in one command (venv, requirements, `npm ci`, `next build`, both servers, browser). `backend/requirements.txt` now pins `numpy`, `scikit-learn` and `joblib` (same pins as `ml/requirements.txt`); a clean venv imports `backend.main` again.
- 7 Dec: R2.13 (was R5.4): `data/real_estate/clean/unit_sizes.csv`, typical rented unit area for all 189 Riyadh districts × 5 types from REGA rents (rent ÷ rent per m²). City medians: apartment 112 m², studio 40, floor 203, duplex 212, villa 300. 667 of 945 rows have a district value, the rest fall back to the city median (`source = city`). MOJ 2023 labelled apartments are about 1.2× larger and do not rank districts the same way; noted in the data card. #43.
- 7 Dec: R2.14 (was R5.5): `data/real_estate/clean/dev_assumptions.json`, 15 development cost and timing items with source, date and confidence. Official: RETT 5% (ZATCA, law in force 10 Apr 2025), building permit 3 SAR/m² in Riyadh (MOMAH fee regulation), brokerage 2.5% (REGA), white land fee up to 10% on plots or owners with 5,000 m² or more (MOMAH), off-plan escrow rules and 5% reservation cap (REGA). 5 items left `null` for the interviews. #44.
- 7 Dec: merged #38 (R5.1, now R2.11: real estate review fixes), #39 (R5.2, now R7.3: slide charts), #40 (R5.3, now R2.12: real estate gold scenarios), #32 (phase 5 wiring: slots, dependencies, feasibility, change router, impact card, screenshot themes) and the `phase4-models` branch (4.2 palette and style clusters, 4.3 requirement classifier with XLM-R comparison, 4.5 effort estimator with the catalog fallback decision, 4.6 recommender). After merging all five: backend + ml tests 505 passed, 4 skipped. Ticked on the plan page: 3.1, 3.2, 3.4, 3.5, 4.2, 4.3, 4.5, 4.6, 5.2, 5.5.
- 6 Dec: R5.1 (#37 review follow-ups): real estate CSVs now written with Unix line endings and checksums regenerated (`sha256sum -c` passes); the mirror's duplicate MOJ 2025-Q2 replaced by the official file, and 2026-Q2 and Q3 added from open.data.gov.sa; two MOJ quarters verified byte-identical against the portal; README notes the Riyadh drop in MOJ; Bayut marked paused (HTTP 401, no workaround).
- 6 Dec: merged #33 (3.5 follow-up), #34 (3.2 follow-up: Arabic font, Next 15.5.29, `npm audit` now 0 for production deps), #35 (3.4 follow-up, 100 scripted edits), #36 (7.1 replay tools, 100/100 edits reproduced), #37 (real estate data R1 to R2: raw and clean data, EDA, data cards; raw real estate data now allowed in Git). Before merging: backend 366 passed, frontend typecheck, 13 unit tests and 5 browser test files passed.
- 6 Dec: merged #24 (lockfile), #25 (3.1 backend), #26 (3.2 renderer), #29 (3.5 mock runtime), #28 (3.4 edits), #27 (3.3 chat to spec). Backend 171 passed after the merge.
- Ticked on the plan page before 7 Dec: 0.1 to 0.4, 1.1 to 1.3, 2.1 to 2.5, 4.1, 4.4, 5.4.
