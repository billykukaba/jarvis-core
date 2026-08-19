"""Predictive Intelligence Engine façade (Étape 27)."""

from __future__ import annotations

from typing import Any

from app.predictive_intelligence.predictive_core import PredictiveIntelligenceCore


class PredictiveIntelligenceEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = PredictiveIntelligenceCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def metrics(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.metrics(**kwargs)

    def predict(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.predict(**kwargs)

    def next_action(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.next_action(**kwargs)

    def content(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.content(**kwargs)

    def task(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.task(**kwargs)

    def explain(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explain(**kwargs)

    def feedback(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.feedback(**kwargs)

    def prepare(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.prepare(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
