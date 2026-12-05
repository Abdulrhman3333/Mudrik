# 0.2 Kickoff decisions

Agreed on 5 Dec 2026. Change by PR only.

## Team
| Role | Member | Owns |
|---|---|---|
| M1 | Reham | Team lead, backend, LLM orchestrator, integration |
| M2 | Rawan | Frontend: renderer, edit panel, proposal and company pages |
| M3 | Omar | Computer vision and optimization: UI detector, palette and style, recommender, scope optimizer, reference screenshots to theme |
| M4 | Abdulrhman | NLP and ML: requirement and change classifiers, effort estimator, dependency and feasibility rules, change router |

Phase 0 (schema, demo company, kickoff) was set up by Omar; M1 reviews and owns the schema from here.

## Deadline and scope
- **Final deadline: Wednesday 9 Dec 2026.**
- **Scope: the full plan, all 35 tasks** in `TASK_ASSIGNMENTS.md`. Nothing is cut.
- Work in dependency order (below) so the end-to-end demo works early and models plug in as they finish.

## Data decisions (from Reham's dataset review)
| Task | Decision |
|---|---|
| 2.3 Change requests | Each member writes about **75 messages** (Arabic, English, mixed), about 300 human-written in total, kept as the test set before any generation. AURA (Arabic reviews, MIT) and Maalej (English reviews) are extra **training only**; they are app reviews, not prototype change requests. LLM expansion to about 1,500 with a human check of every row. Two people label the same 200 messages; Cohen's kappa at least 0.7. |
| 2.4 Gold scenarios | 40 scenarios (30 clear, 10 vague) across ordering, booking, listings; 5 over budget, 5 asking for features the catalog doesn't offer (e.g. `driver_app`, `virtual_tour`). `expected_feature_ids` use `data/demo_company/catalog.csv`. Reham drafts, Omar reviews. Never used for training. |
| 2.5 Modern screenshots | Use existing labelled datasets instead of labelling from scratch: **VINS iOS subset** as the modern test set (VINS Android partly comes from RICO, so it is not a modern test), **App Elements** and **UI element detection** for TabBar and SearchBar training, **MUD** for extra training. Check each license and review a sample of boxes first. One mapping table from each dataset's classes to our 12. A source is used for training or for test, never both. |

## Order of work
| Step | M1 Reham | M2 Rawan | M3 Omar | M4 Abdulrhman |
|---|---|---|---|---|
| 1 | Merge phase 0 PRs, 1.1 problem statement | 0.1 test PR, commit `frontend/package-lock.json`, 2.4 support | 2.5 modern test set, 2.4 review | 0.1 test PR, 1.3 metrics, 2.3 label guide |
| 2 | 3.1 sessions, state machine, versions | 3.2 renderer for all 19 components | 4.1 UI detector, 4.2 palette and style clusters | 2.3 change dataset, 4.3 requirement classifier |
| 3 | 3.3 LLM to spec, 1.2 interviews | 3.4 edits, 3.5 mock runtime | 4.6 recommender | 4.4 change classifier, 4.5 effort estimator, 5.2 rules |
| 4 | 5.1 slots and discovery mode | 6.1 proposal page | 5.4 scope optimizer, 5.5 reference theme | 5.3 change router and impact card |
| 5 | 6.3 deploy and export | 6.2 company dashboard, 7.1 end-to-end tests | 7.2 results table | 7.2 results support |
| 6 | 7.3 presentation, 7.4 rehearsals | 7.3, 7.4 | 7.3, 7.4 | 7.3, 7.4 |

## How we work
- **Check-in:** async in the group chat, daily: done, next, blocked. Blocked for more than half a day: say so, M1 reshuffles.
- **Storage:** shared Google Drive folder `mudrik_data/` for datasets, exports and model weights. Never in Git.
- **Git:** one branch per task, small PRs, one teammate review. Schema changes need M1's approval.
- **Contract:** `backend/schemas.py` v1 is frozen. LLM output must validate against it; the renderer only draws its 19 component types.

## Still open
- LLM provider and model for 3.3 (M1): pick by Arabic quality and valid-JSON rate on 20 test prompts.
- Who the double labellers are for the 2.3 kappa check.
