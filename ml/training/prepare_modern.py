"""M3 2.5: turn modern labelled screenshots into the same 12-class YOLO format as CLAY (2.1).

Sources (checked 5 Dec 2026):
- VINS (Bunian et al., CHI 2021, github.com/sbunian/VINS, repo Apache 2.0). Pascal VOC XML.
  Subsets: ~1,200 iPhone, ~740 new Android, ~2,000 Android taken from RICO, ~600 design-site
  screens, ~260 wireframes.
  * iPhone -> **modern test set** (never trained on).
  * new Android -> optional fine-tuning data.
  * RICO / design sites / wireframes -> not used: RICO overlaps CLAY training, the others are
    not real app screens.
- SearchBar training labels come from RICO view hierarchies (prepare_ui mining), not VINS.

The raw VINS files hold 21 class names (more than the paper lists). They cover 10 of our 12
classes; SearchBar and ListItem have no VINS data, so on VINS the detector is not scored on them
(metrics.detection_metrics gives None for classes with no ground truth). In VINS a search field
is an EditText, so when scoring on VINS, SearchBar predictions are merged into TextInput.
"""
from __future__ import annotations

import argparse
import random
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pandas as pd

from ml.training.prepare_ui import CLASS_NAMES, validate_yolo, write_data_yaml

# VINS class -> Mudrik class. Every VINS class must be here or in VINS_DROP, otherwise we stop.
VINS_TO_MUDRIK = {
    'TextButton': 'Button',
    'EditText': 'TextInput',
    'Image': 'Image',
    'Icon': 'Icon',
    'Text': 'Text',
    'Switch': 'Toggle',
    'CheckedTextView': 'Toggle',  # VINS merged checkboxes and radio buttons into this class
    'CheckBox': 'Toggle',
    'Checkbox': 'Toggle',         # same class, spelled two ways in the raw files
    'Remember': 'Toggle',         # the "remember me" checkbox on login screens
    'Multi_Tab': 'TabBar',
    'Toolbar': 'AppBar',
    'Bottom_Navigation': 'BottomNav',
    'Card': 'Card',
}
VINS_DROP = {
    'BackgroundImage',  # full-screen backdrop, not a component we render
    'UpperTaskBar',     # the phone's status bar (clock, battery), not part of the app
    'Drawer', 'Modal', 'PageIndicator', 'Spinner', 'Map',  # no renderer component for these
}
# Folder-name keywords -> VINS subset
SUBSETS = {'iphone': 'iphone', 'rico': 'rico', 'android': 'android_new',
           'uplabs': 'design_sites', 'wireframe': 'wireframes'}
USE = {'iphone': 'test', 'android_new': 'train'}  # everything else is skipped


def subset_of(path: Path) -> str | None:
    """VINS subset from the folder names. 'rico' is checked before 'android'."""
    parts = [p.lower() for p in path.parts]
    for key in ('iphone', 'rico', 'uplabs', 'wireframe', 'android'):
        if any(key in p for p in parts):
            return SUBSETS[key]
    return None


def read_voc(xml_path: Path) -> dict:
    """Parse one Pascal VOC file -> {filename, width, height, objects: [(name, [x1,y1,x2,y2])]}."""
    root = ET.parse(xml_path).getroot()
    size = root.find('size')
    objects = []
    for obj in root.iter('object'):
        box = obj.find('bndbox')
        coords = [float(box.find(k).text) for k in ('xmin', 'ymin', 'xmax', 'ymax')]
        objects.append((obj.find('name').text.strip(), coords))
    return {'filename': (root.findtext('filename') or xml_path.stem).strip(),
            'width': float(size.findtext('width')), 'height': float(size.findtext('height')),
            'objects': objects}


def check_classes(names) -> None:
    """Stop if VINS has a class we never decided about: map it or drop it on purpose."""
    unknown = sorted(set(names) - set(VINS_TO_MUDRIK) - VINS_DROP)
    if unknown:
        raise ValueError(f'Unmapped VINS classes {unknown}: add them to VINS_TO_MUDRIK or VINS_DROP')


def voc_to_yolo(ann: dict, image_size: tuple[int, int] | None = None, min_rel: float = 0.003):
    """YOLO lines for one screen plus counts. Uses the real image size when the XML size is wrong."""
    w, h = image_size or (ann['width'], ann['height'])
    lines, stats = [], Counter()
    for name, (x1, y1, x2, y2) in ann['objects']:
        cls = VINS_TO_MUDRIK.get(name)
        if cls is None:
            stats['dropped_class'] += 1
            continue
        x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
        bw, bh = (x2 - x1) / w, (y2 - y1) / h
        if bw < min_rel or bh < min_rel:
            stats['too_small'] += 1
            continue
        lines.append(f'{CLASS_NAMES.index(cls)} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {bw:.6f} {bh:.6f}')
        stats['kept'] += 1
    return lines, dict(stats)


def find_vins(vins_root: Path) -> pd.DataFrame:
    """One row per annotated screen: subset, xml path, image path (None if missing)."""
    rows = []
    for xml in Path(vins_root).rglob('*.xml'):
        if '__MACOSX' in xml.parts or xml.name.startswith('._'):
            continue  # macOS zip junk: '._name.xml' resource forks, not real annotations
        subset = subset_of(xml.relative_to(vins_root))
        stem = xml.stem
        images = [p for p in xml.parent.parent.rglob(f'{stem}.*')
                  if p.suffix.lower() in {'.jpg', '.jpeg', '.png'} and '__MACOSX' not in p.parts]
        rows.append({'subset': subset, 'xml': xml, 'image': images[0] if images else None, 'stem': stem})
    return pd.DataFrame(rows)


def export_vins(vins_root: Path, out_dir: Path, max_side: int = 960, val_share: float = 0.15,
                seed: int = 42) -> pd.DataFrame:
    """iPhone -> images/test, new Android -> images/train (+ val). Returns the manifest."""
    from PIL import Image

    screens = find_vins(vins_root)
    check_classes(n for x in screens['xml'] for n, _ in read_voc(x)['objects'])
    screens = screens[screens['subset'].isin(USE)].copy()
    android = sorted(screens.loc[screens['subset'] == 'android_new', 'stem'])
    random.Random(seed).shuffle(android)
    val = set(android[:int(len(android) * val_share)])
    rows, totals = [], Counter()
    for r in screens.itertuples():
        if r.image is None:
            totals['missing_image'] += 1
            continue
        split = 'test' if r.subset == 'iphone' else ('val' if r.stem in val else 'train')
        img = Image.open(r.image).convert('RGB')
        lines, stats = voc_to_yolo(read_voc(r.xml), img.size)
        totals.update(stats)
        img.thumbnail((max_side, max_side))
        sid = f'vins_{r.subset}_{r.stem}'
        img_out, lbl_out = out_dir / 'images' / split / f'{sid}.jpg', out_dir / 'labels' / split / f'{sid}.txt'
        img_out.parent.mkdir(parents=True, exist_ok=True)
        lbl_out.parent.mkdir(parents=True, exist_ok=True)
        img.save(img_out, quality=90)
        lbl_out.write_text('\n'.join(lines) + ('\n' if lines else ''), encoding='utf-8')
        rows.append({'app_id': '', 'screen_id': sid, 'image_path': img_out.relative_to(out_dir).as_posix(),
                     'annotation_path': lbl_out.relative_to(out_dir).as_posix(),
                     'source': f'vins_{r.subset}', 'split': split, 'n_boxes': len(lines)})
    print('export totals:', dict(totals))
    write_data_yaml(out_dir)
    manifest = pd.DataFrame(rows)
    manifest.to_csv(out_dir / 'manifest.csv', index=False)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description='VINS -> 12-class YOLO (iPhone = modern test set)')
    parser.add_argument('--vins-dir', type=Path, required=True, help='unzipped VINS "All Dataset" folder')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    manifest = export_vins(args.vins_dir, args.out)
    print(manifest.groupby(['source', 'split']).size().to_dict())
    print(validate_yolo(args.out)['summary'])


if __name__ == '__main__':
    main()
