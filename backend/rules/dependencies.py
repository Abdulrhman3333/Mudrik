"""M4 5.2. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
def with_dependencies(feature_ids: list[str], catalog: list[dict]) -> list[str]:
    """Validate DAG, return transitive closure including requested IDs; reject unknown IDs."""
    raise NotImplementedError("Implement task 5.2")
