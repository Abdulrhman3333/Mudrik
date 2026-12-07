"""The catalog is a directed graph from a feature to its prerequisites."""
from functools import lru_cache

import networkx as nx


@lru_cache(maxsize=8)
def _graph(rows: tuple) -> nx.DiGraph:
    graph = nx.DiGraph()
    graph.add_nodes_from(cid for cid, _ in rows)
    if len(graph) != len(rows):
        raise ValueError('Duplicate catalog ID')
    for cid, requires in rows:
        for dep in requires:
            if dep not in graph:
                raise ValueError(f'{cid} requires unknown catalog ID {dep}')
            graph.add_edge(cid, dep)
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError(f'Catalog dependency cycle: {nx.find_cycle(graph)}')
    return nx.freeze(graph)


def with_dependencies(feature_ids: list[str], catalog: list[dict]) -> list[str]:
    """Stable dependency-first order, including isolated and explicitly requested nodes."""
    graph = _graph(tuple((r['id'], tuple(r['requires'])) for r in catalog))
    ordered = {}
    for cid in feature_ids:
        if cid not in graph:
            raise ValueError(f'Unknown catalog ID {cid}')
        ordered.update(dict.fromkeys(nx.dfs_postorder_nodes(graph, cid)))
    return list(ordered)
