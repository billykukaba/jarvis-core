"""Relational Understanding Intelligence Engine façade (Étape 49)."""

from __future__ import annotations

from typing import Any

from app.relational_understanding_intelligence.relational_core import (
    RelationalUnderstandingCore,
)


class RelationalUnderstandingIntelligenceEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = RelationalUnderstandingCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def understand(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.understand(**kwargs)

    def disambiguate(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.disambiguate(**kwargs)

    def extract(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.extract(**kwargs)

    def relate(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.relate(**kwargs)

    def query(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.query(**kwargs)

    def path(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.path(**kwargs)

    def explain(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.explain(**kwargs)

    def conflicts(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.conflicts(**kwargs)

    def history(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.history(**kwargs)

    def correct(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.correct(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
