"""M3 4.1: detect(image_path) -> [{label, confidence, bbox_xyxy}] in original image pixels.

Loads models/ui_detector/weights.pt once, after checking its sha256 against manifest.json. A
missing artifact raises a clear error; predictions are never invented. Train it with
ml/notebooks/ui_detector.ipynb (Colab GPU), then put weights.pt + manifest.json in models/ui_detector/.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTIFACT = ROOT / 'models' / 'ui_detector'


@lru_cache(maxsize=1)
def _load(artifact_dir: str = str(ARTIFACT)):
    folder = Path(artifact_dir)
    weights, manifest_path = folder / 'weights.pt', folder / 'manifest.json'
    if folder == ARTIFACT and not weights.exists():
        weights = ROOT / 'mudrik_data' / 'models' / 'ui_detector' / 'weights.pt'
    if not weights.exists() or not manifest_path.exists():
        raise FileNotFoundError(f'No UI detector in {folder}: download weights.pt and manifest.json '
                                'from the shared Drive (mudrik_data/models/ui_detector/)')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if hashlib.sha256(weights.read_bytes()).hexdigest() != manifest['sha256']:
        raise ValueError('UI detector weights do not match their manifest checksum')
    from ultralytics import YOLO
    return YOLO(str(weights)), manifest


def to_boxes(names: dict, cls, conf, xyxy, min_conf: float) -> list[dict]:
    """Plain dicts from model outputs, highest confidence first."""
    out = [{'label': names[int(c)], 'confidence': float(s), 'bbox_xyxy': [round(float(v), 1) for v in b]}
           for c, s, b in zip(cls, conf, xyxy) if float(s) >= min_conf]
    return sorted(out, key=lambda d: -d['confidence'])


def detect(image_path: str, min_conf: float = 0.25, artifact_dir: str = str(ARTIFACT)) -> list[dict]:
    """Detected UI components with label, confidence (0..1) and [x1, y1, x2, y2] pixel box."""
    if not Path(image_path).exists():
        raise FileNotFoundError(image_path)
    model, _ = _load(artifact_dir)
    r = model.predict(str(image_path), conf=min_conf, verbose=False)[0]
    return to_boxes(r.names, r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist(), min_conf)
