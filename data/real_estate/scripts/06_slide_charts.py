"""R5.2: three slide charts (1600 x 900 PNG, Arabic labels) for the 9 Dec presentation.

Arabic text: matplotlib 3.11+ shapes Arabic itself (joined letters, right-to-left), and running
arabic_reshaper + python-bidi on top would reverse it again. Older matplotlib draws Arabic
unjoined and left-to-right, so there ar() applies arabic_reshaper and python-bidi. Check the
exported PNGs either way.
PNGs go to docs/slides/real_estate/ because data/**/*.png is ignored by Git.

Run from the repository root:  python data/real_estate/scripts/06_slide_charts.py
Needs: pip install arabic-reshaper python-bidi
"""
import json

import arabic_reshaper
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from bidi.algorithm import get_display
from matplotlib.collections import PatchCollection
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Polygon

from common import CLEAN, ROOT

OUT = ROOT.parents[1] / 'docs' / 'slides' / 'real_estate'
OUT.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, AQUA, YELLOW = '#257de0', '#f47230', '#00b894', '#f2a600'
INK, INK2, GRID = '#191919', '#666666', '#ececec'
plt.rcParams.update({'font.family': ['Dubai', 'Tahoma', 'DejaVu Sans'], 'font.size': 20,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': INK2,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.axisbelow': True})
SIZE, DPI = (16, 9), 100   # 1600 x 900 px


NATIVE_ARABIC = tuple(int(x) for x in matplotlib.__version__.split('.')[:2]) >= (3, 11)


def ar(s: str) -> str:
    """Arabic text ready for matplotlib on this version (see module docstring)."""
    return s if NATIVE_ARABIC else get_display(arabic_reshaper.reshape(s))


def title(fig, main, sub):
    fig.text(0.97, 0.94, ar(main), ha='right', va='top', fontsize=34, fontweight='bold', color=INK)
    fig.text(0.97, 0.865, ar(sub), ha='right', va='top', fontsize=20, color=INK2)


def source(fig, text):
    fig.text(0.97, 0.03, ar(text), ha='right', va='bottom', fontsize=14, color=INK2)


prices = pd.read_csv(CLEAN / 'district_prices.csv')
rents = pd.read_csv(CLEAN / 'rents.csv')
geo = json.loads((CLEAN / 'riyadh_districts.geojson').read_text(encoding='utf-8'))
summary = {}

# ---- 1. land price per m2 by district (map)
land = prices[prices['type'] == 'land'].dropna(subset=['district_id'])
w = land.groupby('district_id').apply(lambda g: np.average(g['ppm2_today'], weights=g['deeds']), include_groups=False)
w.index = w.index.astype('int64')
cmap = ListedColormap(['#84b9f3', '#519ced', '#257de0', '#1b64be', '#0f4a96', '#0e3d7e'])
bounds = [0, 1000, 2000, 3000, 4000, 6000, 20000]
norm = BoundaryNorm(bounds, cmap.N)
fig = plt.figure(figsize=SIZE, dpi=DPI)
ax = fig.add_axes([0.30, 0.06, 0.52, 0.78])
patches, colors, empty, centers = [], [], [], {}
for f in geo['features']:
    g = f['geometry']
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    did = int(f['properties']['district_id'])
    v = w.get(did, np.nan)
    for poly in polys:
        (patches if np.isfinite(v) else empty).append(Polygon(np.array(poly[0]), closed=True))
        if np.isfinite(v):
            colors.append(v)
    ring = np.array(polys[0][0])
    centers[did] = (ring[:, 0].mean(), ring[:, 1].mean(), f['properties']['name_ar'].replace('حي ', ''))
ax.add_collection(PatchCollection(empty, facecolor='#e4e4e4', edgecolor='white', linewidth=0.5))
pc = PatchCollection(patches, cmap=cmap, norm=norm, edgecolor='white', linewidth=0.5)
pc.set_array(np.array(colors))
ax.add_collection(pc)
ax.autoscale_view()
ax.set_aspect(1 / np.cos(np.radians(24.7)))
ax.axis('off')
top3 = w.sort_values(ascending=False).head(3)
for did in top3.index:
    x, y, name = centers[did]
    ax.annotate(ar(f'{name}: {w[did]:,.0f}'), (x, y), xytext=(x - 0.18, y + 0.06), fontsize=16, color=INK,
                ha='right', arrowprops={'arrowstyle': '-', 'color': INK2, 'lw': 1})
cax = fig.add_axes([0.13, 0.25, 0.018, 0.45])
cb = fig.colorbar(pc, cax=cax, spacing='uniform')
cb.set_ticks(bounds)
cb.set_ticklabels(['0', '1,000', '2,000', '3,000', '4,000', '6,000', '20,000'])
cb.ax.tick_params(labelsize=15)
cb.ax.yaxis.set_ticks_position('left')
fig.text(0.13, 0.73, ar('ريال للمتر'), ha='center', fontsize=16, color=INK2)
fig.text(0.13, 0.19, ar('رمادي: لا توجد صفقات أراضٍ'), ha='center', fontsize=14, color=INK2)
title(fig, f'سعر متر الأرض السكنية في الرياض من {w.min():,.0f} إلى {w.max():,.0f} ريال حسب الحي',
      f'متوسط موزون بعدد الصكوك، بريال اليوم. {len(w)} حيًا من {len(geo["features"])}')
source(fig, 'المصدر: الهيئة العامة للعقار، مؤشرات صفقات البيع 2024–2025؛ حدود الأحياء: العنوان الوطني')
fig.savefig(OUT / '01_land_price_map.png', dpi=DPI)
plt.close(fig)
summary['land_map'] = {'districts': int(len(w)), 'max': round(float(w.max()), -1), 'min': round(float(w.min()), -1),
                       'top3': {centers[d][2]: round(float(w[d]), -1) for d in top3.index}}

# ---- 2. villa and apartment price per m2 vs land, same district and quarter
p = prices[~prices['thin']].dropna(subset=['district_id']).pivot_table(
    index=['district_id', 'quarter'], columns='type', values='ppm2')
ratios = {'villa': (p['villa'] / p['land']).dropna(), 'apartment': (p['apartment'] / p['land']).dropna()}
label = {'villa': 'الفيلا', 'apartment': 'الشقة'}
fig = plt.figure(figsize=SIZE, dpi=DPI)
ax = fig.add_axes([0.08, 0.16, 0.62, 0.62])
ys = [1, 0]
for y, (k, c) in zip(ys, [('villa', ORANGE), ('apartment', AQUA)]):
    r = ratios[k]
    q1, med, q3 = r.quantile([0.25, 0.5, 0.75])
    ax.barh(y, med, 0.5, color=c)
    ax.plot([q1, q3], [y, y], color=INK, lw=2.5)
    for v in (q1, q3):
        ax.plot([v, v], [y - 0.08, y + 0.08], color=INK, lw=2.5)
    ax.text(q3 + 0.05, y, f'{med:.1f}×', va='center', fontsize=30, fontweight='bold', color=INK)
    summary[f'{k}_ratio'] = {'median': round(float(med), 2), 'q1': round(float(q1), 2), 'q3': round(float(q3), 2), 'n': int(len(r))}
ax.axvline(1, color=INK2, lw=1.5, ls=':')
ax.text(1.04, 1.45, ar('سعر متر الأرض'), ha='left', fontsize=16, color=INK2)
ax.set_xlim(0, 3)
ax.set_ylim(-0.6, 1.6)
ax.set_xticks([0, 0.5, 1, 1.5, 2, 2.5, 3], ['0', '0.5×', '1×', '1.5×', '2×', '2.5×', '3×'])
ax.grid(axis='x', color=GRID)
ax.yaxis.tick_right()
ax.set_yticks(ys, [ar(f'متر {label[k]} ÷ متر الأرض') for k in ['villa', 'apartment']], fontsize=24, color=INK)
ax.tick_params(axis='y', length=0, pad=20)
fig.text(0.08, 0.08, ar('الشريط = الوسيط، والخط الأسود = النصف الأوسط من الأحياء'), ha='left', fontsize=15, color=INK2)
title(fig, 'متر الفيلا أو الشقة يُباع بقرابة ضعف متر الأرض (1.7 و 1.8)',
      'نفس الحي ونفس الربع، خانات فيها 3 صكوك أو أكثر')
source(fig, 'المصدر: الهيئة العامة للعقار، مؤشرات صفقات البيع 2024–2025')
fig.savefig(OUT / '02_built_vs_land.png', dpi=DPI)
plt.close(fig)

# ---- 3. gross rental yield by type
r = rents[~rents['thin']].dropna(subset=['district_id', 'rent_ppm2'])
s = prices[~prices['thin']].dropna(subset=['district_id'])
y = r.merge(s[['district_id', 'type', 'quarter', 'ppm2']], on=['district_id', 'type', 'quarter'])
y['yield_pct'] = y['rent_ppm2'] / y['ppm2'] * 100
y = y[y['yield_pct'].between(0.5, 30)]
types = [('villa', 'فيلا', ORANGE), ('apartment', 'شقة', AQUA), ('duplex', 'دوبلكس', BLUE), ('floor', 'دور', YELLOW)]
fig = plt.figure(figsize=SIZE, dpi=DPI)
ax = fig.add_axes([0.08, 0.14, 0.84, 0.64])
summary['yield'] = {}
for i, (k, name, c) in enumerate(types):
    v = y.loc[y['type'] == k, 'yield_pct']
    q1, med, q3 = v.quantile([0.25, 0.5, 0.75])
    ax.bar(i, med, 0.55, color=c)
    ax.plot([i, i], [q1, q3], color=INK, lw=2.5)
    ax.text(i, q3 + 0.25, f'{med:.1f}%', ha='center', fontsize=30, fontweight='bold', color=INK)
    summary['yield'][k] = {'median': round(float(med), 1), 'q1': round(float(q1), 1), 'q3': round(float(q3), 1), 'n': int(len(v))}
ax.set_xticks(range(len(types)), [ar(t[1]) for t in types], fontsize=26, color=INK)
ax.set_ylim(0, 8)
ax.set_yticks([0, 2, 4, 6, 8], ['0%', '2%', '4%', '6%', '8%'])
ax.grid(axis='y', color=GRID)
ax.tick_params(axis='x', length=0, pad=12)
fig.text(0.08, 0.05, ar('العمود = الوسيط، والخط الأسود = النصف الأوسط من الأحياء'), ha='left', fontsize=15, color=INK2)
title(fig, 'العائد الإيجاري الإجمالي في الرياض بين 3% و 5% سنويًا',
      'إيجار المتر السنوي ÷ سعر بيع المتر، نفس الحي والنوع والربع')
source(fig, 'المصدر: الهيئة العامة للعقار، مؤشرات الإيجار ومؤشرات البيع 2025')
fig.savefig(OUT / '03_rental_yield.png', dpi=DPI)
plt.close(fig)

(OUT / 'numbers.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=1))
