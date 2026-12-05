# 2.4 Gold scenarios

`data/gold_scenarios.json` holds **40 fixed client sessions** that test the whole system (3.3 intake, 5.1 discovery, 5.2 feasibility, 5.4 optimizer, 7.1 end to end). **Never train or tune prompts on them.**

**Status: draft written by Omar with AI help. Needs review by Rawan (M2) and Reham (M1).** Because an AI helped write them, rewrite at least 10 of the messages in your own words, so the test isn't written in the same style the LLM produces.

## What is in it
| | Count |
|---|---|
| Clear / vague briefs | 30 / 10 |
| Ordering / booking / listings | 14 / 13 / 13 |
| Arabic (Saudi dialect) / English / mixed | 17 / 13 / 10 |
| Over budget | 5 (G008, G009, G021, G022, G035) |
| Asking for something the studio doesn't offer | 5 (G010 driver app, G023 referral, G024 offline mode, G036 3D tour, G037 AR preview, off-catalog) |

## Fields
| Field | Meaning |
|---|---|
| `messages` | What the client types, in order |
| `expected_feature_ids` | Catalog features the spec should contain, **including dependencies** (e.g. order tracking adds push notifications) |
| `must_have_ids` | Features the client clearly called essential; the optimizer may never drop them |
| `expected_unsupported` | Requests the feasibility checker must flag: `not_offered` (in the catalog but not offered) or `needs_review` (not in the catalog at all) |
| `budget_sar_max` | The client's stated budget, `null` if not given |
| `deadline_weeks`, `platforms` | As stated by the client; `null` if not given |
| `tags` | `over_budget`, `unsupported_feature`, `discovery` (vague brief) |

## Budget rule
Minimum cost = sum of minimum feature hours x mean hourly rate (176 SAR). Maximum cost = sum of maximum hours x 176 x 1.35 (design, QA and PM overhead). **Over budget** = the client's budget is below the minimum cost. All prices are the demo company's invented rates.

## Check
`python -m scripts.check_gold` validates every scenario against `data/demo_company/catalog.csv` (ids exist, dependencies included, one variant per group, tags match the budget rule). It also runs in `backend/tests/test_gold.py`.

## Vague briefs
For the 10 `discovery` scenarios, `expected_feature_ids` is the smallest sensible starter set, not the full app. Score them on: rounds to the first prototype, and whether the must-haves appear.
