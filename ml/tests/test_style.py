"""4.2: palette extraction on drawn mock screens, and the style-cluster artifact round trip."""
import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from backend.schemas import Theme
from ml.inference import palette as pal
from ml.inference import style
from ml.training import style_clusters as sc


def mock_screen(path, bg, accent, text=(40, 40, 40)):
    """A phone-shaped screen: background, an accent app bar and button, grey text lines."""
    img = Image.new('RGB', (360, 720), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 360, 70], fill=accent)
    d.rectangle([40, 600, 320, 660], fill=accent)
    for y in range(120, 520, 40):
        d.rectangle([30, y, 300, y + 10], fill=text)
    img.save(path)
    return path


def test_light_screen(tmp_path):
    r = pal.palette(str(mock_screen(tmp_path / 'a.png', (246, 246, 242), (65, 106, 81))))
    assert r['mode'] == 'light' and r['background'] == '#F6F6F2' and r['primary'] == '#416A51'
    assert len(r['colors']) == len(r['shares']) and abs(sum(r['shares']) - 1) < 1e-3
    assert r['shares'] == sorted(r['shares'], reverse=True)


def test_dark_screen_and_grey_screen(tmp_path):
    dark = pal.palette(str(mock_screen(tmp_path / 'b.png', (18, 18, 20), (201, 162, 77), text=(220, 220, 220))))
    assert dark['mode'] == 'dark' and dark['primary'] == '#C9A24D'
    grey = pal.palette(str(mock_screen(tmp_path / 'c.png', (255, 255, 255), (120, 120, 120))))
    assert grey['primary'] is None  # nothing vivid: the caller keeps its own primary


def test_flat_image_and_missing_file(tmp_path):
    p = tmp_path / 'flat.png'
    Image.new('RGB', (50, 50), (0, 0, 0)).save(p)
    r = pal.palette(str(p))
    assert r['colors'] == ['#000000'] and r['mode'] == 'dark'
    with pytest.raises(FileNotFoundError):
        pal.palette(str(tmp_path / 'nope.png'))


def test_purity_and_random_floor():
    topics = ['food'] * 50 + ['maps'] * 50
    assert sc.purity([0] * 50 + [1] * 50, topics) == 1.0
    assert sc.random_purity(topics, k=2) < 0.6
    assert np.isnan(sc.purity([0, 1], [None, None]))


def test_cluster_theme_is_valid_spec_theme():
    pals = [{'mode': 'dark', 'primary': '#C9A24D', 'background': '#121214'},
            {'mode': 'dark', 'primary': None, 'background': '#101010'},
            {'mode': 'light', 'primary': '#416A51', 'background': '#FFFFFF'}]
    counts = [{'BottomNav': 1, 'Button': 9}, {'BottomNav': 1, 'Text': 30}, {'Text': 4}]
    theme = sc.cluster_theme(pals, counts, medoid=2, compact_above=8)
    Theme(**theme)  # raises if a key or value does not fit the schema
    assert theme['mode'] == 'dark' and theme['primary'] == '#C9A24D' and theme['nav'] == 'bottom_tabs'
    assert theme['density'] == 'compact'


def test_fit_save_load_and_three_directions(tmp_path):
    rng = np.random.default_rng(0)
    blobs = np.vstack([rng.normal(c, 0.05, (40, 16)) for c in np.eye(16)[:6] * 3])
    fit = sc.fit_clusters(blobs, ks=[6], n_components=8)
    row = fit['table'][0]
    assert row['silhouette'] > row['silhouette_random']
    km = fit['models'][6]
    clusters = [{'style_id': f's{i}', 'title': f'Style {i}', 'size': int(n),
                 'theme': {'mode': 'light', 'primary': '#416A51', 'background': '#FFFFFF', 'nav': 'none',
                           'density': 'comfortable', 'radius': 12, 'font': 'default'}, 'example_ids': []}
                for i, n in enumerate(np.bincount(km.labels_))]
    sc.save_artifact(tmp_path, fit['pca'], km, clusters, encoder='test', extra={})
    style._load.cache_clear()
    out = style.style_directions(artifact_dir=str(tmp_path))
    assert len(out) == 3 and len({d['style_id'] for d in out}) == 3
    for d in out:
        Theme(**d['theme'])
    data, _ = style._load(str(tmp_path))
    z0 = fit['pca'].transform(blobs[:1])[0]
    current = int(np.argmin(np.linalg.norm(data['centers'] - z0, axis=1)))
    assert style.nearest_cluster(blobs[0], data) == current
    assert current not in style.farthest_first(data['centers'], current, 3, skip={current})
    # tampered file
    m = json.loads((tmp_path / 'manifest.json').read_text())
    m['sha256'] = '0' * 64
    (tmp_path / 'manifest.json').write_text(json.dumps(m))
    style._load.cache_clear()
    with pytest.raises(ValueError, match='checksum'):
        style.style_directions(artifact_dir=str(tmp_path))
    style._load.cache_clear()
    with pytest.raises(FileNotFoundError, match='style_clusters.ipynb'):
        style.style_directions(artifact_dir=str(tmp_path / 'none'))
    style._load.cache_clear()
