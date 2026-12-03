"""M1 · 0.3. Provisional shared contract; lead approves all schema changes.
JSON data only, never executable HTML/JS. Extend typed nested fields by reviewed PR.
"""
from typing import Literal, Any
from pydantic import BaseModel, ConfigDict, Field, model_validator

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Feature(StrictModel):
    id: str
    catalog_id: str | None = None
    priority: Literal['must','should','could'] = 'should'
    status: Literal['included','excluded','needs_review'] = 'included'
    source: Literal['client','dependency','suggested'] = 'client'
    variant: str | None = None
    requires: list[str] = Field(default_factory=list)

class Component(StrictModel):
    id: str
    type: str
    props: dict[str, Any] = Field(default_factory=dict)
    action: dict[str, Any] | None = None

class Screen(StrictModel):
    id: str
    template: str
    components: list[Component] = Field(default_factory=list)

class AppSpec(StrictModel):
    spec_version: int = Field(ge=1)
    meta: dict[str, Any]
    constraints: dict[str, Any]
    theme: dict[str, Any]
    features: list[Feature]
    screens: list[Screen]
    navigation: dict[str, Any]
    assumptions: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def unique_ids(self):
        for ids in ([f.id for f in self.features], [s.id for s in self.screens],
                    [c.id for s in self.screens for c in s.components]):
            if len(ids) != len(set(ids)):
                raise ValueError('IDs must be unique within each entity type')
        return self

class CatalogRow(StrictModel):
    id: str
    name: str
    category: str
    platforms: list[str]
    effort_hours_min: float = Field(ge=0)
    effort_hours_max: float = Field(ge=0)
    requires: list[str] = Field(default_factory=list)
    variant_group: str | None = None
    status: Literal['supported','needs_provider_setup','not_offered','unknown']

    @model_validator(mode='after')
    def valid_range(self):
        if self.effort_hours_min > self.effort_hours_max:
            raise ValueError('Minimum effort cannot exceed maximum')
        return self

class MessageIn(StrictModel):
    text: str = Field(min_length=1,max_length=10000)
    selected_component_id: str | None = None

class SessionOut(StrictModel):
    id: str
    state: str
    spec: AppSpec
    mode: Literal['fixture','live'] = 'fixture'

class MessageOut(SessionOut):
    reply: str
    route: str
