"""M1 supporting M2 6.2. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
def review_submission(company_id: str, submission_id: str, decision: str, comments: list[dict]):
    """Authorize company and reviewer; pinned comments; audit estimate overrides."""
    raise NotImplementedError("Implement task 6.2")
