"""Strategic Planning Intelligence Engine façade (Étape 42)."""

from __future__ import annotations

from typing import Any

from app.strategic_planning_intelligence.planning_core import (
    StrategicPlanningIntelligenceCore,
)


class StrategicPlanningIntelligenceEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = StrategicPlanningIntelligenceCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def understand(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.understand(**kwargs)

    def plan(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.plan(**kwargs)

    def compare(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.compare(**kwargs)

    def progress(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.progress(**kwargs)

    def adapt(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.adapt(**kwargs)

    def resume(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.resume(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
