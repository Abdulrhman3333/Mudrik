# 1.3 Metrics plan

One **primary metric** per model decides "better or worse". Secondary metrics explain why. Every model is compared to a baseline on a test set it never trained on. Code: `ml/metrics.py`; results go into `ml/results/results.csv` with `append_result`.

**Status: proposed by Omar, needs team agreement** (tick in the group chat, then mark agreed here).

## Models
| Task | Model | Primary metric | Also report | Baseline to beat | Test set | Starting target |
|---|---|---|---|---|---|---|
| 4.3 | Requirement classifier | **Macro F1** | Per-class F1, confusion matrix | Majority class; TF-IDF + Logistic Regression | PROMISE_exp test split (by project) + Arabic holdout | Beat TF-IDF + LR |
| 4.4 | Change-request classifier | **Macro F1** | **Missed-feature rate** (feature predicted as cosmetic), recall on `feature`, confusion matrix | Majority class; TF-IDF + Logistic Regression | 300 human-written messages, never paraphrased | Missed-feature rate 5% or less after the diff guard |
| 4.5 | Effort estimator | **MAE in story points** | MdAE; within-project and cross-project | Median and mean of the training points | Deep-SE, newest 20% per project | Beat the median baseline; if not, use catalog ranges (fallback) |
| 4.1 | UI detector | **mAP@0.5** | Recall per class, on RICO test and on the modern test set separately | Pretrained YOLO weights with no fine-tuning | CLAY test split; VINS iOS subset (modern) | Report the gap between RICO and modern |
| 4.2 | Style clustering | **Silhouette** | Purity on Enrico topics; grid image per cluster | Random cluster assignment | Enrico | Purity clearly above random |
| 4.2 | Palette extraction | **Manual check on 50 screens** (share judged right) | None | None | 50 hand-picked modern screens | No target yet |
| 4.6 | Starter recommender | **Precision@5** | Recall@5 | Most popular features in that category | Held-out past projects (leave one out) | Beat the popularity baseline |
| 5.4 | Scope optimizer | **Constraint violations** (must be 0) | Share of priority value kept | Greedy: drop cheapest-value features first | 30 over-budget scenarios | Zero violations |
| 2.3 | Label quality (not a model) | **Cohen's kappa** | Confusion between the two labellers | None | 200 double-labelled messages | 0.7 or more |

## Whole system (7.1)
| Test | Metric | Starting target |
|---|---|---|
| First prototype | Share of specs valid on the first try; time to render (median, p90) | 95%; under 30 s |
| Small edits | Share applied correctly on the first try; latency | 85%; under 3 s |
| Intake | Share of must-have features captured | 90% |

## Rules
- Report per-class numbers. Accuracy alone hides weak classes.
- Baselines use training data only, never test labels.
- Report the share of synthetic or outside data in every training set.
- A model that loses to its baseline still gets a row and a written reason.
- No number goes in the slides unless it is in `results.csv`.
