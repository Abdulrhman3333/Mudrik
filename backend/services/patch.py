"""3.4. Small edits: an RFC 6902 JSON Patch limited to the selected component's props.

``apply_edit`` is pure: it returns a validated candidate spec and never persists. The orchestrator
appends the candidate as a new version. Anything outside the selected component's props (its id,
type, action, other components, screens, features, theme) is rejected, so a "small edit" can never
change structure or scope. The diff guard (M4 5.3) still runs on top of this for routed messages.
"""
from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

import jsonpatch
import jsonpointer
from pydantic import ValidationError

from backend.schemas import AppSpec

MAX_OPS = 20
ALLOWED_OPS = {'add', 'replace', 'remove', 'test'}
PROP_KEY = re.compile(r'^[a-z][a-z0-9_]{0,31}$')
MAX_STRING = 300
MAX_LIST = 12


# Props a small edit may touch, per component type: the keys the renderer reads
# (frontend/src/components/ComponentLibrary.tsx). Payment methods and mock data packs are left out
# on purpose: changing them changes scope, so they go through the feature/impact path (M4 5.3).
EDITABLE_PROPS: dict[str, list[str]] = {
    'AppBar': ['label', 'back'], 'BottomTabs': ['items'], 'TabBar': ['items'],
    'Banner': ['label', 'size', 'color', 'radius'], 'Text': ['text', 'size', 'color'],
    'Image': ['alt', 'radius'], 'ProductGrid': ['columns', 'radius', 'spacing'],
    'ProductCard': ['title', 'subtitle', 'price_sar'], 'ListItem': ['title', 'subtitle', 'spacing'],
    'EmptyState': ['label'], 'PrimaryButton': ['label', 'size', 'color', 'radius'],
    'TextField': ['label', 'placeholder', 'radius'], 'OTPInput': ['length'],
    'SearchBar': ['placeholder', 'radius'],
    'Toggle': ['label'], 'QuantityStepper': ['min', 'max'], 'CartSummary': [],
    'PaymentSheet': [], 'OrderStatusTimeline': ['steps'],
}


_is_int = lambda lo, hi: (lambda v: isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi)  # noqa: E731
_HEX = re.compile(r'^#[0-9A-Fa-f]{6}$')  # same rule as schemas.HexColor
# Value domains the renderer understands; a value outside them would be silently ignored on screen.
PROP_RULES: dict[str, tuple] = {
    'size': (lambda v: v in ('sm', 'md', 'lg'), 'sm, md or lg'),
    'color': (lambda v: isinstance(v, str) and bool(_HEX.match(v)), 'a hex colour like #416A51'),
    'radius': (_is_int(0, 32), 'an integer from 0 to 32 (same range as theme.radius)'),
    'spacing': (lambda v: v in ('sm', 'md', 'lg'), 'sm, md or lg'),
    'columns': (_is_int(1, 3), 'an integer from 1 to 3'),
    'length': (_is_int(4, 8), 'an integer from 4 to 8'),
    'min': (_is_int(0, 99), 'an integer from 0 to 99'),
    'max': (_is_int(1, 99), 'an integer from 1 to 99'),
    'price_sar': (lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1_000_000, 'a price in SAR'),
    'back': (lambda v: isinstance(v, bool), 'true or false'),
    'steps': (lambda v: isinstance(v, list) and 1 <= len(v) <= 8 and all(isinstance(s, str) and s for s in v), '1 to 8 step names'),
    'items': (lambda v: isinstance(v, list) and all(isinstance(s, str) for s in v), 'a list of labels'),
}
# Change labels (docs/change_label_guide.md). cosmetic = how it looks; structural = layout or
# navigation (grid columns, back button, number of tabs); every other editable prop is content.
COSMETIC_PROPS = {'size', 'color', 'radius', 'spacing'}
STRUCTURAL_PROPS = {'columns', 'back'}
TEXT_PROPS = {'label', 'text', 'title', 'subtitle', 'placeholder', 'alt'}


class PatchRejected(ValueError):
    """The patch is outside the allowlist or yields an invalid spec. API maps it to 422."""


def find_component(spec: dict, component_id: str) -> tuple[int, int]:
    for i, screen in enumerate(spec.get('screens', [])):
        for j, component in enumerate(screen.get('components', [])):
            if component.get('id') == component_id:
                return i, j
    raise PatchRejected(f'Unknown component {component_id}')


def _check_value(key: str, value: Any) -> None:
    """Plain values only: no objects (nothing that could smuggle actions or markup), no URLs."""
    def scalar(v: Any) -> bool:
        if isinstance(v, str):
            if len(v) > MAX_STRING:
                raise PatchRejected(f'prop {key}: text longer than {MAX_STRING} characters')
            if re.match(r'^\s*(https?:|javascript:|data:|//)', v, re.I):
                raise PatchRejected(f'prop {key}: URLs are not allowed in the spec')
            return True
        return v is None or isinstance(v, (bool, int, float))
    if isinstance(value, list):
        if len(value) > MAX_LIST or not all(scalar(v) for v in value):
            raise PatchRejected(f'prop {key}: lists hold at most {MAX_LIST} plain values')
    elif not scalar(value):
        raise PatchRejected(f'prop {key}: only plain text, numbers, booleans or lists are allowed')


def _check_final(key: str, value: Any) -> None:
    """Domain check on the prop's final value, after the patch was applied."""
    if key in TEXT_PROPS and not isinstance(value, str):
        raise PatchRejected(f'prop {key} must be text')
    rule = PROP_RULES.get(key)
    if rule and not rule[0](value):
        raise PatchRejected(f'prop {key} must be {rule[1]}')


def normalize(patch: list[dict], spec: dict, component_id: str) -> list[dict]:
    """Return the patch with absolute paths, rejecting any op outside the component's props.

    Accepted paths: ``/props/<key>[/...]`` (relative to the component) or the absolute
    ``/screens/<i>/components/<j>/props/<key>[/...]`` of the selected component."""
    if not isinstance(patch, list) or not patch:
        raise PatchRejected('Patch must be a non-empty list of operations')
    if len(patch) > MAX_OPS:
        raise PatchRejected(f'Patch has more than {MAX_OPS} operations')
    i, j = find_component(spec, component_id)
    prefix = f'/screens/{i}/components/{j}/props'
    editable = EDITABLE_PROPS.get(spec['screens'][i]['components'][j].get('type'), [])
    out = []
    for op in patch:
        if not isinstance(op, dict) or op.get('op') not in ALLOWED_OPS:
            raise PatchRejected(f"Operation {op.get('op') if isinstance(op, dict) else op!r} is not allowed")
        if set(op) - {'op', 'path', 'value'}:
            raise PatchRejected('Only op, path and value are allowed in an operation')
        path = op.get('path')
        if not isinstance(path, str):
            raise PatchRejected('Operation path must be a string')
        if path.startswith('/props/'):
            path = prefix + path[len('/props'):]
        if not path.startswith(prefix + '/'):
            raise PatchRejected(f'Path {op.get("path")} is outside the selected component props')
        key = jsonpointer.JsonPointer(path[len(prefix):]).parts[0]
        if not PROP_KEY.match(key):
            raise PatchRejected(f'Invalid prop name {key!r}')
        if key not in editable:
            raise PatchRejected(f'Prop {key!r} cannot be edited on this component (editable: {editable})')
        if op['op'] in ('add', 'replace', 'test'):
            if 'value' not in op:
                raise PatchRejected(f"{op['op']} needs a value")
            _check_value(key, op['value'])
        out.append({**op, 'path': path})
    return out


def _without_props(spec: dict, i: int, j: int) -> dict:
    copy = deepcopy(spec)
    copy.pop('spec_version', None)
    copy['screens'][i]['components'][j]['props'] = None
    return copy


def apply_edit(spec: dict, patch: list[dict], selected_component_id: str) -> dict:
    """Apply ``patch`` to the selected component's props; return the validated candidate spec."""
    base = spec.model_dump(mode='json') if isinstance(spec, AppSpec) else deepcopy(spec)
    ops = normalize(patch, base, selected_component_id)
    try:
        candidate = jsonpatch.apply_patch(base, ops, in_place=False)
    except (jsonpatch.JsonPatchException, jsonpointer.JsonPointerException) as exc:
        raise PatchRejected(f'Patch does not apply: {exc}') from exc
    i, j = find_component(base, selected_component_id)
    props = candidate['screens'][i]['components'][j].get('props') or {}
    for key in {jsonpointer.JsonPointer(op['path']).parts[5] for op in ops}:
        if key in props:
            _check_final(key, props[key])
    if _without_props(base, i, j) != _without_props(candidate, i, j):  # belt and braces
        raise PatchRejected('Patch changed something other than the selected component props')
    if candidate == base:
        raise PatchRejected('Patch changes nothing')
    try:
        return AppSpec.model_validate(candidate).model_dump(mode='json')
    except ValidationError as exc:
        raise PatchRejected(f'Patched spec is invalid: {exc.errors()[0]["msg"]}') from exc


def summarize(patch: list[dict], component_id: str) -> str:
    parts = []
    for op in patch[:3]:
        key = str(op.get('path', '')).rsplit('/props/', 1)[-1]
        parts.append(f"{key}={op.get('value')!r}" if op.get('op') != 'remove' else f'removed {key}')
    return f'{component_id}: ' + ', '.join(parts)


def change_type(before: dict, after: dict, component_id: str) -> str:
    """Label of an applied edit, from the props it actually changed. Mixed edits take the most
    expensive label (guide rule 3: structural > content > cosmetic)."""
    before, after = (s.model_dump(mode='json') if isinstance(s, AppSpec) else s for s in (before, after))
    i, j = find_component(before, component_id)
    old = before['screens'][i]['components'][j].get('props') or {}
    new = after['screens'][i]['components'][j].get('props') or {}
    changed = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
    lists_resized = {k for k in changed & {'items'} if len(old.get(k) or []) != len(new.get(k) or [])}
    if changed & STRUCTURAL_PROPS or lists_resized:
        return 'structural'
    if changed - COSMETIC_PROPS:
        return 'content'
    return 'cosmetic'
