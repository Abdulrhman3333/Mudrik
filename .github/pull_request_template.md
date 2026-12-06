## Task
<!-- WBS task ID and title from TASK_ASSIGNMENTS.md, e.g. "4.1 Train the UI component detector" -->
- **Task:** 
- **Owner:** M_ 
- **Branch:** `mX/task-<id>-<short-name>`

## What changed
<!-- Short list of what this PR adds or changes, and why -->
- 

## Acceptance evidence
<!-- Paste the acceptance criterion for this task, then the proof: test output, screenshot, metric, notebook cell.
     If the task is only partly done, say what is left. Do not claim completion without evidence. -->
- **Criterion:** 
- **Evidence:** 

## How to test
<!-- Commands a reviewer can run from the repo root -->
```bash

```

## Checklist
- [ ] Branch is from current `main` and only touches this task's paths (or explains why not)
- [ ] No secrets, `.env` files, raw datasets, model weights or personal/interview data committed
- [ ] Tests pass locally (`python -m pytest backend/tests -q` and/or `cd frontend && npm run typecheck`)
- [ ] Unfinished parts are explicit `TODO`/stubs, not silent success or fabricated results
- [ ] App Spec / schema change? If yes: approved by M1 and `contracts/` + `frontend/src/lib/contracts.ts` regenerated
- [ ] Dependent or support teammates notified (see "Depends on" / "Support" columns)
- [ ] `TODO.md` updated: done items moved, new open items and blockers added

## Reviewer
<!-- At least one teammate other than the author reviews before merge -->
- @
