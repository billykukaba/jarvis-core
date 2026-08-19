"""Situational Awareness Engine façade (Étape 31)."""

from __future__ import annotations

from typing import Any

from app.situational_awareness.awareness_core import SituationalAwarenessCore


class SituationalAwarenessEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = SituationalAwarenessCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def ingest(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.ingest(**kwargs)

    def snapshot(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.snapshot(**kwargs)

    def resolve(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.resolve(**kwargs)

    def relevance(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.relevance(**kwargs)

    def interrupt_check(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.interrupt_check(**kwargs)

    def reconcile(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.reconcile(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
