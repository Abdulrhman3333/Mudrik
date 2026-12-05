"""M1 · 0.3. Frozen shared contract (v1). Lead approves every change by PR.

The App Spec is JSON data only, never executable HTML/JS. The renderer draws it,
the models read it, the company reviews it. After editing this file run
``python -m scripts.export_schemas`` and update ``frontend/src/lib/contracts.ts``.
"""
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

HexColor = Annotated[str, Field(pattern=r'^#[0-9A-Fa-f]{6}$')]
Platform = Literal['ios', 'android', 'web']
AppCategory = Literal['ordering', 'booking', 'listings']

# Fixed renderer registry. The LLM can only pick from this list; M2 renders each one.
# The 12 UI-detector classes (data/ui/README.md) map onto it: Button->PrimaryButton,
# TextInput->TextField, Image->Image, Icon->Image, Text->Text, AppBar->AppBar,
# BottomNav->BottomTabs, TabBar->TabBar, ListItem->ListItem, Card->ProductCard,
# Toggle->Toggle, SearchBar->SearchBar.
ComponentType = Literal[
    'AppBar', 'BottomTabs', 'TabBar',                                # navigation
    'Banner', 'Text', 'Image', 'ProductGrid', 'ProductCard',         # content
    'ListItem', 'EmptyState',
    'PrimaryButton', 'TextField', 'OTPInput', 'SearchBar',           # input
    'Toggle', 'QuantityStepper',
    'CartSummary', 'PaymentSheet', 'OrderStatusTimeline',            # commerce (all simulated)
]

ScreenTemplate = Literal[
    'generic', 'login', 'otp', 'catalog_home', 'product_detail', 'cart', 'checkout',
    'order_status', 'orders_list', 'profile', 'booking_calendar', 'booking_confirmation',
    'listing_detail', 'search_results',
]

# Simulated behaviours only (build spec section 10). No URLs, no code.
MockActionName = Literal['login', 'verify_otp', 'add_to_cart', 'remove_from_cart',
                         'checkout', 'pay', 'advance_order']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Meta(StrictModel):
    name: str = Field(min_length=1, max_length=80)
    category: AppCategory
    purpose: str = Field(min_length=1, max_length=300)
    users: list[str] = Field(default_factory=list)
    platforms: list[Platform] = Field(min_length=1)
    languages: list[Literal['ar', 'en']] = Field(default_factory=lambda: ['ar'], min_length=1)
    direction: Literal['rtl', 'ltr'] = 'rtl'


class Constraints(StrictModel):
    budget_sar_min: float | None = Field(default=None, ge=0)
    budget_sar_max: float | None = Field(default=None, ge=0)
    deadline_weeks: int | None = Field(default=None, ge=1, le=104)

    @model_validator(mode='after')
    def budget_range(self):
        if (self.budget_sar_min is not None and self.budget_sar_max is not None
                and self.budget_sar_min > self.budget_sar_max):
            raise ValueError('budget_sar_min cannot exceed budget_sar_max')
        return self


class Theme(StrictModel):
    mode: Literal['light', 'dark'] = 'light'
    primary: HexColor = '#416A51'
    background: HexColor = '#F6F6F2'
    radius: int = Field(default=12, ge=0, le=32)
    font: Literal['default', 'rounded', 'serif'] = 'default'
    nav: Literal['bottom_tabs', 'top_tabs', 'none'] = 'bottom_tabs'
    density: Literal['comfortable', 'compact'] = 'comfortable'


class Feature(StrictModel):
    id: str
    catalog_id: str | None = None
    title: str | None = None  # needed when catalog_id is None (client asked for something off-catalog)
    priority: Literal['must', 'should', 'could'] = 'should'
    status: Literal['included', 'excluded', 'needs_review'] = 'included'
    source: Literal['client', 'dependency', 'suggested'] = 'client'
    variant: str | None = None
    requires: list[str] = Field(default_factory=list)  # other feature ids in this spec

    @model_validator(mode='after')
    def linked_or_reviewed(self):
        if self.catalog_id is None and self.status != 'needs_review':
            raise ValueError(f'feature {self.id}: no catalog_id, so status must be needs_review')
        if self.catalog_id is None and not self.title:
            raise ValueError(f'feature {self.id}: off-catalog features need a title')
        return self


class NavigateAction(StrictModel):
    type: Literal['navigate']
    screen_id: str


class BackAction(StrictModel):
    type: Literal['back']


class MockAction(StrictModel):
    type: Literal['mock']
    name: MockActionName
    then_screen_id: str | None = None


Action = Annotated[Union[NavigateAction, BackAction, MockAction], Field(discriminator='type')]


class Component(StrictModel):
    id: str
    type: ComponentType
    props: dict[str, Any] = Field(default_factory=dict)  # plain values only; renderer whitelists keys
    action: Action | None = None


class Screen(StrictModel):
    id: str
    template: ScreenTemplate = 'generic'
    title: str | None = None
    feature_ids: list[str] = Field(default_factory=list)
    components: list[Component] = Field(default_factory=list)


class Navigation(StrictModel):
    initial_screen_id: str
    tabs: list[str] = Field(default_factory=list, max_length=5)


class AppSpec(StrictModel):
    spec_version: int = Field(ge=1)
    meta: Meta
    constraints: Constraints = Field(default_factory=Constraints)
    theme: Theme = Field(default_factory=Theme)
    features: list[Feature]
    screens: list[Screen] = Field(min_length=1)
    navigation: Navigation
    mock_data: dict[str, str] = Field(default_factory=dict)  # name -> mock data pack id
    assumptions: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def references_are_valid(self):
        feature_ids = [f.id for f in self.features]
        screen_ids = [s.id for s in self.screens]
        component_ids = [c.id for s in self.screens for c in s.components]
        for kind, ids in (('feature', feature_ids), ('screen', screen_ids), ('component', component_ids)):
            if len(ids) != len(set(ids)):
                raise ValueError(f'{kind} ids must be unique')
        features, screens = set(feature_ids), set(screen_ids)
        for f in self.features:
            missing = set(f.requires) - features
            if missing:
                raise ValueError(f'feature {f.id} requires unknown features {sorted(missing)}')
        for s in self.screens:
            missing = set(s.feature_ids) - features
            if missing:
                raise ValueError(f'screen {s.id} links unknown features {sorted(missing)}')
            for c in s.components:
                target = getattr(c.action, 'screen_id', None) or getattr(c.action, 'then_screen_id', None)
                if target is not None and target not in screens:
                    raise ValueError(f'component {c.id} points to unknown screen {target}')
        nav = [self.navigation.initial_screen_id, *self.navigation.tabs]
        unknown = [sid for sid in nav if sid not in screens]
        if unknown:
            raise ValueError(f'navigation points to unknown screens {unknown}')
        return self


class CatalogRow(StrictModel):
    """One feature the company builds. CSV encodes list fields as JSON strings."""
    id: str = Field(pattern=r'^[a-z0-9_]+$')
    name: str
    category: Literal['shared', 'ordering', 'booking', 'listings']
    description: str = ''
    platforms: list[Platform] = Field(min_length=1)
    effort_hours_min: float = Field(ge=0)
    effort_hours_max: float = Field(ge=0)
    requires: list[str] = Field(default_factory=list)  # other catalog ids
    variant_group: str | None = None  # features in one group are alternatives; pick at most one
    status: Literal['supported', 'needs_provider_setup', 'not_offered', 'unknown']
    notes: str = ''

    @model_validator(mode='after')
    def valid_range(self):
        if self.effort_hours_min > self.effort_hours_max:
            raise ValueError('Minimum effort cannot exceed maximum')
        return self


class RateRow(StrictModel):
    role: str
    hourly_rate_sar: float = Field(gt=0)


class PastProject(StrictModel):
    id: str
    title: str
    category: AppCategory
    description: str
    features: list[str]  # catalog ids
    platforms: list[Platform]
    actual_hours: float | None = Field(default=None, gt=0)
    duration_weeks: float | None = Field(default=None, gt=0)
    demo_data: bool = True  # True = invented for the demo, not from a real company


class CompanyProfile(StrictModel):
    name: str
    minimum_project_sar: float = Field(ge=0)
    typical_timeline_weeks: list[int] = Field(min_length=2, max_length=2)
    integrations: list[str] = Field(default_factory=list)
    estimate_visibility: Literal['hidden', 'budget_fit', 'budget_fit_and_range'] = 'budget_fit_and_range'
    max_clarification_rounds: int = Field(default=2, ge=1, le=3)
    demo_data: bool = True


class MessageIn(StrictModel):
    text: str = Field(min_length=1, max_length=10000)
    selected_component_id: str | None = None


class SessionOut(StrictModel):
    id: str
    state: str
    spec: AppSpec
    mode: Literal['fixture', 'live'] = 'fixture'


class MessageOut(SessionOut):
    reply: str
    route: str
