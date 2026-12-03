"""M1 supporting M2 3.4. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
def apply_edit(spec: dict, patch: list[dict], selected_component_id: str) -> dict:
    """RFC6902 allowlist selected component props; validate candidate; no persistence here."""
    raise NotImplementedError("Implement task 3.4")
