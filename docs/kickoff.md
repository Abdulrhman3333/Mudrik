# 0.2 Kickoff decisions

Agreed on 5 Dec 2026. Change by PR only.

## Team
| Role | Member | Owns |
|---|---|---|
| M1 | Reham | Team lead, backend, LLM orchestrator, integration |
| M2 | Rawan | Frontend: renderer, edit panel, proposal and company pages |
| M3 | Omar | Computer vision: UI detector, palette, reference screenshots to theme |
| M4 | Abdulrhman | NLP and ML: change classifier, effort estimate, rules |

Phase 0 (schema, demo company, kickoff) was set up by Omar; M1 reviews and owns the schema from here.

## Deadline and scope
- **Final deadline: Wednesday 9 Dec 2026.** That leaves 4 working days (6 to 9 Dec), so we use a **cut-down version of the compressed plan**. The 35-task plan assumed 8 weeks.
- Rule: a working end-to-end demo beats more models. Every model needs a baseline and an honest result, even if it loses.

### Kept
| Area | Tasks | Cut-down target |
|---|---|---|
| Walking skeleton | 3.1, 3.2, 3.3, 3.4, 3.5 | In-memory store (no Postgres), one LLM call to spec, the 19 schema components, cosmetic edits as JSON Patch, versions and undo, mock login/cart/pay |
| Change classifier | 2.3, 4.4, 5.3 | About 300 human-written messages with a split column; TF-IDF + logistic regression baseline vs one stronger model; router + simple impact card |
| UI detector | 2.1 (done), 2.5, 4.1 | 30 modern screenshots labelled as test set only; YOLOv8n on a CLAY subset, one Colab run; RICO test vs modern test |
| Theme from screenshots | 4.2, 5.5 | Palette by k-means only (no style clusters); detector + palette to theme |
| Estimate | 2.2 (done), 4.5, 5.2 | One estimator experiment vs median baseline on Deep-SE; product uses catalog-based ranges; dependency and feasibility rules |
| Submit and review | 6.1, 6.2 | Lock on submit, withdraw before review, review page with approve / decline / request changes + comment |
| Evaluation and demo | 2.4, 7.1, 7.2, 7.3, 7.4 | 10 gold scenarios (not 40), results table, slides, demo script, one rehearsal |
| Docs | 1.1, 1.3 | Half-page problem statement; metrics.py covers only the models we train |

### Cut (say so in the report)
1.2 interviews, 4.3 requirement classifier, 4.6 recommender, 5.1 discovery mode (one clarifying question only), 5.4 ILP optimizer, 6.3 public deployment (local run from README only), style clusters, PDF export, Postgres, real auth, user study.

## Day plan
| Day | M1 Reham | M2 Rawan | M3 Omar | M4 Abdulrhman |
|---|---|---|---|---|
| Sat 5 | Review and merge phase 0 PRs | Merge a test PR, commit `frontend/package-lock.json` | Phase 0 setup | Merge a test PR |
| Sun 6 | 3.1 sessions and versions, 3.3 LLM to spec | 3.2 renderer for all 19 components | 2.5 label 30 modern screenshots, start 4.1 training | 2.3 change dataset, 5.2 rules |
| Mon 7 | 3.4 patch API, 1.1 problem statement | 3.4 edit panel, 3.5 mock runtime | 4.1 evaluation, 4.2 palette | 4.4 change classifier, 4.5 estimator |
| Tue 8 | Wire ML adapters, 6.1 lock API | 6.1 and 6.2 pages, impact card | 5.5 reference screenshots to theme | 5.3 router, results rows |
| Wed 9 | Run 10 gold scenarios, slides, rehearse, submit | Fix demo bugs | 7.2 results table | 7.2 results table |

**Feature freeze: Tuesday 8 Dec, 9 PM.** Wednesday is for bugs, numbers and the presentation only.

## How we work
- **Check-in:** async in the group chat, daily before 10 PM: done, next, blocked. Blocked for more than half a day: say so, M1 reshuffles.
- **Storage:** shared Google Drive folder `mudrik_data/` for datasets, exports and model weights. Never in Git.
- **Git:** one branch per task, small PRs, one teammate review. Schema changes need M1's approval.
- **Contract:** `backend/schemas.py` v1 is frozen. LLM output must validate against it; the renderer only draws its 19 component types.

## Still open (decide by Sunday morning)
- LLM provider and model for 3.3 (M1): pick by Arabic quality and valid-JSON rate on 10 test prompts.
- Who writes the 10 gold scenarios (2.4): proposed M2 with M1 review.
