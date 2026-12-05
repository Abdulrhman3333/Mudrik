# 2.5 Modern screenshots

Images, labels and exports are **not in Git**. Notebook: `ml/notebooks/modern_ui.ipynb`. Conversion code: `ml/training/prepare_modern.py` (tested in `ml/tests/test_prepare_modern.py`).

## Sources
| Source | Licence | Screens | Used as |
|---|---|---|---|
| VINS iPhone (Bunian et al., CHI 2021, github.com/sbunian/VINS) | Repo Apache 2.0; cite the paper | ~1,200 | **Modern test set**, never trained on |
| VINS new Android | same | ~740 | Optional fine-tuning (train 85% / val 15%) |
| VINS from RICO, design sites, wireframes | same | ~2,860 | Not used: RICO overlaps CLAY training; the rest are not real app screens |
| Hand-labelled modern set | Our screenshots; each source in `sources.csv` | optional | Extra test for SearchBar and ListItem |
| Roboflow "App Elements", "UI element detection" | CC BY 4.0 | | Not used yet. Classes are noisy (75 short-video app classes; many numeric junk classes). Training only, after a 20-image review per class. Never test. |

## Class coverage
The raw VINS files hold 21 class names (more than the paper lists). They cover **10 of our 12** classes.

| Our class | VINS class |
|---|---|
| Button | TextButton |
| TextInput | EditText |
| Image | Image |
| Icon | Icon |
| Text | Text |
| Toggle | Switch, CheckedTextView, CheckBox, Checkbox, Remember |
| TabBar | Multi_Tab |
| AppBar | Toolbar |
| BottomNav | Bottom_Navigation |
| Card | Card |
| SearchBar, ListItem | **none**: not scored on VINS. SearchBar training labels are mined from RICO view hierarchies (4.1) |

Dropped VINS classes: BackgroundImage, UpperTaskBar (phone status bar), Drawer, Modal, PageIndicator, Spinner, Map. Any other VINS class stops the export until someone maps or drops it. In VINS a search field is labelled EditText, so when scoring on VINS, SearchBar predictions count as TextInput.

## Box rules for hand labelling
- Use **exactly** our 12 class names in Roboflow. The notebook remaps Roboflow's alphabetical ids to our fixed order.
- **Button:** the whole tappable area, including its icon and text. Do not also box the text inside it.
- **Icon:** a standalone pictogram that is not inside a button.
- **Text:** one box per text block (a title, a paragraph), not per word.
- **AppBar:** the top bar of the app (title, back, actions). Not the phone's status bar (clock, battery).
- **BottomNav:** the bottom bar with 3 to 5 destinations. **TabBar:** tabs inside the page (e.g. "Menu | Reviews").
- **SearchBar:** the input field with a search icon. A search *icon* alone is an Icon.
- **Card:** a bordered or raised container grouping content. **ListItem:** one row of a list. A card inside a list is a Card.
- **Toggle:** switch, checkbox or radio button.
- Skip anything smaller than about 4 px at 1440 px width; skip keyboards and system popups.

## Result (5 Dec 2026, Colab run)
- VINS iPhone test: **1,207 screens**; VINS new Android: 629 train / 111 val. 32,050 boxes kept, 2,301 dropped (dropped classes). All 1,947 label files pass validation.
- Visual check: boxes sit on the real buttons, images, text and inputs; no shifted boxes seen on the 6 sampled screens.
- Export: `MyDrive/mudrik_data/ui/yolo_modern12.zip` (shootix Drive).

## Done when
`yolo_modern12.zip` (VINS iPhone test) is exported and validated. Results on it are reported separately from the RICO test in 4.1.
