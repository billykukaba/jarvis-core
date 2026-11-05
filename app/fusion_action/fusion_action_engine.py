"""Fusion Action Engine — façade over FusionOrchestrator (backward compatible).

Product Fusion planning / multi-agent coordination / action execution / automation.
Optional hooks: AutonomousActionEngine, MemoryEngine, Conversation Intelligence,
SchedulerEngine.
Does not execute FUNET UI widgets — returns structured plans/results for the bridge.
Not a FusionSuperAgent: delegates to specialized agents + Action Layer.
"""

from __future__ import annotations

from typing import Any

from app.fusion_action.agents import _norm
from app.fusion_action.orchestrator import FusionOrchestrator

__all__ = ["FusionActionEngine", "_norm", "FusionOrchestrator"]


class FusionActionEngine(FusionOrchestrator):
    """Registered engine name kept for API / registry compatibility."""

    def __init__(
        self,
        autonomous_action_engine: Any | None = None,
        memory_engine: Any | None = None,
        conversation_intelligence_engine: Any | None = None,
        scheduler_engine: Any | None = None,
        context_engine: Any | None = None,
    ) -> None:
        super().__init__(
            autonomous_action_engine=autonomous_action_engine,
            memory_engine=memory_engine,
            conversation_intelligence_engine=conversation_intelligence_engine,
            scheduler_engine=scheduler_engine,
            context_engine=context_engine,
        )
