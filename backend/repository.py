"""M1 · 3.1. In-memory fixture only. Replace with Postgres and transactions.
Every version is append-only; restore copies old content into a new version.
"""
from copy import deepcopy
from pathlib import Path
from uuid import uuid4
import json
from backend.schemas import AppSpec
from backend.state_machine import State
ROOT = Path(__file__).resolve().parents[1]
class FixtureRepository:
    def __init__(self): self.sessions = {}
    def create(self):
        spec=AppSpec.model_validate(json.loads((ROOT/'contracts/example_spec.json').read_text()))
        sid=str(uuid4())
        self.sessions[sid]={'id':sid,'state':State.INTAKE,'versions':[spec],'messages':[]}
        return self.get(sid)
    def get(self,sid): return deepcopy(self.sessions[sid])
    # TODO(M1 3.1): add atomic state changes, append-version and message storage methods.
    # TODO(M1 6.2): company ownership must be enforced server-side.
