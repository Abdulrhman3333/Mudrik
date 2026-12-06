# Data policy
Only schemas, empty CSV/JSON templates and the tiny synthetic coffee catalog fixture are tracked. They are not training or evaluation evidence. Replace large working datasets locally or via approved shared storage (do not force-add ignored data). Record source, license, checksum, split strategy, synthetic share and access permissions in each dataset README. Do not include private customer chats or identifiable interviews. Keep evaluation sets frozen outside training access. M4 owns text and catalog; M3 owns UI/reference apps; M2 owns gold scenarios. Shared storage URL: **TODO team lead**.

## `reference_apps.csv` (4.6)
54 public apps (18 ordering, 18 booking, 18 listings) with their features as demo-catalog ids. Feature lists were **drafted from general knowledge by Claude (AI) on 6 Dec 2026**. The 12 test rows were then checked against public store listings and help pages (`verified = yes`; method, evidence links and every added or removed id in `data/reference_apps_verification.md`). The 42 train rows are still unverified drafts (`verified = no`). The `split` column was frozen once by `ml/training/train_recommender.py` (4 test apps per category, seed 42); do not change it.

## `requirements/` (4.3)
See `data/requirements/README.md`: synthetic Arabic train set and the human-written gold clauses the team labels for the Arabic test.
