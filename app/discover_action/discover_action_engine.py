"""Discover Action Engine — façade over DiscoverOrchestrator.

Phase 2: intelligence + Action Layer execution + automation (SchedulerEngine).
"""

from __future__ import annotations

from typing import Any

from app.discover_action.orchestrator import DiscoverOrchestrator

__all__ = ["DiscoverActionEngine", "DiscoverOrchestrator"]


class DiscoverActionEngine(DiscoverOrchestrator):
    """Registered engine name for API / registry compatibility."""

    def __init__(
        self,
        memory_engine: Any | None = None,
        context_engine: Any | None = None,
        content_preview_engine: Any | None = None,
        recommendation_engine: Any | None = None,
        scheduler_engine: Any | None = None,
    ) -> None:
        super().__init__(
            memory_engine=memory_engine,
            context_engine=context_engine,
            content_preview_engine=content_preview_engine,
            recommendation_engine=recommendation_engine,
            scheduler_engine=scheduler_engine,
        )
