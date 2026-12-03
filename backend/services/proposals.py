"""M1 supporting M2 6.1. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
def submit(session_id: str, expected_version: int, reviewed: bool):
    """Atomic lock and immutable snapshot; authorization and review checkbox required."""
    raise NotImplementedError("Implement task 6.1")
