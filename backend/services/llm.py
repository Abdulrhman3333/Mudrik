"""M1 3.3. TODO: implement the public interface; see docs/INTEGRATION.md.
Do not return invented model outputs or silently swallow missing artifacts.
"""
class LLMService:
    def extract(self, messages: list[dict], schema: dict) -> dict:
        """Return structured JSON only; provider configured by environment; no state mutation."""
        raise NotImplementedError("Implement task 3.3")
