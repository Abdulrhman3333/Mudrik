"""M1 supporting M3 5.5. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
def propose_theme(image_paths: list[str], spec: dict) -> dict:
    """Call M3 adapter; return pending theme proposal, do not commit before confirmation."""
    raise NotImplementedError("Implement task 5.5")
