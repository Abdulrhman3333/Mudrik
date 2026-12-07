"""M3 4.2: style clustering helpers used by ml/notebooks/style_clusters.ipynb (Colab, GPU for CLIP).

Pipeline: CLIP image embeddings of RICO screens -> PCA -> K-Means for k in a small range.
  - silhouette per k (primary metric), next to a random-assignment baseline
  - purity against Enrico design topics (validation that clusters mean something), next to random
  - theme tokens per cluster from the screens' palettes and detector labels
  - save_artifact writes models/style/clusters.npz + manifest.json (no pickle)
Everything here runs on plain numpy arrays, so it is unit-tested without CLIP or RICO.
"""
from __future__ import annotations

import hashlib
import json
import platform
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
import sklearn
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score

from ml import metrics

SEED = 42
THEME_DEFAULTS = {'radius': 12, 'font': 'default'}  # not inferable from screenshots; keep schema defaults


def fit_clusters(emb: np.ndarray, ks=range(6, 11), n_components=50, seed=SEED) -> dict:
    """PCA once, then K-Means per k. Returns the PCA, every model, and a silhouette table."""
    n_components = min(n_components, emb.shape[0] - 1, emb.shape[1])
    pca = PCA(n_components=n_components, random_state=seed).fit(emb)
    z = pca.transform(emb)
    rng = np.random.default_rng(seed)
    table, models = [], {}
    for k in ks:
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(z)
        random_labels = rng.integers(0, k, len(z))
        table.append({'k': k, 'silhouette': float(silhouette_score(z, km.labels_, random_state=seed)),
                      'silhouette_random': float(silhouette_score(z, random_labels, random_state=seed)),
                      'sizes': np.bincount(km.labels_, minlength=k).tolist()})
        models[k] = km
    return {'pca': pca, 'z': z, 'models': models, 'table': table}


def purity(cluster_labels, topics) -> float:
    """Share of screens whose topic is the most common topic in their cluster (only screens with a topic)."""
    pairs = [(c, t) for c, t in zip(cluster_labels, topics) if t is not None and t == t]
    if not pairs:
        return float('nan')
    return metrics.purity([c for c, _ in pairs], [t for _, t in pairs])


def random_purity(topics, k, repeats=50, seed=SEED) -> float:
    """Purity of random cluster labels with the same k: the floor real clusters must clearly beat."""
    rng = np.random.default_rng(seed)
    return float(np.mean([purity(rng.integers(0, k, len(topics)), topics) for _ in range(repeats)]))


def cluster_theme(palettes: list[dict], component_counts: list[dict], medoid: int, compact_above: float) -> dict:
    """spec.theme tokens for one cluster.

    palettes: palette() output per screen in the cluster; component_counts: detector/label counts per screen
    (keys are detector classes); medoid: index of the screen closest to the cluster centre (its colours are
    used, so the theme is a real colour combination, not an average of many); compact_above: number of
    components per screen above which the layout counts as compact (e.g. the global 66th percentile).
    """
    modes = Counter(p['mode'] for p in palettes)
    mode = modes.most_common(1)[0][0]
    med = palettes[medoid]
    if med['mode'] != mode:  # pick the closest screen that agrees with the majority mode
        med = next(p for p in palettes if p['mode'] == mode)
    primary = med['primary'] or next((p['primary'] for p in palettes if p['mode'] == mode and p['primary']), None)
    share = lambda cls: np.mean([c.get(cls, 0) > 0 for c in component_counts]) if component_counts else 0.0
    nav = 'bottom_tabs' if share('BottomNav') >= 0.3 else 'top_tabs' if share('TabBar') >= 0.3 else 'none'
    n = np.median([sum(c.values()) for c in component_counts]) if component_counts else 0
    return {'mode': mode, 'primary': primary or ('#416A51' if mode == 'light' else '#8DBE99'),
            'background': med['background'], 'nav': nav,
            'density': 'compact' if n > compact_above else 'comfortable', **THEME_DEFAULTS}


def medoid_index(z_cluster: np.ndarray, center: np.ndarray) -> int:
    return int(np.argmin(np.linalg.norm(z_cluster - center, axis=1)))


def save_artifact(out_dir, pca, km, clusters: list[dict], encoder: str, extra: dict) -> dict:
    """clusters: [{style_id, title, theme, size, example_ids}] in K-Means label order."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    np.savez(out_dir / 'clusters.npz', pca_mean=pca.mean_, pca_components=pca.components_, centers=km.cluster_centers_)
    digest = hashlib.sha256((out_dir / 'clusters.npz').read_bytes()).hexdigest()
    manifest = {
        'model_version': f'style-{date.today():%Y%m%d}-{digest[:8]}', 'encoder': encoder,
        'k': int(km.n_clusters), 'pca_components': int(pca.n_components_), 'clusters': clusters,
        'sha256': digest, 'python': platform.python_version(), 'sklearn': sklearn.__version__,
        'trained_or_pretrained': 'pretrained CLIP embeddings (not trained by us) + PCA and K-Means fitted by us',
        **extra,
    }
    (out_dir / 'manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return manifest
