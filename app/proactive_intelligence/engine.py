"""Proactive Intelligence Engine façade (Étape 32)."""

from __future__ import annotations

from typing import Any

from app.proactive_intelligence.proactive_core import ProactiveIntelligenceCore


class ProactiveIntelligenceEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = ProactiveIntelligenceCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def evaluate(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.evaluate(**kwargs)

    def decide(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.decide(**kwargs)

    def attention(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.attention(**kwargs)

    def batch(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.batch(**kwargs)

    def digest(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.digest(**kwargs)

    def return_assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.return_assist(**kwargs)

    def prefs_get(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.prefs_get(**kwargs)

    def prefs_set(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.prefs_set(**kwargs)

    def feedback(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.feedback(**kwargs)

    def explain(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explain(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
