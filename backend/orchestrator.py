"""3.1 (dispatch), 3.3/3.4 (paths), 5.1 (slots, TODO M1).

The orchestrator is plain code: it decides the route and every state change. Services (LLM,
patcher, rules, models) only return candidates; nothing is committed until it validates.
Unimplemented paths answer with an explicit route instead of pretending to work.
"""
from __future__ import annotations

from backend.api_models import MessageView
from backend.repository import Repository, VersionConflict
from backend.schemas import MessageIn
from backend.state_machine import LOCKED, State


def view(repo: Repository, sid: str, reply: str, route: str) -> MessageView:
    session = repo.get(sid)
    latest = session['versions'][-1] if session['versions'] else None
    return MessageView(id=sid, state=session['state'].value, spec=latest['spec'] if latest else None,
                       version=latest['version'] if latest else None, mode=session['mode'],
                       reply=reply, route=route)


def handle_message(repo: Repository, sid: str, message: MessageIn) -> MessageView:
    session = repo.get(sid)
    state: State = session['state']
    if state in LOCKED:
        raise VersionConflict(f'Session is {state.value}; it cannot be edited until the company responds')
    repo.add_message(sid, 'client', message.text, message.selected_component_id)

    if state in (State.INTAKE, State.CLARIFYING):
        return _intake(repo, sid, message)
    if state == State.EDITING:
        if message.selected_component_id:
            return _component_edit(repo, sid, message)
        # TODO(M4 5.3): route_change + diff guard decide patch / impact / diagnosis / answer.
        return _reply(repo, sid, 'Only edits to a selected component are supported for now. Tap a '
                      'component in edit mode, then describe the change.', 'unrouted')
    return _reply(repo, sid, f'Messages are not handled in the {state.value} state yet.', 'unrouted')


def _intake(repo: Repository, sid: str, message: MessageIn) -> MessageView:
    # TODO(3.3): build the first spec from the conversation.
    return _reply(repo, sid, 'Chat-to-spec is not implemented yet.', 'not_configured')


def _component_edit(repo: Repository, sid: str, message: MessageIn) -> MessageView:
    # TODO(3.4): LLM writes a JSON Patch for the selected component, apply_edit validates it.
    return _reply(repo, sid, 'Component edits are not implemented yet.', 'not_configured')


def _reply(repo: Repository, sid: str, text: str, route: str) -> MessageView:
    repo.add_message(sid, 'assistant', text, route=route)
    return view(repo, sid, text, route)
