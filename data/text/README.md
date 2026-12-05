# 2.2 Text data (PROMISE_exp, Deep-SE, TAWOS)

Raw and processed files are **not in Git**. `ml/notebooks/text_eda.ipynb` downloads them to
`MyDrive/mudrik_data/text/` in Colab (or `data/local/text/` locally, git-ignored).

## Sources

| Dataset | Used by | Source | Licence | Size |
|---|---|---|---|---|
| PROMISE_exp (Lima et al., 2019) | 4.3 | [ARFF mirror](https://github.com/AleksandarMitrevski/se-requirements-classification/tree/master/0-datasets/PROMISE_exp) | CC BY-SA 3.0 (file header) | 969 requirements, 47 projects, 12 classes |
| Deep-SE (Choetkiertikul et al., 2018) | 4.5 | [morakotch/datasets](https://github.com/morakotch/datasets/tree/master/storypoint/IEEE%20TSE2018/dataset) | see source repo; cite the paper | 23,313 issues, 16 projects |
| TAWOS (Tawosi et al., 2022) | 4.5 (optional) | [doi:10.5522/04/21308124](https://doi.org/10.5522/04/21308124), MySQL dump, manual download | Apache 2.0 | not loaded yet |

## Checksums (sha256, first 16 hex) — downloaded 2026-12-03

| File | sha256 |
|---|---|
| PROMISE_exp.arff | 7475c2904648912e |
| deepse/appceleratorstudio.csv | 43f2de728c425108 |
| deepse/aptanastudio.csv | c7af639b52a5a679 |
| deepse/bamboo.csv | 90d64e163896168e |
| deepse/clover.csv | 8218c05d864d2130 |
| deepse/datamanagement.csv | 5bed6be21916f86a |
| deepse/duracloud.csv | ca9c2252eea0848c |
| deepse/jirasoftware.csv | 2e6f525c0d88ed36 |
| deepse/mesos.csv | 192814946b6d61e0 |
| deepse/moodle.csv | 5aff0df8cf96cdaa |
| deepse/mule.csv | a4e7cf46f94ba3ec |
| deepse/mulestudio.csv | e2a6019d1bcce888 |
| deepse/springxd.csv | edbef829fbfb9dae |
| deepse/talenddataquality.csv | 43d1cfab94d8fdcb |
| deepse/talendesb.csv | 4929b8627e14c8fe |
| deepse/titanium.csv | a1ecb54d8a8a15b9 |
| deepse/usergrid.csv | 71fabca08e9172cc |

## Normalised outputs (Drive `processed/`)

- `promise_normalized.csv`: `text, label, label_4, language, project_id, split`.
  `split` is by `project_id` (70/15/15, seed 42), so no SRS document is in two splits.
  `label_4` is a **proposed** mapping to Mudrik's labels (F→functional, LF→visual, L and PO→constraint, rest→non_functional); confirm with M4 and the lead before 4.3.
- `deepse_normalized.csv`: `text, story_points, project_id, issue_key, order, split, source`.
  `split` is by time inside each project (oldest 60% train, 20% val, newest 20% test; issue-key number as the order).

## Rules

- Story points are relative effort inside one team. They are **not** hours or SAR and are not comparable across projects.
- If TAWOS is added, de-duplicate issue keys against Deep-SE (shared projects) before any train/test split.
- Keep any Arabic holdout independent of training.
