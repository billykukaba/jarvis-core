"""Understanding Fusion Engine façade (Étape 26)."""

from __future__ import annotations

from typing import Any

from app.understanding_fusion.fusion_core import UnderstandingFusionCore


class UnderstandingFusionEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = UnderstandingFusionCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def metrics(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.metrics(**kwargs)

    def understand(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.understand(**kwargs)

    def apply_correction(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.apply_correction(**kwargs)

    def explain(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explain(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
