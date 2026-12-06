"""3.1/3.4. HTTP request/response models that are not part of the frozen App Spec contract.

``backend/schemas.py`` stays the canonical App Spec; these models only wrap it for the API.
"""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.schemas import AppSpec


class _Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')


class SessionView(_Strict):
    """Session summary. ``spec`` is None only while an intake session has no first prototype yet."""
    id: str
    state: str
    spec: AppSpec | None
    version: int | None
    pending: dict | None = None
    mode: Literal['fixture', 'live'] = 'fixture'


class MessageView(SessionView):
    reply: str
    route: str
    choices: list[str] = Field(default_factory=list)


class VersionInfo(_Strict):
    version: int
    parent_version: int | None
    change_summary: str
    change_type: str
    created_by: str
    restored_from: int | None
    created_at: str


class VersionList(_Strict):
    session_id: str
    latest: int | None
    versions: list[VersionInfo]


class ExpectedVersion(_Strict):
    """Optimistic concurrency: the version the client is looking at. Stale -> 409."""
    expected_version: int = Field(ge=1)


class ProposalDecision(ExpectedVersion):
    proposal_id: str = Field(min_length=1)


class PatchIn(_Strict):
    """Apply an already-written RFC 6902 patch to one selected component (scripted edits and,
    later, company-suggested edits). Free-text edits go through POST /messages instead."""
    selected_component_id: str = Field(min_length=1)
    patch: list[dict[str, Any]] = Field(min_length=1, max_length=20)
    expected_version: int = Field(ge=1)
    summary: str = Field(default='Edited component', min_length=1, max_length=200)
