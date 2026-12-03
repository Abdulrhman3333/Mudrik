"""M3 4.6. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
def recommend(category: str, known_feature_ids: list[str], limit: int = 5) -> list[dict]:
    """Return ranked catalog_id, score, reason; suggestions not automatically included."""
    raise NotImplementedError("Implement task 4.6")
