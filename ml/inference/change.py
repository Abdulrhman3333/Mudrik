"""M4 4.4: predict_change(text) -> {label, confidence, model_version, ask_question}.

Loads models/change_clf/model.joblib once, after checking its sha256 against manifest.json
(joblib can run code, so only our own checked artifact is loaded). A missing artifact raises a
clear error: train it with `python -m ml.training.train_change`. Never returns invented outputs.
"""
from __future__ import annotations

import os
import hashlib
import json
from functools import lru_cache
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[2] / 'models' / 'change_clf'


@lru_cache(maxsize=1)
def _load(artifact_dir: str = str(ARTIFACT)):
    import joblib

    folder = Path(artifact_dir)
    model_path, manifest_path = folder / 'model.joblib', folder / 'manifest.json'
    if not model_path.exists() or not manifest_path.exists():
        raise FileNotFoundError(f'No change classifier in {folder}. Run: python -m ml.training.train_change')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if hashlib.sha256(model_path.read_bytes()).hexdigest() != manifest['sha256']:
        raise ValueError('change classifier file does not match its manifest checksum; retrain it')
    return joblib.load(model_path), manifest


def predict_change(text: str, artifact_dir: str = str(ARTIFACT)) -> dict:
    """Label one client message. ask_question is True when confidence is below the threshold."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError('text must be a non-empty string')
    if artifact_dir == str(ARTIFACT):
        artifact_dir = os.getenv('MUDRIK_CHANGE_MODEL_DIR', artifact_dir)
    model, manifest = _load(artifact_dir)
    proba = model.predict_proba([text])[0]
    i = int(proba.argmax())
    confidence = float(proba[i])
    return {'label': str(model.classes_[i]), 'confidence': confidence,
            'model_version': manifest['model_version'], 'ask_question': confidence < manifest['threshold']}
