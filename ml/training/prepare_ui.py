"""M3 2.1: convert CLAY labels + RICO view hierarchies into a 12-class YOLO dataset.

How the sources fit together (verified on real RICO/CLAY files):
- CLAY ``clay_labels.csv`` has ``screen_id, node_id, label`` (label ids in ``label_map.txt``).
- ``screen_id`` is the RICO UI number; ``node_id`` equals the ``pointer`` field of a node in
  RICO ``combined/<screen_id>.json`` (``activity.root`` tree). Node ``bounds`` are
  ``[x1, y1, x2, y2]`` in full-screen device pixels whose short side is 1440
  (1440x2560 portrait). The screenshot ``combined/<screen_id>.jpg`` is the same screen
  scaled down (1080x1920 or 540x960), so boxes are normalised by
  ``screenshot size * 1440 / short side``. The root bounds are NOT the screen: on
  dialogs and pop-ups the root only covers the dialog window.
- CLAY ships train/dev/test screen splits that are already app-disjoint
  (no RICO app package appears in two splits), so they are reused as train/val/test.

The notebook ``ml/notebooks/ui_eda.ipynb`` explores the data; this module holds the
reusable conversion code. Raw data and the exported dataset stay outside Git.

CLI example (Colab)::

    python -m ml.training.prepare_ui --clay-dir /content/data/clay \
        --rico-dir /content/data/rico/combined --out /content/yolo_clay12
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

import pandas as pd

# Fixed class order from data/ui/README.md. Index = YOLO class id. Do not reorder.
CLASS_NAMES = [
    "Button", "TextInput", "Image", "Icon", "Text", "AppBar",
    "BottomNav", "TabBar", "ListItem", "Card", "Toggle", "SearchBar",
]

# CLAY type name -> Mudrik class. Types not listed are dropped (ROOT, BACKGROUND, CONTAINER,
# MAP, PAGER_INDICATOR, SLIDER, SPINNER, PROGRESS_BAR, ADVERTISEMENT, DRAWER, DATE_PICKER,
# NUMBER_STEPPER). CLAY has no source for TabBar or SearchBar: those must come from VINS
# or the modern labelled set (task 2.5). Review this table with M2 (renderer names).
CLAY_TO_MUDRIK = {
    "BUTTON": "Button",
    "TEXT_INPUT": "TextInput",
    "IMAGE": "Image",
    "PICTOGRAM": "Icon",
    "TEXT": "Text",
    "LABEL": "Text",
    "TOOLBAR": "AppBar",
    "NAVIGATION_BAR": "BottomNav",
    "LIST_ITEM": "ListItem",
    "CARD_VIEW": "Card",
    "SWITCH": "Toggle",
    "CHECK_BOX": "Toggle",
    "RADIO_BUTTON": "Toggle",
}

CLAY_SPLIT_FILES = {"train": "split_train_id.txt", "val": "split_dev_id.txt", "test": "split_test_id.txt"}


def read_label_map(clay_dir: Path) -> dict[int, str]:
    """Parse CLAY ``label_map.txt`` lines like ``3: BUTTON``."""
    mapping = {}
    for line in Path(clay_dir, "label_map.txt").read_text(encoding="utf-8").splitlines():
        if ":" in line:
            key, name = line.split(":", 1)
            mapping[int(key.strip())] = name.strip()
    return mapping


def load_clay(clay_dir: Path) -> pd.DataFrame:
    """CLAY labels with ``clay_name`` and ``mudrik_class`` (None when dropped)."""
    clay_dir = Path(clay_dir)
    df = pd.read_csv(clay_dir / "clay_labels.csv", dtype={"node_id": str})
    names = read_label_map(clay_dir)
    df["clay_name"] = df["label"].map(names)
    df["mudrik_class"] = df["clay_name"].map(CLAY_TO_MUDRIK)
    return df


def load_splits(clay_dir: Path) -> dict[int, str]:
    """screen_id -> 'train' | 'val' | 'test' from CLAY's official split files."""
    out = {}
    for split, fname in CLAY_SPLIT_FILES.items():
        for token in Path(clay_dir, fname).read_text().split():
            out[int(token)] = split
    return out


def load_rico_apps(ui_details_csv: Path) -> pd.DataFrame:
    """RICO ``ui_details.csv`` -> columns screen_id, app_id (package name)."""
    ui = pd.read_csv(ui_details_csv)
    ui = ui.rename(columns={"UI Number": "screen_id", "App Package Name": "app_id"})
    return ui[["screen_id", "app_id"]]


def index_view_hierarchy(json_path: Path) -> tuple[list[int], dict[str, list[int]]]:
    """Return (root_bounds, {pointer: bounds}) for one RICO screen. Raises on unreadable JSON."""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    root = data["activity"]["root"]
    nodes: dict[str, list[int]] = {}
    stack = [root]
    while stack:
        node = stack.pop()
        if not node:
            continue
        if node.get("pointer") and node.get("bounds"):
            nodes[node["pointer"]] = node["bounds"]
        stack.extend(node.get("children") or [])
    return root["bounds"], nodes


# Android classes that mean "search bar" or "tab bar". CLAY has no label for either, but RICO's
# view hierarchy keeps each node's class and its framework ancestors, so subclasses match too.
SEARCH_CLASSES = ("SearchView",)
TAB_CLASSES = ("TabLayout", "TabWidget", "PagerSlidingTabStrip", "SlidingTabLayout", "PagerTabStrip")
EDIT_CLASSES = ("EditText", "AutoCompleteTextView")


def _names(node: dict) -> list[str]:
    """The node's class plus its ancestors, short names only (android.widget.SearchView -> SearchView)."""
    full = [node.get("class") or ""] + list(node.get("ancestors") or [])
    return [n.rsplit(".", 1)[-1] for n in full if n]


def _has(names: list[str], wanted: tuple[str, ...]) -> bool:
    return any(n.endswith(w) for n in names for w in wanted)


def mine_tab_search(json_path: Path) -> dict[str, tuple[str, list[int]]]:
    """{pointer: (class, bounds)} for SearchBar and TabBar nodes found by Android class name.

    Pointers of text fields *inside* a mined search bar are returned as ("_inside_search", bounds)
    so their CLAY TextInput box can be dropped (one bar, one label).

    SearchBar: a SearchView, or an EditText whose id, text or description says "search"
    (an EditText inside a SearchView is skipped, the SearchView box is kept).
    TabBar: TabLayout and similar (nested tab nodes inside one tab bar are skipped).
    Only visible nodes with a plausible bar shape are kept (wide and not tall).
    """
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    root = data["activity"]["root"]
    rw, rh = root["bounds"][2] - root["bounds"][0], root["bounds"][3] - root["bounds"][1]
    found: dict[str, tuple[str, list[int]]] = {}
    stack = [(root, None)]
    while stack:
        node, inside = stack.pop()
        if not node:
            continue
        names, b = _names(node), node.get("bounds")
        cls = None
        if not inside and node.get("visible-to-user", True) and b and node.get("pointer"):
            words = " ".join(str(node.get(k) or "") for k in ("resource-id", "text", "content-desc")).lower()
            if _has(names, SEARCH_CLASSES) or (_has(names, EDIT_CLASSES) and "search" in words):
                cls = "SearchBar"
            elif _has(names, TAB_CLASSES):
                cls = "TabBar"
            if cls:
                w, h = b[2] - b[0], b[3] - b[1]
                if w <= 0 or h <= 0 or w < 0.3 * rw or h > 0.15 * max(rh, 1):
                    cls = None  # not bar-shaped: an icon-only search button or a full-page tab host
                else:
                    found[node["pointer"]] = (cls, b)
        if inside == "SearchBar" and node.get("pointer") and _has(names, EDIT_CLASSES):
            found.setdefault(node["pointer"], ("_inside_search", b))
        for child in node.get("children") or []:
            stack.append((child, inside or cls))
    return found


VH_SHORT_SIDE = 1440  # RICO view-hierarchy coordinates: short side of the screen in pixels


def screen_space(image_size: tuple[int, int]) -> tuple[float, float]:
    """Full-screen view-hierarchy size for a screenshot of ``image_size`` (w, h)."""
    w, h = image_size
    scale = VH_SHORT_SIDE / min(w, h)
    return w * scale, h * scale


def screen_to_yolo(labels: pd.DataFrame, json_path: Path, image_size: tuple[int, int],
                   min_rel: float = 0.003, mined: dict | None = None) -> tuple[list[str], dict]:
    """YOLO label lines for one screen plus match stats.

    ``labels`` holds that screen's CLAY rows with ``node_id`` and ``mudrik_class``;
    ``image_size`` is the screenshot's (width, height). Boxes are clipped to the screen;
    boxes thinner than ``min_rel`` of the screen (about 4 px at 1440 wide) are dropped.
    """
    _, nodes = index_view_hierarchy(json_path)
    rw, rh = screen_space(image_size)
    rx1, ry1, rx2, ry2 = 0, 0, rw, rh
    lines, stats = [], Counter()
    mined = mined or {}
    rows = []
    for node_id, cls in labels[["node_id", "mudrik_class"]].itertuples(index=False):
        tag = mined.get(node_id, (None,))[0]
        if tag == "_inside_search":
            if isinstance(cls, str):
                stats["dropped_inside_search"] += 1  # text field inside a search bar: one bar, one label
            continue
        if tag in ("SearchBar", "TabBar") and (not isinstance(cls, str) or (cls == "TextInput" and tag == "SearchBar")):
            cls = tag  # CLAY's TextInput becomes SearchBar; an unlabelled tab bar gets labelled
            stats[f"mined_{tag}"] += 1
        rows.append((node_id, cls))
    labelled = {pid for pid, _ in rows}
    for pid, (tag, _) in mined.items():
        if tag in ("SearchBar", "TabBar") and pid not in labelled:
            rows.append((pid, tag))  # node CLAY never mentioned
            stats[f"mined_{tag}"] += 1
    for node_id, cls in rows:
        if not isinstance(cls, str):
            continue
        bounds = nodes.get(node_id) or (mined[node_id][1] if node_id in mined else None)
        if bounds is None:
            stats["unmatched"] += 1
            continue
        x1, y1 = max(bounds[0], rx1), max(bounds[1], ry1)
        x2, y2 = min(bounds[2], rx2), min(bounds[3], ry2)
        w, h = (x2 - x1) / rw, (y2 - y1) / rh
        if w < min_rel or h < min_rel:
            stats["too_small"] += 1
            continue
        cx, cy = (x1 + x2) / 2 / rw, (y1 + y2) / 2 / rh
        lines.append(f"{CLASS_NAMES.index(cls)} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")
        stats["kept"] += 1
    return lines, dict(stats)


def export_yolo(clay: pd.DataFrame, splits: dict[int, str], rico_dir: Path, out_dir: Path,
                apps: pd.DataFrame | None = None, max_side: int = 960, limit: int | None = None,
                seed: int = 42, mine: bool = False) -> pd.DataFrame:
    """Write images/ and labels/ per split plus data.yaml; return the manifest.

    Never touches the source folder. Images are downscaled so the longest side is at
    most ``max_side`` (YOLO labels are normalised, so they stay valid).
    """
    from PIL import Image

    rico_dir, out_dir = Path(rico_dir), Path(out_dir)
    screens = sorted(s for s in clay["screen_id"].unique() if s in splits)
    if limit:
        random.Random(seed).shuffle(screens)
        screens = sorted(screens[:limit])
    app_of = dict(zip(apps["screen_id"], apps["app_id"])) if apps is not None else {}
    grouped = clay[clay["screen_id"].isin(screens)].groupby("screen_id")
    rows, totals = [], Counter()
    for sid, group in grouped:
        split = splits[sid]
        img_src, js = rico_dir / f"{sid}.jpg", rico_dir / f"{sid}.json"
        if not (img_src.exists() and js.exists()):
            totals["missing_files"] += 1
            continue
        try:
            img = Image.open(img_src).convert("RGB")
            lines, stats = screen_to_yolo(group, js, img.size, mined=mine_tab_search(js) if mine else None)
        except Exception:  # truncated or corrupt source file: skip and count it
            totals["corrupt"] += 1
            continue
        totals.update(stats)
        img.thumbnail((max_side, max_side))
        img_out = out_dir / "images" / split / f"{sid}.jpg"
        lbl_out = out_dir / "labels" / split / f"{sid}.txt"
        img_out.parent.mkdir(parents=True, exist_ok=True)
        lbl_out.parent.mkdir(parents=True, exist_ok=True)
        img.save(img_out, quality=90)
        lbl_out.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        rows.append({"app_id": app_of.get(sid, ""), "screen_id": sid,
                     "image_path": img_out.relative_to(out_dir).as_posix(),
                     "annotation_path": lbl_out.relative_to(out_dir).as_posix(),
                     "source": "clay+rico+mined" if mine else "clay+rico", "split": split, "n_boxes": len(lines)})
    print("export totals:", dict(totals))
    if not rows:
        raise FileNotFoundError(f"No screen had both <id>.jpg and <id>.json in {rico_dir}; "
                                "check that RICO 'combined/' was fully extracted.")
    write_data_yaml(out_dir)
    manifest = pd.DataFrame(rows)
    manifest.to_csv(out_dir / "manifest.csv", index=False)
    return manifest


def write_data_yaml(out_dir: Path) -> Path:
    """Ultralytics dataset file with the fixed 12-class order."""
    names = "\n".join(f"  {i}: {n}" for i, n in enumerate(CLASS_NAMES))
    text = f"path: {Path(out_dir).as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n{names}\n"
    path = Path(out_dir) / "data.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def validate_yolo(out_dir: Path) -> dict:
    """Check every label file: 5 fields, class id in range, values in [0, 1], image exists."""
    out_dir = Path(out_dir)
    report = Counter()
    per_class = Counter()
    for lbl in out_dir.glob("labels/*/*.txt"):
        split = lbl.parent.name
        if not (out_dir / "images" / split / f"{lbl.stem}.jpg").exists():
            report["label_without_image"] += 1
        lines = [l for l in lbl.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not lines:
            report["empty_label_files"] += 1
        for line in lines:
            parts = line.split()
            if len(parts) != 5:
                report["bad_field_count"] += 1
                continue
            cls, vals = int(parts[0]), [float(v) for v in parts[1:]]
            if not 0 <= cls < len(CLASS_NAMES):
                report["bad_class_id"] += 1
            if any(v < 0 or v > 1 for v in vals) or vals[2] <= 0 or vals[3] <= 0:
                report["out_of_range"] += 1
            per_class[(split, CLASS_NAMES[cls] if 0 <= cls < len(CLASS_NAMES) else cls)] += 1
        report["label_files"] += 1
    for img in out_dir.glob("images/*/*.jpg"):
        if not (out_dir / "labels" / img.parent.name / f"{img.stem}.txt").exists():
            report["image_without_label"] += 1
    return {"summary": dict(report), "boxes_per_split_class": dict(per_class)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--clay-dir", type=Path, required=True)
    parser.add_argument("--rico-dir", type=Path, required=True, help="folder with <id>.jpg and <id>.json")
    parser.add_argument("--ui-details", type=Path, default=None, help="RICO ui_details.csv (adds app_id)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-side", type=int, default=960)
    parser.add_argument("--limit", type=int, default=None, help="convert a random subset of screens")
    args = parser.parse_args()
    clay = load_clay(args.clay_dir)
    apps = load_rico_apps(args.ui_details) if args.ui_details else None
    manifest = export_yolo(clay, load_splits(args.clay_dir), args.rico_dir, args.out,
                           apps=apps, max_side=args.max_side, limit=args.limit)
    print(manifest.groupby("split").size().to_dict())
    print(validate_yolo(args.out)["summary"])


if __name__ == "__main__":
    main()
