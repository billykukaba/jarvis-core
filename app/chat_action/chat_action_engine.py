"""Chat Action Engine — façade over ChatOrchestrator.

Phase 2: intelligence + Action Layer execution + automation (SchedulerEngine).
"""

from __future__ import annotations

from typing import Any

from app.chat_action.agents import _norm
from app.chat_action.orchestrator import ChatOrchestrator

__all__ = ["ChatActionEngine", "_norm", "ChatOrchestrator"]


class ChatActionEngine(ChatOrchestrator):
    """Registered engine name for API / registry compatibility."""

    def __init__(
        self,
        memory_engine: Any | None = None,
        conversation_intelligence_engine: Any | None = None,
        context_engine: Any | None = None,
        contact_engine: Any | None = None,
        notification_engine: Any | None = None,
        scheduler_engine: Any | None = None,
    ) -> None:
        super().__init__(
            memory_engine=memory_engine,
            conversation_intelligence_engine=conversation_intelligence_engine,
            context_engine=context_engine,
            contact_engine=contact_engine,
            notification_engine=notification_engine,
            scheduler_engine=scheduler_engine,
        )
