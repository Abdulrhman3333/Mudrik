"""M3 4.2: palette(image_path, k=5) -> {colors, shares, mode, background, primary}.

K-Means (k=5, seed 42) on the pixels of a downsized screenshot gives the main colours and how much
of the screen each one covers. The biggest colour is taken as the background; its brightness decides
light or dark mode. The primary (brand) colour is the most saturated colour that covers at least 2%
of the screen; a fully grey screen has no primary (None), so the caller keeps its current one.
No trained artifact: K-Means is fitted per image.
"""
from __future__ import annotations

import colorsys
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

DARK_BELOW = 0.2       # relative luminance of the background; mid grey #777 is about 0.18
MIN_PRIMARY_SHARE = 0.02
MIN_SATURATION = 0.25


def to_hex(rgb) -> str:
    r, g, b = (int(round(v)) for v in rgb)
    return f'#{r:02X}{g:02X}{b:02X}'


def luminance(rgb) -> float:
    """WCAG relative luminance, 0 (black) to 1 (white)."""
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def saturation(rgb) -> float:
    """HSV saturation, 0 for near-black (value below 0.25) so dark greys never win as 'vivid'."""
    _, s, v = colorsys.rgb_to_hsv(*(np.asarray(rgb, float) / 255))
    return float(s) if v >= 0.25 else 0.0


def load_pixels(image_path: str, size=(200, 400)) -> np.ndarray:
    if not Path(image_path).exists():
        raise FileNotFoundError(image_path)
    img = Image.open(image_path).convert('RGB').resize(size, Image.NEAREST)  # no blended edge colours
    return np.asarray(img).reshape(-1, 3).astype(float)


def palette(image_path: str, k: int = 5) -> dict:
    """Main colours (hex, biggest first), their screen shares, light/dark mode, background and primary."""
    px = load_pixels(image_path)
    k = max(1, min(k, len(np.unique(px, axis=0))))  # a flat image has fewer than k colours
    km = KMeans(n_clusters=k, n_init=5, random_state=42).fit(px)
    share = np.bincount(km.labels_, minlength=k) / len(px)
    order = share.argsort()[::-1]
    centers, share = km.cluster_centers_[order], share[order]
    background = centers[0]
    vivid = [(saturation(c), c) for c, s in zip(centers[1:], share[1:])
             if s >= MIN_PRIMARY_SHARE and saturation(c) >= MIN_SATURATION]
    primary = max(vivid, key=lambda t: t[0])[1] if vivid else None
    return {
        'colors': [to_hex(c) for c in centers],
        'shares': [round(float(s), 4) for s in share],
        'mode': 'dark' if luminance(background) < DARK_BELOW else 'light',
        'background': to_hex(background),
        'primary': None if primary is None else to_hex(primary),
    }
