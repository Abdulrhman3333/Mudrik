"""3.1. Run from repo root: python -m uvicorn backend.main:app --reload

Errors: 404 unknown session/version, 409 invalid state or stale version, 422 invalid payload.
"""
import os

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api_models import ExpectedVersion, MessageView, PatchIn, SessionView, VersionInfo, VersionList
from backend.orchestrator import apply_component_patch, handle_message
from backend.repository import (InMemoryRepository, UnknownSession, UnknownVersion, VersionConflict,
                                load_fixture_spec)
from backend.schemas import AppSpec, MessageIn, SessionOut
from backend.services.llm import get_llm
from backend.services.patch import PatchRejected
from backend.state_machine import TransitionError

app = FastAPI(title='Mudrik', version='0.2.0')
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv('FRONTEND_ORIGIN', 'http://localhost:3000')],
                   allow_methods=['GET', 'POST'], allow_headers=['*'])
repo = InMemoryRepository()
llm_factory = get_llm  # replaced in tests; provider chosen by MUDRIK_LLM_PROVIDER


@app.exception_handler(UnknownSession)
def _unknown_session(_: Request, __: UnknownSession):
    return JSONResponse(status_code=404, content={'detail': 'Unknown session'})


@app.exception_handler(UnknownVersion)
def _unknown_version(_: Request, exc: UnknownVersion):
    return JSONResponse(status_code=404, content={'detail': f'Unknown version {exc.args[0]}'})


@app.exception_handler(PatchRejected)
def _rejected(_: Request, exc: PatchRejected):
    return JSONResponse(status_code=422, content={'detail': str(exc)})


@app.exception_handler(VersionConflict)
@app.exception_handler(TransitionError)
def _conflict(_: Request, exc: ValueError):
    return JSONResponse(status_code=409, content={'detail': str(exc)})


def session_view(sid: str) -> SessionView:
    session = repo.get(sid)
    latest = session['versions'][-1] if session['versions'] else None
    return SessionView(id=sid, state=session['state'].value, spec=latest['spec'] if latest else None,
                       version=latest['version'] if latest else None, mode=session['mode'])


@app.get('/health')
def health():
    return {'status': 'ok', 'storage': 'memory'}


@app.post('/sessions', response_model=SessionOut, status_code=201)
def create_session():
    """Fixture session: starts in editing with the hand-written coffee spec as v1."""
    s = repo.create(load_fixture_spec(), mode='fixture')
    return SessionOut(id=s['id'], state=s['state'].value, spec=s['versions'][-1]['spec'], mode='fixture')


@app.post('/sessions/intake', response_model=SessionView, status_code=201)
def create_intake_session():
    """Empty session in intake; the first prototype comes from chat (3.3)."""
    s = repo.create(None, mode='live')
    return session_view(s['id'])


@app.get('/sessions/{sid}', response_model=SessionView)
def get_session(sid: str):
    return session_view(sid)


@app.get('/sessions/{sid}/spec', response_model=AppSpec)
def get_spec(sid: str, version: int | None = Query(default=None, ge=1)):
    if version is not None:
        return repo.get_version(sid, version)['spec']
    spec = repo.latest_spec(sid)
    if spec is None:
        raise HTTPException(409, 'This session has no prototype yet')
    return spec


@app.get('/sessions/{sid}/versions', response_model=VersionList)
def list_versions(sid: str):
    versions = repo.list_versions(sid)
    return VersionList(session_id=sid, latest=versions[-1]['version'] if versions else None,
                       versions=[VersionInfo.model_validate({k: v[k] for k in VersionInfo.model_fields})
                                 for v in versions])


@app.post('/sessions/{sid}/undo', response_model=SessionView)
def undo(sid: str, body: ExpectedVersion):
    repo.undo(sid, body.expected_version)
    return session_view(sid)


@app.post('/sessions/{sid}/versions/{version}/restore', response_model=SessionView)
def restore(sid: str, version: int, body: ExpectedVersion):
    repo.restore(sid, version, body.expected_version)
    return session_view(sid)


@app.post('/sessions/{sid}/messages', response_model=MessageView)
def message(sid: str, body: MessageIn):
    return handle_message(repo, sid, body, llm_factory)


@app.post('/sessions/{sid}/patch', response_model=SessionView)
def patch_component(sid: str, body: PatchIn):
    """Apply a ready-made RFC 6902 patch to one component's props (scripted edits; later,
    company-suggested edits). Rejected patches return 422 and leave the version unchanged."""
    apply_component_patch(repo, sid, body.selected_component_id, body.patch, body.expected_version, body.summary)
    return session_view(sid)

# TODO(M1/M2 6.1+): impact confirm/cancel, references, submit, withdraw, company endpoints.
