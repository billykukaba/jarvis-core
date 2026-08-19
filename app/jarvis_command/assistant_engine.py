"""FUNET assistant orchestrator — commands, awareness, conversation, personality.

Server-side Unified Intelligence pipeline used exclusively via
`process_jarvis_core` / `/v1/jarvis/turn` (and compat aliases).
Not a separate chatbot and not a second Core.

Memory & Personalization (Étape 2) lives in JARVIS Core only — hosts send
snapshots/events; they never store intelligent memory.
"""

from __future__ import annotations

from typing import Any

from app.chat.chat_engine import ChatEngine
from app.context.context_engine import ContextEngine
from app.jarvis_command.command_engine import process_funet_command
from app.memory_personalization.engine import MemoryPersonalizationEngine
from app.official_knowledge.official_knowledge_base import OfficialKnowledgeBase
from app.personality.personality_engine import PersonalityEngine
from app.world_model_engine.world_model_engine_engine import FunetRealtimeAwareness


def process_funet_assistant(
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
) -> dict[str, Any]:
    """Route FUNET assistant input through context, awareness, commands, conversation."""
    trimmed = text.strip()
    if not trimmed:
        return _finalize_turn(
            memory,
            user_id=user_id,
            text=trimmed,
            result=_conversation(
                personality_engine,
                user_id,
                "Je n'ai rien entendu. Reformule quand tu veux.",
            ),
        )

    snapshot = context or {}
    if snapshot:
        funet_context_engine.update_funet_runtime(user_id, snapshot)
        awareness.update_snapshot(user_id, snapshot)
        if memory is not None:
            memory.update_context_from_snapshot(user_id, snapshot)

    # Official company knowledge (Bible) before generic chat.
    if official_knowledge is not None:
        history = []
        if isinstance(snapshot.get("history"), list):
            history = [item for item in snapshot["history"] if isinstance(item, dict)]
        hit = official_knowledge.query_with_context(trimmed, history=history)
        if hit is not None:
            styled = personality_engine.style_reply(user_id, hit.answer)
            return _finalize_turn(
                memory,
                user_id=user_id,
                text=trimmed,
                result={
                    "success": True,
                    "action": "CONVERSATION",
                    "message": styled,
                    "payload": {
                        "kind": "official_knowledge",
                        "topicId": hit.topic_id,
                        "isPrivate": hit.is_private,
                        "source": hit.source,
                    },
                    "requires_confirmation": False,
                },
            )

    # Short-term referential memory ("retourne là où j'étais", "ouvre le dernier").
    if memory is not None:
        ref = memory.resolve_referential_command(user_id, trimmed)
        if ref is not None:
            ref = dict(ref)
            ref["message"] = personality_engine.style_reply(user_id, ref["message"])
            return _finalize_turn(memory, user_id=user_id, text=trimmed, result=ref)

        mem_q = memory.answer_memory_question(user_id, trimmed)
        if mem_q is not None:
            mem_q = dict(mem_q)
            mem_q["message"] = personality_engine.style_reply(user_id, mem_q["message"])
            return _finalize_turn(memory, user_id=user_id, text=trimmed, result=mem_q)

    context_result = funet_context_engine.query_funet(user_id, trimmed)
    if context_result is not None:
        if context_result.get("action") == "PROPOSE_OPEN":
            funet_context_engine.set_pending_proposal(
                user_id,
                {
                    "confirm_action": context_result["payload"].get("liveId")
                    and "OPEN_LIVE"
                    or "OPEN_CONTENT",
                    "confirm_message": "Très bien, je l'ouvre.",
                    "payload": context_result.get("payload", {}),
                },
            )
        context_result["message"] = personality_engine.style_reply(
            user_id,
            context_result["message"],
        )
        return _finalize_turn(
            memory, user_id=user_id, text=trimmed, result=context_result
        )

    awareness_result = awareness.query(user_id, trimmed)
    if awareness_result is not None:
        awareness_result["message"] = personality_engine.style_reply(
            user_id,
            awareness_result["message"],
        )
        return _finalize_turn(
            memory, user_id=user_id, text=trimmed, result=awareness_result
        )

    command = process_funet_command(
        user_id=user_id,
        text=trimmed,
        source=source,
        context=snapshot,
    )
    if command["action"] != "UNKNOWN":
        # Preserve Core HITL flag (e.g. CREATE_POST) when present.
        if "requires_confirmation" not in command:
            command["requires_confirmation"] = False
        command["message"] = personality_engine.style_reply(user_id, command["message"])
        awareness.pop_pending_proposal(user_id)
        funet_context_engine.pop_pending_proposal(user_id)
        return _finalize_turn(memory, user_id=user_id, text=trimmed, result=command)

    screen = snapshot.get("current_screen", "")
    reply = chat_engine.generate_funet_reply(
        user_id=user_id,
        message=trimmed,
        screen=screen,
        snapshot=snapshot,
    )
    return _finalize_turn(
        memory,
        user_id=user_id,
        text=trimmed,
        result=_conversation(personality_engine, user_id, reply),
    )


def _finalize_turn(
    memory: MemoryPersonalizationEngine | None,
    *,
    user_id: str,
    text: str,
    result: dict[str, Any],
) -> dict[str, Any]:
    """Record turn + light personalization — must stay O(1) on the hot path."""
    out = dict(result)
    action = str(out.get("action") or "UNKNOWN")
    message = str(out.get("message") or "")
    payload = dict(out.get("payload") or {})
    success = bool(out.get("success", True))

    if memory is not None:
        memory.record_turn(
            user_id,
            text=text,
            action=action,
            message=message,
            payload=payload,
            success=success,
        )
        message = memory.personalize_message(user_id, message, action=action)
        out["message"] = message
        payload.setdefault("memory_engine", True)
        out["payload"] = payload

    return out


def _conversation(
    personality_engine: PersonalityEngine,
    user_id: str,
    message: str,
) -> dict[str, Any]:
    return {
        "success": True,
        "action": "CONVERSATION",
        "message": personality_engine.style_reply(user_id, message),
        "payload": {},
        "requires_confirmation": False,
    }
