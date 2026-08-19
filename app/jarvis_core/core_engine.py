"""Official JARVIS Core entry — host-agnostic façade.

Does **not** invent a second intelligence. Delegates to a [HostCapabilities]
adapter (default: FUNET). Legacy CRUD modules remain storage/admin surfaces
and are **not** the live dialogue Core.
"""

from __future__ import annotations

from typing import Any

from app.chat.chat_engine import ChatEngine
from app.context.context_engine import ContextEngine
from app.host.protocols import HostCapabilities
from app.hosts.funet.adapter import FunetHostAdapter
from app.memory_personalization.engine import MemoryPersonalizationEngine
from app.official_knowledge.official_knowledge_base import OfficialKnowledgeBase
from app.personality.personality_engine import PersonalityEngine
from app.world_model_engine.world_model_engine_engine import FunetRealtimeAwareness


def process_jarvis_core(
    *,
    user_id: str,
    text: str,
    source: str = "funet_voice",
    context: dict[str, Any] | None = None,
    chat_engine: ChatEngine,
    personality_engine: PersonalityEngine,
    awareness: FunetRealtimeAwareness,
    funet_context_engine: ContextEngine,
    official_knowledge: OfficialKnowledgeBase | None = None,
    memory: MemoryPersonalizationEngine | None = None,
    host: HostCapabilities | None = None,
) -> dict[str, Any]:
    """Single cloud Core turn via the injected host adapter."""
    adapter: HostCapabilities = host or FunetHostAdapter(
        chat_engine=chat_engine,
        personality_engine=personality_engine,
        awareness=awareness,
        funet_context_engine=funet_context_engine,
        official_knowledge=official_knowledge,
        memory=memory,
    )
    result = adapter.process_turn(
        user_id=user_id,
        text=text,
        source=source,
        context=context,
    )
    payload = dict(result.get("payload") or {})
    payload.setdefault("jarvis_core", True)
    payload.setdefault("unified_intelligence", True)
    payload.setdefault("host", "funet" if host is None else "custom")
    result = dict(result)
    result["payload"] = payload
    return result
