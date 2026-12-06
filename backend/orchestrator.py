"""3.1 (dispatch), 3.3/3.4 (paths), 5.1 (slots, TODO M1).

The orchestrator is plain code: it decides the route and every state change. Services (LLM,
patcher, rules, models) only return candidates; nothing is committed until it validates.
Unimplemented paths answer with an explicit route instead of pretending to work.
"""
from __future__ import annotations

from typing import Callable

from backend.api_models import MessageView
from backend.repository import Repository, VersionConflict
from backend.schemas import MessageIn
from backend.services.llm import LLMError, LLMNotConfigured, LLMService, get_llm
from backend.services.spec_builder import SpecBuildError, build_spec, load_catalog
from backend.services.patch import EDITABLE_PROPS, PatchRejected, apply_edit, change_type, find_component, summarize
from backend.state_machine import LOCKED, State


def view(repo: Repository, sid: str, reply: str, route: str) -> MessageView:
    session = repo.get(sid)
    latest = session['versions'][-1] if session['versions'] else None
    return MessageView(id=sid, state=session['state'].value, spec=latest['spec'] if latest else None,
                       version=latest['version'] if latest else None, mode=session['mode'],
                       reply=reply, route=route)


def handle_message(repo: Repository, sid: str, message: MessageIn,
                   llm_factory: Callable[[], LLMService] = get_llm) -> MessageView:
    session = repo.get(sid)
    state: State = session['state']
    if state in LOCKED:
        raise VersionConflict(f'Session is {state.value}; it cannot be edited until the company responds')
    repo.add_message(sid, 'client', message.text, message.selected_component_id)

    if state in (State.INTAKE, State.CLARIFYING):
        return _intake(repo, sid, message, llm_factory)
    if state == State.EDITING:
        if message.selected_component_id:
            return _component_edit(repo, sid, message, llm_factory)
        return _classify_and_route(repo, sid, message)
    return _reply(repo, sid, f'Messages are not handled in the {state.value} state yet.', 'unrouted')


def _intake(repo: Repository, sid: str, message: MessageIn, llm_factory: Callable[[], LLMService]) -> MessageView:
    """3.3: build the first prototype from the client's messages so far.
    TODO(5.1): slot checker and clarifying rounds decide when to generate; for the walking
    skeleton every intake message attempts a first spec, and gaps become open questions."""
    try:
        llm = llm_factory()
    except LLMNotConfigured as exc:
        return _reply(repo, sid, f'Chat-to-spec needs an LLM: {exc}. Your message was saved.', 'not_configured')
    history = [{'role': m['role'], 'text': m['text']} for m in repo.get(sid)['messages'] if m['role'] == 'client']
    repo.set_state(sid, State.GENERATING)
    try:
        spec = build_spec(history, load_catalog(), llm)
    except SpecBuildError as exc:
        repo.set_state(sid, State.INTAKE)
        return _reply(repo, sid, f"Couldn't build a prototype yet ({exc}). Tell me a bit more about the app.", 'rejected')
    repo.append_version(sid, spec, 'First prototype from chat', 'initial', None, created_by='system',
                        require_editable=False)
    repo.set_state(sid, State.EDITING)
    review = sum(1 for f in spec['features'] if f['status'] == 'needs_review')
    questions = len(spec['open_questions'])
    return _reply(repo, sid, f"First prototype ready: {len(spec['features'])} features ({review} need company review), "
                  f"{len(spec['screens'])} screens, {questions} open questions.", 'generated')


def apply_component_patch(repo: Repository, sid: str, component_id: str, patch: list[dict],
                          expected_version: int, summary: str | None = None) -> dict:
    """Validate a component patch and append it as a new version (3.4). Raises PatchRejected,
    VersionConflict or UnknownSession; the previous version stays on any failure."""
    session = repo.get(sid)
    if not session['versions']:
        raise VersionConflict('This session has no prototype yet')
    latest = session['versions'][-1]
    if latest['version'] != expected_version:
        raise VersionConflict(f"Expected version {expected_version} but latest is {latest['version']}")
    candidate = apply_edit(latest['spec'], patch, component_id)
    kind = change_type(latest['spec'], candidate, component_id)
    return repo.append_version(sid, candidate, summary or summarize(patch, component_id), kind, expected_version)


def _component_edit(repo: Repository, sid: str, message: MessageIn, llm_factory: Callable[[], LLMService]) -> MessageView:
    """Select-to-edit: the LLM writes a patch for the selected component only (3.4)."""
    spec = repo.latest_spec(sid)
    try:
        i, j = find_component(spec.model_dump(mode='json'), message.selected_component_id)
    except PatchRejected as exc:
        return _reply(repo, sid, str(exc), 'rejected')
    component = spec.model_dump(mode='json')['screens'][i]['components'][j]
    try:
        llm = llm_factory()
        patch = llm.patch(component, message.text, EDITABLE_PROPS.get(component['type'], []))
    except LLMNotConfigured as exc:
        return _reply(repo, sid, f'Natural-language edits need an LLM: {exc}. Nothing was changed.', 'not_configured')
    except LLMError as exc:
        return _reply(repo, sid, f"Couldn't apply that ({exc}). Nothing was changed.", 'rejected')
    version = repo.list_versions(sid)[-1]['version']
    try:
        apply_component_patch(repo, sid, message.selected_component_id, patch, version)
    except PatchRejected as first:
        # One repair attempt with the validation error (build spec section 7), then give up.
        try:
            patch = llm.patch(component, f'{message.text}\n\nYour previous patch was rejected: {first}',
                              EDITABLE_PROPS.get(component['type'], []))
            apply_component_patch(repo, sid, message.selected_component_id, patch, version)
        except (PatchRejected, LLMError) as second:
            return _reply(repo, sid, f"Couldn't apply that ({second}). Nothing was changed.", 'rejected')
    return _reply(repo, sid, 'Done. Press Undo to go back.', 'patch')


def predict_change(text: str) -> dict:
    """Trained change classifier (4.4). Imported lazily so the API starts without ML packages."""
    from ml.inference.change import predict_change as predict
    return predict(text)


# Walking-skeleton routing for messages without a selected component. Nothing is applied here:
# each label only gets its next step. TODO(5.3): replace with rules.change_router.route_change,
# the diff guard and the impact card once they are implemented.
_NEXT_STEP = {
    'cosmetic': ('select_component', 'Tap the component you mean in edit mode, then describe the change.'),
    'content': ('select_component', 'Tap the component you mean in edit mode, then describe the change.'),
    'structural': ('impact_pending', 'This changes screens or layout. It needs an impact check, which is not '
                   'available yet, so nothing was changed.'),
    'feature': ('impact_pending', 'This adds or removes a feature. It needs an impact check (features, effort, '
                'budget), which is not available yet, so nothing was changed.'),
    'vague': ('diagnosis', 'What would you like to change: the look and feel, the layout, the features or the flow?'),
    'question': ('answer', 'Answers about cost and scope come from the estimate, which is not connected yet.'),
}


def _classify_and_route(repo: Repository, sid: str, message: MessageIn) -> MessageView:
    try:
        prediction = predict_change(message.text)
    except (FileNotFoundError, ImportError, ValueError) as exc:
        return _reply(repo, sid, f'The change classifier is not available ({exc}). Tap a component in edit '
                      'mode to make a small edit.', 'unrouted')
    label, confidence = prediction['label'], prediction['confidence']
    meta = f"[{label}, {confidence:.2f}, {prediction.get('model_version', '?')}]"
    if prediction.get('ask_question'):
        return _reply(repo, sid, f'Do you want to change how something looks, its text, the layout, or add a '
                      f'feature? {meta}', 'clarify')
    route, text = _NEXT_STEP.get(label, ('unrouted', 'Unknown change type.'))
    return _reply(repo, sid, f'{text} {meta}', route)


def _reply(repo: Repository, sid: str, text: str, route: str) -> MessageView:
    repo.add_message(sid, 'assistant', text, route=route)
    return view(repo, sid, text, route)
