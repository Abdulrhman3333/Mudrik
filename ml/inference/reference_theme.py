"""5.5. Aggregate observed screenshot colors and detector labels into frozen theme tokens."""
from collections import Counter

from PIL import Image

from ml.inference.palette import palette
from ml.inference.ui_detector import detect


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def _brightness(color):
    r, g, b = _rgb(color)
    return (0.2126*r + 0.7152*g + 0.0722*b) / 255


def _palette(path):
    try:
        return palette(path), 'palette adapter'
    except NotImplementedError:
        # Real pixel measurements while the phase 4 clustering adapter is pending.
        with Image.open(path) as im:
            im.thumbnail((160, 160))
            quantized = im.convert('RGB').quantize(colors=5).convert('RGB')
        colors = Counter(quantized.getdata()).most_common()
        total = sum(count for _, count in colors)
        return {'colors': ['#%02X%02X%02X' % rgb for rgb, _ in colors],
                'shares': [count / total for _, count in colors]}, 'pixel quantization'


def infer_theme(image_paths: list[str]) -> dict:
    if not 1 <= len(image_paths) <= 3:
        raise ValueError('Choose one to three screenshots.')
    backgrounds, accents, labels = Counter(), Counter(), Counter()
    detections, warnings = [], []
    for index, path in enumerate(image_paths, 1):
        colors, method = _palette(path)
        weighted = sorted(zip(colors['shares'], colors['colors'], strict=True), reverse=True)
        backgrounds[weighted[0][1]] += 1
        for share, color in weighted[1:]:
            if max(_rgb(color)) - min(_rgb(color)) >= 32:
                accents[color] += share
        try:
            boxes = detect(path)
        except (FileNotFoundError, ImportError):
            boxes = None
            if not warnings:
                warnings.append('UI detector unavailable. Only the measured screenshot colors can be applied.')
        detections.append(dict(image=index, components=boxes, palette=colors['colors'], palette_source=method))
        labels.update(b['label'] for b in boxes or [])
    dark_votes = sum(n for c, n in backgrounds.items() if _brightness(c) < 0.5)
    dark = dark_votes > len(image_paths) / 2
    background = next(c for c, _ in backgrounds.most_common() if (_brightness(c) < 0.5) == dark)
    theme = {'background': background, 'mode': 'dark' if _brightness(background) < 0.5 else 'light'}
    if accents:
        theme['primary'] = accents.most_common(1)[0][0]
    layout = None
    if not warnings:
        if labels['BottomNav'] or labels['TabBar']:
            theme['nav'] = 'bottom_tabs' if labels['BottomNav'] >= labels['TabBar'] else 'top_tabs'
        if labels['Card'] or labels['ListItem']:
            layout = 'cards' if labels['Card'] >= labels['ListItem'] else 'list'
            theme['radius'] = 16 if layout == 'cards' else 4
        if labels:
            theme['density'] = 'compact' if sum(labels.values()) >= 12 * len(image_paths) else 'comfortable'
    return dict(detections=detections, theme=theme, layout=layout, warnings=warnings)
