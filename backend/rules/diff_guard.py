"""Compare scope and structure independently of the classifier's label."""
from backend.services.patch import EDITABLE_PROPS


def _structure(spec):
    screens = []
    for screen in spec.get('screens', []):
        components = []
        for component in screen.get('components', []):
            props = component.get('props', {})
            fixed = {k: v for k, v in props.items() if k not in EDITABLE_PROPS.get(component['type'], ())}
            components.append({**component, 'props': fixed})
        screens.append({**screen, 'components': components})
    return {**spec, 'screens': screens, 'spec_version': None}


def needs_impact(before: dict, after: dict, estimate_before: dict, estimate_after: dict) -> bool:
    return estimate_before != estimate_after or _structure(before) != _structure(after)
