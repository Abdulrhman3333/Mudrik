"""M4 5.3. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
def route_change(prediction: dict, confidence_threshold: float = 0.6) -> str:
    """Return patch, impact, diagnosis, answer or clarify. Low confidence asks one question."""
    raise NotImplementedError("Implement task 5.3")
