# Change-request messages (2.3)

Built by `ml/notebooks/change_data.ipynb` (`python -m ml.training.train_change` also rebuilds it) into `data/change_requests.csv`. Label rules: `docs/change_label_guide.md`.

| File | Rows | Text written by | Labels by | Split |
|---|---|---|---|---|
| `reviews/reviews_labelled.csv` | 177 | **Real users**: Arabic Google Play reviews of Saudi apps from [Arb-AppsReview](https://github.com/Arb-AppsReview/Arb-AppsReview) (MDPI Applied Sciences 2022, 12(11) 5547). Text only, no usernames | Claude (`label_a`) and ChatGPT (`label_b`, blind), adjudicated in `label` | `cv`: 5-fold CV score, then training |
| `test_prototype.csv` | 240 | ChatGPT (prompt 2 in `docs/chatgpt_prompts_2_3.md`) | ChatGPT | `test`: never trained on |
| `generated.csv` | 259 | Claude | Claude | `train` |
| `train_chatgpt.csv` | 360 | ChatGPT (prompt 3, told not to reuse test wording) | ChatGPT | `train` |
| `raw/<member>.csv` | 0 | Team, optional | Writer | half `test`, half `train` |

**Agreement:** Cohen's kappa **0.917** on the 177 reviews (94% raw agreement), 10 rows adjudicated with the guide's decision rules. Annotators: Claude (A) and GPT (B), labelling blind (LLM-as-annotator).

**Leakage checks** (`change_data.audit`): no group or exact-text overlap between splits, and train rows with character n-gram cosine >= 0.85 to any test or cv row are dropped.

`reviews/reviews_label_a.csv`, `reviews/reviews_for_label_b.csv` and `reviews/label_b.csv` are kept so the kappa can be re-checked.
