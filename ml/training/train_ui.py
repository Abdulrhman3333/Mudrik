"""M3 4.1: train the UI component detector (YOLO) and score it on the RICO test and the modern test.

Training data: CLAY/RICO export with mined TabBar and SearchBar (prepare_ui, mine=True) plus the
VINS new-Android screens (prepare_modern, train/val). Test sets, scored separately:
  * RICO test: CLAY's app-disjoint test split, all 12 classes.
  * Modern test: VINS iPhone (never trained on). SearchBar is merged into TextInput there, because
    VINS labels a search field as EditText; SearchBar and ListItem are not scored on VINS.
Scoring uses ml.metrics.detection_metrics (mAP@0.5, recall per class) so both sets are measured
the same way. Weights + manifest go to models/ui_detector/ (weights are not committed to Git).
"""
from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path

from ml import metrics
from ml.training.prepare_ui import CLASS_NAMES

ARTIFACT = Path(__file__).resolve().parents[2] / 'models' / 'ui_detector'
MODERN_MERGE = {'SearchBar': 'TextInput'}


def write_merged_yaml(path: Path, train_dirs, val_dirs, test_dir) -> Path:
    """Ultralytics dataset file that trains on several exports at once (lists of image folders)."""
    lines = ['train:'] + [f'  - {Path(d).as_posix()}' for d in train_dirs]
    lines += ['val:'] + [f'  - {Path(d).as_posix()}' for d in val_dirs]
    lines += [f'test: {Path(test_dir).as_posix()}', 'names:'] + [f'  {i}: {n}' for i, n in enumerate(CLASS_NAMES)]
    Path(path).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return Path(path)


def yolo_to_xyxy(line: str, width: int, height: int):
    """One YOLO label line -> (class name, [x1, y1, x2, y2]) in pixels."""
    c, cx, cy, w, h = line.split()
    cx, cy, w, h = float(cx) * width, float(cy) * height, float(w) * width, float(h) * height
    return CLASS_NAMES[int(c)], [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]


def merge_label(name: str, merge: dict | None) -> str:
    return (merge or {}).get(name, name)


def load_ground_truth(images_dir: Path, labels_dir: Path, merge=None, limit=None):
    """{image_stem: [(class, xyxy)]} read from YOLO label files."""
    from PIL import Image

    gt, paths = {}, sorted(Path(images_dir).glob('*.jpg'))[:limit]
    for img in paths:
        w, h = Image.open(img).size
        lbl = Path(labels_dir) / f'{img.stem}.txt'
        rows = [yolo_to_xyxy(l, w, h) for l in lbl.read_text().splitlines() if l.strip()] if lbl.exists() else []
        gt[img.stem] = [(merge_label(c, merge), b) for c, b in rows]
    return gt, paths


def predict_all(model, paths, conf=0.05, merge=None, batch=32):
    """{image_stem: [(class, confidence, xyxy)]}. Low conf on purpose: mAP needs the full ranking."""
    preds = {}
    for i in range(0, len(paths), batch):
        chunk = paths[i:i + batch]
        for p, r in zip(chunk, model.predict([str(x) for x in chunk], conf=conf, verbose=False)):
            boxes = r.boxes
            preds[p.stem] = [(merge_label(r.names[int(c)], merge), float(s), [float(v) for v in xy])
                             for c, s, xy in zip(boxes.cls.tolist(), boxes.conf.tolist(), boxes.xyxy.tolist())]
    return preds


def evaluate(model, images_dir, labels_dir, merge=None, limit=None):
    gt, paths = load_ground_truth(images_dir, labels_dir, merge, limit)
    preds = predict_all(model, paths, merge=merge)
    classes = [c for c in CLASS_NAMES if c not in (merge or {})]
    out = metrics.detection_metrics(gt, preds, classes)
    out['images'] = len(paths)
    return out


def train(data_yaml, base='yolov8s.pt', epochs=30, imgsz=640, batch=32, project='runs', name='ui_detector', seed=42):
    from ultralytics import YOLO

    model = YOLO(base)
    model.train(data=str(data_yaml), epochs=epochs, imgsz=imgsz, batch=batch, project=project, name=name,
                seed=seed, patience=10, plots=True, exist_ok=True)
    return Path(project) / name / 'weights' / 'best.pt'


def save_artifact(best_pt: Path, results: dict, data_note: str, out_dir=ARTIFACT) -> dict:
    """Copy best.pt to models/ui_detector/weights.pt and write its manifest (checksum, versions, scores)."""
    import shutil

    import ultralytics

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(best_pt, out_dir / 'weights.pt')
    digest = hashlib.sha256((out_dir / 'weights.pt').read_bytes()).hexdigest()
    manifest = {
        'model_version': f'ui_detector-{digest[:8]}', 'classes': CLASS_NAMES, 'data': data_note,
        'results': results, 'sha256': digest, 'python': platform.python_version(),
        'ultralytics': ultralytics.__version__, 'trained_or_pretrained': 'fine-tuned from COCO-pretrained YOLOv8',
    }
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf-8')
    return manifest
