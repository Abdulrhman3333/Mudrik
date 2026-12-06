"""M3 4.3: predict_requirement(text) -> {label, confidence, model_version, ask_question}.

Labels: functional, non_functional, visual, constraint. Loads models/req_clf/model.joblib once, after
checking its sha256 against manifest.json (joblib can run code, so only our own checked artifact is
loaded). A missing artifact raises a clear error: train it with `python -m ml.training.train_requirements`.
Never returns invented outputs.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[2] / 'models' / 'req_clf'


@lru_cache(maxsize=1)
def _load(artifact_dir: str = str(ARTIFACT)):
    import joblib

    folder = Path(artifact_dir)
    model_path, manifest_path = folder / 'model.joblib', folder / 'manifest.json'
    if not model_path.exists() or not manifest_path.exists():
        raise FileNotFoundError(f'No requirement classifier in {folder}. Run: python -m ml.training.train_requirements')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if hashlib.sha256(model_path.read_bytes()).hexdigest() != manifest['sha256']:
        raise ValueError('requirement classifier file does not match its manifest checksum; retrain it')
    return joblib.load(model_path), manifest


def predict_requirement(text: str, artifact_dir: str = str(ARTIFACT)) -> dict:
    """Label one requirement sentence. ask_question is True when confidence is below the threshold."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError('text must be a non-empty string')
    model, manifest = _load(artifact_dir)
    proba = model.predict_proba([text])[0]
    i = int(proba.argmax())
    confidence = float(proba[i])
    return {'label': str(model.classes_[i]), 'confidence': confidence,
            'model_version': manifest['model_version'], 'ask_question': confidence < manifest['threshold']}
