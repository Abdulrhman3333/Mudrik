# 2.1 UI data (CLAY + RICO, VINS optional)

Images, labels and the YOLO export are **not in Git**. `ml/notebooks/ui_eda.ipynb` downloads
RICO to the Colab disk and saves small files plus `yolo_clay12.zip` to `MyDrive/mudrik_data/ui/`.
Conversion code: `ml/training/prepare_ui.py`.

## Sources

| Dataset | Source | Licence | Size |
|---|---|---|---|
| RICO `unique_uis.tar.gz` + `ui_details.csv` | `https://storage.googleapis.com/crowdstf-rico-uiuc-4540/rico_dataset_v0.1/` | CC BY 4.0 per interactionmining.org — confirm before redistributing | 6.5 GB, ~66k screens |
| CLAY labels (Li et al., CHI 2022) | [google-research-datasets/clay](https://github.com/google-research-datasets/clay) | no LICENSE file in the repo; cite the paper | 1,427,915 labelled nodes on 59,555 screens |
| VINS | not used yet | — | — |

## How they join (checked on real files)

- CLAY `node_id` = RICO node `pointer` (100% match on the tested sample).
- RICO node `bounds` are full-screen pixels with a 1440 short side (1440x2560 portrait). Screenshots are 1080x1920 or 540x960, so boxes are normalised by `screenshot size x 1440 / short side`.
- Do **not** normalise by the view-hierarchy root: on dialogs the root covers only the dialog window.

## Classes

Fixed YOLO order: Button, TextInput, Image, Icon, Text, AppBar, BottomNav, TabBar, ListItem, Card, Toggle, SearchBar.

| Mudrik class | CLAY types |
|---|---|
| Button | BUTTON |
| TextInput | TEXT_INPUT |
| Image | IMAGE |
| Icon | PICTOGRAM |
| Text | TEXT, LABEL |
| AppBar | TOOLBAR |
| BottomNav | NAVIGATION_BAR |
| ListItem | LIST_ITEM |
| Card | CARD_VIEW |
| Toggle | SWITCH, CHECK_BOX, RADIO_BUTTON |
| TabBar, SearchBar | **none in CLAY**: need VINS or the 2.5 modern set |

Dropped CLAY types: ROOT, BACKGROUND, CONTAINER, MAP, PAGER_INDICATOR, SLIDER, SPINNER, PROGRESS_BAR, ADVERTISEMENT, DRAWER, DATE_PICKER, NUMBER_STEPPER.
Agree renderer names with M2 (e.g. Button → PrimaryButton).

## Splits

CLAY's official train/dev/test screen lists are reused as train/val/test. They are app-disjoint (0 RICO app packages shared between splits), so no app leaks into test.

## Export layout (`yolo_clay12.zip`)

`images/{train,val,test}/<screen_id>.jpg` (longest side ≤ 960), `labels/{train,val,test}/<screen_id>.txt`, `data.yaml`, `manifest.csv` with `app_id, screen_id, image_path, annotation_path, source, split, n_boxes`.
