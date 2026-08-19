"""Deep Reasoning Engine façade (Étape 29)."""

from __future__ import annotations

from typing import Any

from app.deep_reasoning.reasoning_core import DeepReasoningCore


class DeepReasoningEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = DeepReasoningCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def reason(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.reason(**kwargs)

    def strategies(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.strategies(**kwargs)

    def what_if(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.what_if(**kwargs)

    def plan(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.plan(**kwargs)

    def replan(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.replan(**kwargs)

    def validate(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.validate(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
