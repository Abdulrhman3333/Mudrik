"""M2 7.1: load frozen gold scenarios and replay through real API, record time and metrics."""
import json
from pathlib import Path
if __name__=='__main__':
    rows=json.loads((Path(__file__).resolve().parents[1]/'data/gold_scenarios.json').read_text())
    if len(rows)!=40: raise SystemExit('Gold scenarios not ready: expected 40')
    raise NotImplementedError('M2: implement task 7.1 replay against live API')
