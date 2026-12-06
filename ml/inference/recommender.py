"""M3 4.6: starter feature recommender for clients who don't know what they want.

recommend(category, known_feature_ids, limit=5) -> [{catalog_id, score, reason}]

Three signals, all fitted from small CSV/JSON files in the repo (no pickle to trust):
  popularity  share of reference apps in the category that have the feature (the baseline)
  rules       association rules (Apriori): "apps with X usually have Y", confidence = P(Y | X)
  knn         Jaccard similarity between the client's features and each reference app / past project;
              a feature scores the summed similarity of the neighbours that have it
The served method and its Precision@5 come from models/recommender/manifest.json, written by
`python -m ml.training.train_recommender`. Suggestions are never added to the spec: the client ticks them.
Only catalog features the company offers (status != not_offered) in this category or 'shared' are suggested.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / 'data' / 'reference_apps.csv'
CATALOG = ROOT / 'data' / 'demo_company' / 'catalog.csv'
PAST = ROOT / 'data' / 'demo_company' / 'past_projects.json'
MANIFEST = ROOT / 'models' / 'recommender' / 'manifest.json'
METHODS = ('popularity', 'rules', 'knn', 'hybrid')


def load_reference(path=REFERENCE) -> list[dict]:
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r['features'] = set(json.loads(r['feature_ids']))
    return rows


def load_catalog(path=CATALOG) -> dict:
    with open(path, encoding='utf-8', newline='') as f:
        return {r['id']: r for r in csv.DictReader(f)}


def load_past(path=PAST) -> list[dict]:
    if not Path(path).exists():
        return []
    return [{'app_id': p['id'], 'name': p['title'], 'category': p['category'], 'features': set(p['features']),
             'source': 'past_project'} for p in json.loads(Path(path).read_text(encoding='utf-8'))]


def _label(app: dict) -> str:
    return f"this studio's past project '{app['name']}'" if app.get('source') == 'past_project' else app['name']


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


class Recommender:
    def __init__(self, apps: list[dict], catalog: dict, min_support=0.3, min_confidence=0.6, neighbours=5):
        self.catalog = catalog
        self.min_support, self.min_confidence, self.k = min_support, min_confidence, neighbours
        self.apps = defaultdict(list)
        for a in apps:
            self.apps[a['category']].append(a)
        self.popularity, self.rules = {}, {}
        for cat, group in self.apps.items():
            ref = [a for a in group if a.get('source') != 'past_project'] or group
            counts = Counter(f for a in ref for f in a['features'])
            self.popularity[cat] = {f: c / len(ref) for f, c in counts.items()}
            self.rules[cat] = self._apriori([a['features'] for a in ref])

    def _apriori(self, baskets: list[set]) -> list[tuple]:
        """Rules X -> y with |X| <= 2. Small data, so plain counting is enough (same output as mlxtend)."""
        n = len(baskets)
        if n == 0:
            return []
        support = lambda items: sum(items <= b for b in baskets) / n
        frequent = [f for f, c in Counter(f for b in baskets for f in b).items() if c / n >= self.min_support]
        rules = []
        for size in (1, 2):
            for lhs in combinations(sorted(frequent), size):
                lhs = frozenset(lhs)
                s_lhs = support(lhs)
                if s_lhs < self.min_support:
                    continue
                for y in frequent:
                    if y in lhs:
                        continue
                    s_both = support(lhs | {y})
                    conf = s_both / s_lhs
                    if s_both >= self.min_support and conf >= self.min_confidence:
                        rules.append((lhs, y, conf, s_both))
        return rules

    def candidates(self, category: str, known: set) -> list[str]:
        return [i for i, r in self.catalog.items()
                if r['category'] in (category, 'shared') and r['status'] != 'not_offered' and i not in known]

    def scores(self, method: str, category: str, known: set) -> dict:
        """feature -> (score, reason)."""
        cands = self.candidates(category, known)
        name = lambda i: self.catalog[i]['name']
        pop = self.popularity.get(category, {})
        out = {}
        if method in ('popularity', 'hybrid'):
            for f in cands:
                if pop.get(f, 0) > 0:
                    out[f] = (pop[f], f"{pop[f]:.0%} of reference {category} apps have it")
        if method == 'popularity':
            return out
        rule_part, knn_part = {}, {}
        for lhs, y, conf, _ in self.rules.get(category, []):
            if y in cands and lhs <= known and conf > rule_part.get(y, (0,))[0]:
                rule_part[y] = (conf, f"Apps with {' and '.join(name(i) for i in sorted(lhs))} usually have it ({conf:.0%})")
        sims = sorted(((jaccard(known, a['features']), a) for a in self.apps.get(category, [])), key=lambda t: -t[0])
        sims = [(s, a) for s, a in sims[:self.k] if s > 0]
        total = sum(s for s, _ in sims) or 1.0
        for f in cands:
            having = [a for s, a in sims if f in a['features']]
            if having:
                score = sum(s for s, a in sims if f in a['features']) / total
                knn_part[f] = (score, 'Similar apps have it: ' + ', '.join(_label(a) for a in having[:2]))
        if method == 'rules':
            return rule_part
        if method == 'knn':
            return knn_part
        # hybrid: average of the three signals; the reason comes from the strongest one
        for f in set(out) | set(rule_part) | set(knn_part):
            parts = [d.get(f, (0.0, '')) for d in (out, rule_part, knn_part)]
            best_reason = max(parts, key=lambda p: p[0])[1]
            out[f] = (sum(p[0] for p in parts) / 3, best_reason)
        return out

    def recommend(self, category: str, known_feature_ids, limit: int = 5, method: str = 'hybrid') -> list[dict]:
        if method not in METHODS:
            raise ValueError(f'method must be one of {METHODS}')
        known = set(known_feature_ids)
        scored = self.scores(method, category, known)
        if len(scored) < limit:  # rules or kNN can be silent (e.g. nothing known yet): fill with popularity, ranked after
            factor = 0.001 if scored else 1.0
            for f, (v, r) in self.scores('popularity', category, known).items():
                scored.setdefault(f, (v * factor, r))
        ranked = sorted(scored.items(), key=lambda kv: (-kv[1][0], kv[0]))[:limit]
        return [{'catalog_id': f, 'score': round(float(s), 4), 'reason': r} for f, (s, r) in ranked]


@lru_cache(maxsize=1)
def _served():
    if not MANIFEST.exists():
        raise FileNotFoundError(f'No recommender manifest at {MANIFEST}. Run: python -m ml.training.train_recommender')
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    apps = load_reference() + load_past()  # serving uses every reference app and the company's own projects
    return Recommender(apps, load_catalog(), **manifest['params']), manifest


def recommend(category: str, known_feature_ids: list[str], limit: int = 5) -> list[dict]:
    """Ranked suggestions with one plain reason each. Not part of the committed scope until accepted."""
    if limit < 1:
        raise ValueError('limit must be at least 1')
    model, manifest = _served()
    if category not in model.apps:
        raise ValueError(f'unknown category {category!r}; known: {sorted(model.apps)}')
    return model.recommend(category, known_feature_ids, limit, method=manifest['method'])
