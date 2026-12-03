"""M1 · 3.1. Starter transition table; review before production integration."""
from enum import Enum
class State(str, Enum):
    INTAKE='intake'; CLARIFYING='clarifying'; GENERATING='generating'
    EDITING='editing'; IMPACT='impact_confirm'; DIAGNOSING='diagnosing'
    READY='ready'; SUBMITTED='submitted'; IN_REVIEW='in_review'
    APPROVED='approved'; CHANGES='changes_requested'; DECLINED='declined'; WITHDRAWN='withdrawn'

ALLOWED = {
    State.INTAKE: {State.CLARIFYING, State.GENERATING},
    State.CLARIFYING: {State.GENERATING}, State.GENERATING: {State.EDITING},
    State.EDITING: {State.IMPACT,State.DIAGNOSING,State.READY},
    State.IMPACT: {State.EDITING}, State.DIAGNOSING: {State.EDITING},
    State.READY: {State.SUBMITTED,State.EDITING},
    State.SUBMITTED: {State.IN_REVIEW,State.WITHDRAWN},
    State.IN_REVIEW: {State.APPROVED,State.CHANGES,State.DECLINED},
    State.CHANGES: {State.EDITING}, State.WITHDRAWN: {State.EDITING},
}
LOCKED = {State.SUBMITTED,State.IN_REVIEW,State.APPROVED,State.DECLINED}
def move(current: State, target: State) -> State:
    if target not in ALLOWED.get(current,set()):
        raise ValueError(f'{current.value} cannot move to {target.value}')
    return target
