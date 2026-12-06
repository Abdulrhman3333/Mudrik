"""M3 4.2: style_directions(image_path=None) -> 3 x {style_id, title, theme}.

Powers "I don't like it": Mudrik shows three visual directions the client can pick from.
Artifact (written by ml/notebooks/style_clusters.ipynb on Colab):
  models/style/clusters.npz    PCA mean + components and K-Means centres (plain arrays, no pickle)
  models/style/manifest.json   one entry per cluster: style_id, title, theme tokens, size; sha256 of the npz
Without an image: the three most different clusters, starting from the biggest.
With an image: the screenshot is embedded with the same encoder (CLIP), its own cluster is skipped, and
the three directions are the most different from it. A missing artifact raises a clear error.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

ARTIFACT = Path(__file__).resolve().parents[2] / 'models' / 'style'


@lru_cache(maxsize=1)
def _load(artifact_dir: str = str(ARTIFACT)):
    folder = Path(artifact_dir)
    arrays, manifest_path = folder / 'clusters.npz', folder / 'manifest.json'
    if not arrays.exists() or not manifest_path.exists():
        raise FileNotFoundError(f'No style clusters in {folder}: run ml/notebooks/style_clusters.ipynb on Colab, '
                                'then copy clusters.npz and manifest.json into models/style/')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if hashlib.sha256(arrays.read_bytes()).hexdigest() != manifest['sha256']:
        raise ValueError('style clusters file does not match its manifest checksum')
    with np.load(arrays, allow_pickle=False) as z:
        data = {k: z[k] for k in ('pca_mean', 'pca_components', 'centers')}
    if len(manifest['clusters']) != len(data['centers']):
        raise ValueError('manifest and clusters.npz disagree on the number of clusters')
    return data, manifest


def farthest_first(centers: np.ndarray, start: int, n: int, skip: set[int] = frozenset()) -> list[int]:
    """Greedy: each next pick is the cluster farthest from everything picked so far (start included)."""
    chosen, pool = [start], [i for i in range(len(centers)) if i != start and i not in skip]
    while pool and len(chosen) < n + (1 if start in skip else 0):
        d = [min(np.linalg.norm(centers[i] - centers[j]) for j in chosen) for i in pool]
        chosen.append(pool.pop(int(np.argmax(d))))
    return [i for i in chosen if i not in skip][:n]


def embed_image(image_path: str, encoder: str) -> np.ndarray:
    """Same encoder as training (CLIP image tower, L2-normalised). Heavy import only when used."""
    if not Path(image_path).exists():
        raise FileNotFoundError(image_path)
    try:
        import torch
        from PIL import Image
        from transformers import CLIPModel, CLIPProcessor
    except ImportError as e:
        raise ImportError('style_directions(image_path) needs torch and transformers (ml/requirements-gpu.txt)') from e
    model, proc = CLIPModel.from_pretrained(encoder).eval(), CLIPProcessor.from_pretrained(encoder)
    with torch.no_grad():
        v = model.get_image_features(**proc(images=Image.open(image_path).convert('RGB'), return_tensors='pt'))
    v = v[0].numpy()
    return v / np.linalg.norm(v)


def nearest_cluster(vec: np.ndarray, data: dict) -> int:
    z = (vec - data['pca_mean']) @ data['pca_components'].T
    return int(np.argmin(np.linalg.norm(data['centers'] - z, axis=1)))


def style_directions(image_path: str | None = None, artifact_dir: str = str(ARTIFACT)) -> list[dict]:
    """Three directions with style ID, title and theme tokens (spec.theme keys)."""
    data, manifest = _load(artifact_dir)
    clusters, centers = manifest['clusters'], data['centers']
    if image_path is None:
        biggest = int(np.argmax([c['size'] for c in clusters]))
        picks = farthest_first(centers, biggest, 3)
    else:
        current = nearest_cluster(embed_image(image_path, manifest['encoder']), data)
        picks = farthest_first(centers, current, 3, skip={current})
    return [{'style_id': clusters[i]['style_id'], 'title': clusters[i]['title'], 'theme': dict(clusters[i]['theme'])}
            for i in picks]
