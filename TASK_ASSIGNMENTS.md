# Mudrik — master task assignments (AI-agent handoff)

> **Owners changed on 5 Dec 2026.** `docs/source_plan.html` is the source of truth for who owns what: phases 0, 1, 4, 6 Omar; phase 2 Reham; phase 3 Rawan; phase 5 Abdulrhman; phase 7 everyone. The M1 to M4 codes below and in `docs/members/` are the original split.


You are implementing one member's assigned tasks in the shared Mudrik repository. Mudrik is a B2B pre-development agreement tool: intake → clickable simulated prototype → edit → locked submission → company decision. The LLM edits a validated JSON App Spec only; deterministic rules/trained models decide, fixed Next.js components render. Never generate app code, real customer-app backend, real payments or login. Work from the repository root. Before changing files, read README.md, AGENTS.md, docs/INTEGRATION.md and the canonical backend/schemas.py + contracts/example_spec.json. All task paths below already exist in the ZIP. Follow dependencies and coordinate support tasks with their owner. No fabricated scores, fake live predictions, raw data, model weights, secrets or personal data in Git. Use one task branch, small commits, tests, and a teammate-reviewed PR; schema changes require lead approval. For unimplemented pieces use explicit TODO/stub, not silent success. Do not mark tasks complete without actual acceptance evidence.

## Members
| Member | Role | Owned tasks | Individual agent brief |
|---|---|---:|---|
| M1 | Team lead / product, backend and orchestrator | 10 | `docs/members/M1.md` |
| M2 | Frontend / prototype renderer and dashboards | 8 | `docs/members/M2.md` |
| M3 | Computer vision and optimization | 8 | `docs/members/M3.md` |
| M4 | NLP and ML / classifiers and estimation | 9 | `docs/members/M4.md` |

## All 35 tasks and exact paths
| ID | Task | Owner | Support | Depends on | Implementation paths |
|---|---|---|---|---|---|
| 0.1 | Create the repo and folder structure | M2 | — | — | `README.md`, `.gitignore`, `frontend/package.json`, `backend/requirements.txt`, `.github/pull_request_template.md` |
| 0.2 | Kickoff: deadline, roles, read the build spec | M1 | M2, M3, M4 | — | `docs/kickoff.md`, `README.md` |
| 0.3 | Freeze the App Spec schema and the catalog schema | M1 | M2, M4 | 0.2 | `backend/schemas.py`, `contracts/app_spec.schema.json`, `contracts/catalog.schema.json`, `contracts/example_spec.json`, `frontend/src/lib/contracts.ts` |
| 0.4 | Build the demo company | M4 | M1 | 0.3 | `data/demo_company/catalog.csv`, `data/demo_company/rates.csv`, `data/demo_company/past_projects.json` |
| 1.1 | Problem statement, target customer and one-sentence pitch | M1 | — | 0.2 | `docs/problem.md`, `README.md` |
| 1.2 | Interview 5 to 8 small app companies | M1 | M2, M3, M4 | 1.1 | `docs/interviews.md`, `data/interviews.template.csv` |
| 1.3 | Define the metrics and write metrics.py | M4 | M1 | 1.1 | `ml/metrics.py`, `ml/results/metrics_plan.md` |
| 2.1 | Download and explore the UI datasets (CLAY, RICO, VINS) | M3 | — | 0.1 | `ml/notebooks/ui_eda.ipynb`, `ml/training/prepare_ui.py`, `data/ui/README.md` |
| 2.2 | Explore the text datasets (PROMISE_exp, Deep-SE, TAWOS) | M4 | — | 0.1 | `ml/notebooks/text_eda.ipynb`, `data/text/README.md` |
| 2.3 | Build the change-request dataset | M4 | M1, M2, M3 | 0.3 | `data/change_requests.csv`, `data/agreement_200.csv`, `docs/change_label_guide.md`, `ml/notebooks/change_data.ipynb` |
| 2.4 | Write the gold scenarios | M2 | M1 | 0.3 | `data/gold_scenarios.json`, `docs/gold_scenarios.md` |
| 2.5 | Label about 150 modern app screenshots | M3 | M2 | 2.1 | `data/ui/modern/README.md`, `ml/notebooks/modern_ui.ipynb` |
| 3.1 | FastAPI backend and the session state machine | M1 | — | 0.3 | `backend/main.py`, `backend/state_machine.py`, `backend/repository.py`, `backend/orchestrator.py`, `backend/tests/test_skeleton.py`, `backend/db/001_initial.sql` |
| 3.2 | Component library and spec renderer | M2 | — | 0.3 | `frontend/src/components/Prototype.tsx`, `frontend/src/components/ComponentLibrary.tsx`, `frontend/src/app/preview/page.tsx`, `frontend/src/app/page.tsx`, `frontend/src/app/globals.css` |
| 3.3 | Chat to spec: LLM extraction with validation | M1 | M4 | 3.1 | `backend/services/llm.py`, `backend/services/spec_builder.py`, `backend/prompts/spec.md` |
| 3.4 | Small edits: JSON Patch, select-to-edit, versions, undo | M2 | M1 | 3.2 | `frontend/src/components/EditPanel.tsx`, `backend/services/patch.py`, `frontend/src/lib/api.ts` |
| 3.5 | Mock runtime: login, cart, navigation | M2 | — | 3.2 | `frontend/src/lib/mockRuntime.ts`, `frontend/src/components/ComponentLibrary.tsx`, `frontend/src/lib/mockData.ts` |
| 4.1 | Train the UI component detector (YOLO) | M3 | — | 2.1, 2.5 | `ml/notebooks/ui_detector.ipynb`, `ml/training/train_ui.py`, `ml/inference/ui_detector.py`, `models/README.md` |
| 4.2 | Palette extraction and style clustering | M3 | — | 2.1 | `ml/notebooks/style_clusters.ipynb`, `ml/inference/palette.py`, `ml/inference/style.py` |
| 4.3 | Requirement classifier | M4 | — | 2.2, 1.3 | `ml/notebooks/requirement_classifier.ipynb`, `ml/training/train_requirements.py`, `ml/inference/requirements.py` |
| 4.4 | Change-request classifier | M4 | — | 2.3 | `ml/notebooks/change_classifier.ipynb`, `ml/training/train_change.py`, `ml/inference/change.py` |
| 4.5 | Effort estimator: regression vs ensembles | M4 | M1 | 2.2, 1.3 | `ml/notebooks/effort_estimator.ipynb`, `ml/training/train_effort.py`, `ml/inference/effort.py` |
| 4.6 | Starter feature recommender | M3 | M4 | 0.4 | `ml/notebooks/recommender.ipynb`, `ml/inference/recommender.py`, `data/reference_apps.csv` |
| 5.1 | Slot checker, clarifying questions and discovery mode | M1 | M4 | 3.3, 4.3 | `backend/services/slots.py`, `backend/orchestrator.py` |
| 5.2 | Dependency graph and feasibility checker | M4 | M1 | 0.4 | `backend/rules/dependencies.py`, `backend/rules/feasibility.py`, `backend/tests/test_dependencies.py` |
| 5.3 | Change router, diff guard and impact card | M4 | M2 | 4.4, 5.2, 3.4 | `backend/rules/change_router.py`, `backend/rules/diff_guard.py`, `backend/rules/impact.py`, `frontend/src/components/ImpactCard.tsx` |
| 5.4 | Scope optimizer (ILP) and 3 alternatives | M3 | M4 | 4.5, 5.2 | `ml/notebooks/scope_optimizer.ipynb`, `ml/inference/optimizer.py`, `ml/tests/test_optimizer.py` |
| 5.5 | Reference screenshots to theme | M3 | M2 | 4.1, 4.2, 3.2 | `ml/inference/reference_theme.py`, `backend/services/reference.py`, `frontend/src/components/ReferenceUpload.tsx` |
| 6.1 | Proposal page, lock warning, submit and withdraw | M2 | M1 | 3.4, 5.3 | `frontend/src/app/proposal/page.tsx`, `backend/services/proposals.py`, `backend/main.py` |
| 6.2 | Company onboarding and review dashboard | M2 | M1, M4 | 6.1, 5.2 | `frontend/src/app/company/page.tsx`, `backend/services/company.py`, `backend/db/002_company.sql` |
| 6.3 | Deploy, export and run instructions | M1 | M2, M3, M4 | 6.2 | `docs/deployment.md`, `backend/services/export.py`, `backend/services/auth.py`, `compose.yaml`, `backend/Dockerfile`, `frontend/Dockerfile` |
| 7.1 | End-to-end tests and the user study | M2 | M1 | 6.1, 5.3 | `frontend/tests/README.md`, `scripts/replay_gold.py`, `docs/eval_report.md`, `data/scripted_edits.json` |
| 7.2 | Model results table and error analysis | M3 | M4 | 4.1, 4.4, 4.5 | `ml/results/results.csv`, `ml/results/results.md` |
| 7.3 | Build the presentation and the demo script | M1 | M2, M3, M4 | 7.1, 7.2 | `docs/demo_script.md`, `docs/presentation.md` |
| 7.4 | Rehearse twice and prepare Q&A | M1 | M2, M3, M4 | 7.3, 6.3 | `docs/rehearsal.md` |

## Acceptance criteria (original plan)
- **0.1:** Everyone cloned the repo and merged one test PR.
- **0.2:** Roles, deadline and the chosen plan are written in the README.
- **0.3:** backend/schemas.py merged and example_spec.json passes validation.
- **0.4:** catalog.csv, rates.csv and past_projects.json in data/demo_company/.
- **1.1:** Half-page problem statement in the README and the first slide drafted.
- **1.2:** At least 5 interviews logged, plus one paragraph on what you learned.
- **1.3:** ml/metrics.py merged; the team agrees on one primary metric per model.
- **2.1:** notebooks/ui_eda.ipynb with class counts, and the dataset ready in YOLO format.
- **2.2:** notebooks/text_eda.ipynb with charts and 3 written findings.
- **2.3:** data/change_requests.csv with a split column, the label guide, and kappa of at least 0.7.
- **2.4:** data/gold_scenarios.json with 40 entries, reviewed by the lead.
- **2.5:** The modern test set is exported in YOLO format.
- **3.1:** uvicorn runs, and /docs creates a session and returns its spec.
- **3.2:** example_spec.json renders as a clickable 3-screen app.
- **3.3:** 10 gold scenarios produce valid specs.
- **3.4:** 20 scripted cosmetic edits apply correctly, each in under 3 seconds.
- **3.5:** A full order flow (login, add to cart, checkout, order status) works with no server data.
- **4.1:** models/ui_detector.pt and a results table (RICO test vs modern test).
- **4.2:** palette.py, style_clusters.pkl and a grid image per cluster.
- **4.3:** models/req_clf and its row in results.csv.
- **4.4:** models/change_clf, its results, and the chosen threshold documented.
- **4.5:** results.csv with every model, plus a written decision: use the model or the fallback.
- **4.6:** recommender.py and its Precision@5 result.
- **5.1:** Gold scenarios reach a first prototype in 2 rounds or fewer.
- **5.2:** rules/dependencies.py and rules/feasibility.py with unit tests.
- **5.3:** The 300 test messages route correctly at the agreed rate.
- **5.4:** 30 over-budget scenarios with zero constraint violations.
- **5.5:** Uploading 3 screenshots changes the prototype's theme correctly.
- **6.1:** Editing a submitted session returns an error from the API.
- **6.2:** A reviewer can request changes and the client sees the pinned comments.
- **6.3:** The public URL works and a teammate ran it locally from the README.
- **7.1:** eval_report.md with all end-to-end numbers and the study results.
- **7.2:** results.md merged with the table, the matrices and the failure cases.
- **7.3:** Slides are final and each section has a speaker.
- **7.4:** Two rehearsals within the time limit.

## Team rules
- 10-minute daily check-in: done, next, blocked.
- The App Spec schema is the contract. Any change goes through a pull request the lead approves.
- Every model gets a baseline and a written result, even when it loses.
- Test sets are human-written and untouched until final evaluation. Report the share of synthetic data in every training set.
- No app-specific logic in the core. It has to work for real estate next.
- Everyone can explain the whole system, not only their part.
- Blocked for a day? Raise it immediately and the lead reshuffles.

## Decisions
Deadline (9 Dec 2026), team names, full 35-task scope, data decisions, check-in and storage are decided in `docs/kickoff.md` (5 Dec 2026). Still open there: LLM provider, 2.3 double labellers.
