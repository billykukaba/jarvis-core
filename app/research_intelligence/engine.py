"""Research Intelligence Engine façade (Étape 35)."""

from __future__ import annotations

from typing import Any

from app.research_intelligence.research_core import ResearchIntelligenceCore


class ResearchIntelligenceEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = ResearchIntelligenceCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def plan(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.plan(**kwargs)

    def search(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.search(**kwargs)

    def verify(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.verify(**kwargs)

    def compare(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.compare(**kwargs)

    def synthesize(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.synthesize(**kwargs)

    def run(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.run(**kwargs)

    def cite(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.cite(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
