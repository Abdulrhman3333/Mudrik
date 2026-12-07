# Requirement classifier data (4.3)

Labels: `functional`, `non_functional`, `visual`, `constraint` (docs/INTEGRATION.md).
Training and scoring: `python -m ml.training.train_requirements` (also `ml/notebooks/requirement_classifier.ipynb`).

| File | Rows | Source | Labels | Split |
|---|---|---|---|---|
| PROMISE_exp (`data/local/text/`, not in Git) | 969 | Lima et al. 2019, see `data/text/README.md` | 12 classes mapped to 4 (below) | by project 70/15/15, seed 42 |
| `generated_ar.csv` | 204 | **Synthetic**: written by Claude (AI) on 6 Dec 2026 in Saudi client style, plus a few English lines | rules below | `train` only |
| `gold_clauses_to_label.csv` | 207 | **Human-written**: the 40 gold scenarios (`data/gold_scenarios.json`), cut into clauses at commas and full stops | empty: the team fills them | `test` only |
| `gold_clauses_labelled.csv` | 207 (150 scored) | the file above, labelled by Omar on 6 Dec 2026 | `label_omar` keeps his original tags; `label` maps feature → functional, constraint → constraint; context, goal and vague rows are not requirements and stay empty | `test` only |

**Mapping from PROMISE:** F → functional; LF (look and feel) → visual; L (legal) and PO (portability) → constraint; A, FT, MN, O, PE, SC, SE, US → non_functional.

**Labelling rules (Arabic test and synthetic set):**
- functional: something the app **does** ("العميل يحجز موعد").
- non_functional: how **well, fast or safely** it works ("يفتح بسرعة", "البيانات مشفرة").
- visual: how it **looks** ("الألوان هادية", "الشعار فوق").
- constraint: budget, deadline, platforms, required providers or systems, laws ("الميزانية 40 ألف", "آيفون وأندرويد", "لازم مدى").
- A clause that mixes two (e.g. budget and deadline) gets the first one mentioned.

**Leakage:** a synthetic row identical to a test clause is dropped before training (`load_dataset`).
**Synthetic share** of the final training set: 19.6% (manifest `synthetic_share_of_train`).

**What the gold clauses contain:** 107 functional, 43 constraint, 57 not a requirement (30 context, 16 goal, 11 vague), and **no visual or non_functional rows**. So the Arabic test only measures functional vs constraint; report macro F1 over the labels present (`macro_f1_present`) next to the 4-label number. One labeller, so no kappa yet.
