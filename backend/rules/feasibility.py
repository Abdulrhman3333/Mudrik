"""Feasibility comes from the studio's catalog. Keep the evidence with the decision."""


def check_feasibility(feature_ids: list[str], catalog: list[dict], platforms=()) -> list[dict]:
    by_id = {r['id']: r for r in catalog}
    result = []
    for cid in feature_ids:
        row = by_id.get(cid)
        if row is None:
            status, source, reason = 'unknown', None, 'No matching catalog row; company review required.'
        else:
            status, source, reason = row['status'], f"catalog:{cid}", row.get('notes', '')
            unsupported = sorted(set(platforms) - set(row['platforms'])) if platforms else []
            if unsupported and status != 'not_offered':
                status, reason = 'not_offered', f"Unavailable on {', '.join(unsupported)}."
        result.append({'feature_id': cid, 'status': status, 'source': source, 'reason': reason})
    return result
