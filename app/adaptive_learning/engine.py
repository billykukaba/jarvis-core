"""Adaptive Learning Engine façade (Étape 21)."""

from __future__ import annotations

from typing import Any

from app.adaptive_learning.learning_core import AdaptiveLearningCore


class AdaptiveLearningEngine:
    """Single adaptive learning brain — Memory-backed, never rewrites code."""

    def __init__(self, **kwargs: Any) -> None:
        self.core = AdaptiveLearningCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def list_preferences(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.list_preferences(**kwargs)

    def explicit_learn(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explicit_learn(**kwargs)

    def observe(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.observe(**kwargs)

    def correct(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.correct(**kwargs)

    def apply(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.apply(**kwargs)

    def forget(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.forget(**kwargs)

    def explain(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explain(**kwargs)

    def conflicts(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.conflicts(**kwargs)

    def feedback_prediction(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.feedback_prediction(**kwargs)

    def feedback_decision(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.feedback_decision(**kwargs)

    def feedback_goal(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.feedback_goal(**kwargs)

    def routing_hint(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.routing_hint(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
