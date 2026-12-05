# Mudrik | مدرك — capstone starter
Mudrik lets small studios and their clients agree on an app through a simulated, clickable prototype before real development. The JSON App Spec is the single source of truth. This is a **starter scaffold**, not a completed MVP: the runnable API uses memory and a coffee fixture; frontend includes a basic three-screen fixture, and ML modules/notebooks are intentionally unfinished. No trained weights, datasets, real auth, persistence, live LLM or actual estimates are included. Local only until security and deployment tasks are finished.

## Team, deadline and plan
- **M1 Reham** (lead, backend), **M2 Rawan** (frontend), **M3 Omar** (computer vision), **M4 Abdulrhman** (NLP and ML).
- **Final deadline: 9 Dec 2026.** We follow a cut-down compressed plan: walking skeleton, change classifier, UI detector, one estimator experiment, submit and review. Full scope, cuts and the day-by-day plan: `docs/kickoff.md`.

## Start here
1. Read `TASK_ASSIGNMENTS.md` (all 35 original tasks, owners, dependencies and paths).
2. Read your brief: `docs/members/M1.md`, `M2.md`, `M3.md` or `M4.md`; upload that Markdown to your AI coding agent. Agents read `AGENTS.md` and `docs/INTEGRATION.md` before editing.
3. Read `docs/kickoff.md` for scope, the day plan and working rules. Datasets and weights live in the shared Drive folder `mudrik_data/`.

## Repository layout
- `backend/` FastAPI, Pydantic, state machine, services/rules, DB drafts and tests.
- `frontend/` Next.js TypeScript, fixed renderer, mock runtime placeholders, proposal/company screens.
- `ml/` notebooks, training scripts, inference adapters, metrics and results.
- `contracts/` exported JSON schemas and shared example spec.
- `data/` small starter templates and dataset guides; store real data outside Git.
- `models/` artifact instructions only; `docs/` member briefs and project deliverables.

## Local quick start (fixture mode)
Requires Python 3.11 and Node 22, or Docker Compose. From the repo root:
```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload
```
In a second terminal from the repo root:
```bash
cd frontend && npm install && npm run dev
```
Open http://localhost:3000 and http://localhost:8000/docs. Use Create fixture session, then send a message (explicit fixture response). Click through the sample phone screens. Alternatively `docker compose up --build` from root. Backend tests: `python -m pytest backend/tests -q`. Frontend validation: `cd frontend && npm run typecheck && npm run build`. Frontend dependencies are proposed pins; M2 must verify installation/security updates and commit the generated lockfile. Docker and frontend build require dependency installation and are not pre-verified here.

## ML workflow
Create a separate Python 3.11 environment if needed, install `ml/requirements.txt`, launch `jupyter notebook` from the repo root. Use `ml/requirements-gpu.txt` only for GPU notebooks; check Colab compatibility. Notebooks guide experimentation; extract reusable serving code into `ml/inference/`. Pin the actual serving/training environment and record checksums in manifests. Test sets must not enter training; record synthetic share and provenance. `data/README.md` and `models/README.md` describe storage policy.

## Git workflow
Clone your shared repo, branch from current main: `git switch -c m3/task-4.1-ui-detector` (example). Commit only your task paths, push the branch, open PR, teammate review; lead approves schema changes. No data/weights/secrets. Small text templates are tracked; place full datasets in ignored `data/local/` or approved shared storage and document paths. Track issue IDs by WBS task ID. Daily 10-minute check-in.

## Source and design decisions
Based on the supplied Mudrik Project Plan (English HTML); all 35 owners and dependencies preserved. `docs/source_plan.html` is the original plan. `docs/INTEGRATION.md` records proposed API and adapter contracts; freeze them with the team. All notebook cells are guided TODOs, not completed training. No evaluation results or real company data are included. The original plan groups multiple experiments under task IDs; confirm the headline nine-model counting convention with the team.
