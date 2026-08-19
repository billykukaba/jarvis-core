"""Étape 2 — Memory & Personalization Engine."""

from __future__ import annotations

import asyncio

from app.jarvis_core.core_engine import process_jarvis_core
from app.main import create_app
from app.memory_personalization.engine import MemoryPersonalizationEngine
from app.memory_personalization.router import (
    delete_preference,
    get_memory_context,
    get_preferences,
    put_preference,
    remember,
    wipe_memory,
)
from app.memory_personalization.schemas import (
    MemoryPreferenceRequest,
    MemoryRememberRequest,
)
from app.services.engine_registry import (
    chat_engine,
    context_engine,
    funet_realtime_awareness,
    memory_personalization_engine,
    official_knowledge_base,
    personality_engine,
)


def _turn(user_id: str, text: str, context: dict | None = None, memory=None):
    return process_jarvis_core(
        user_id=user_id,
        text=text,
        context=context or {},
        chat_engine=chat_engine,
        personality_engine=personality_engine,
        awareness=funet_realtime_awareness,
        funet_context_engine=context_engine,
        official_knowledge=official_knowledge_base,
        memory=memory or MemoryPersonalizationEngine(),
    )


def test_short_term_return_previous_screen():
    mem = MemoryPersonalizationEngine()
    mem.update_context_from_snapshot("u_stm", {"current_screen": "home"})
    mem.update_context_from_snapshot("u_stm", {"current_screen": "chat"})
    # Now previous=home, current=chat
    result = _turn(
        "u_stm",
        "Retourne là où j'étais.",
        context={"current_screen": "chat"},
        memory=mem,
    )
    assert result["success"] is True
    assert result["action"] == "OPEN_HOME"
    assert result["payload"].get("kind") == "return_previous"


def test_short_term_open_last_action():
    mem = MemoryPersonalizationEngine()
    mem.record_turn(
        "u_last",
        text="Ouvre Flow",
        action="OPEN_FLOW",
        message="J'ouvre Flow.",
        success=True,
    )
    result = _turn("u_last", "Ouvre le dernier", memory=mem)
    assert result["action"] == "OPEN_FLOW"
    assert result["payload"].get("kind") == "open_last_action"


def test_preferences_crud_isolated():
    mem = MemoryPersonalizationEngine()
    mem.set_preference("alice", "theme", "dark")
    mem.set_preference("bob", "theme", "light")
    assert mem.get_preference("alice", "theme") == "dark"
    assert mem.get_preference("bob", "theme") == "light"
    mem.delete_preference("alice", "theme")
    assert mem.get_preference("alice", "theme") is None
    assert mem.get_preference("bob", "theme") == "light"


def test_multi_user_no_leak():
    mem = MemoryPersonalizationEngine()
    mem.record_turn(
        "user_a",
        text="Ouvre Chat",
        action="OPEN_CHAT",
        message="ok",
        success=True,
    )
    mem.remember("user_a", "secret note A")
    ctx_b = mem.get_context("user_b")
    assert ctx_b["lastAction"] is None
    assert ctx_b["recentTurns"] == []
    assert mem.get_summary("user_b")["notesCount"] == 0


def test_memory_question_top_screen():
    mem = MemoryPersonalizationEngine()
    for _ in range(5):
        mem.ingest_event("u_q", event_type="screen_open", screen="flow")
    mem.ingest_event("u_q", event_type="screen_open", screen="home")
    result = _turn("u_q", "Quelle page j'utilise le plus ?", memory=mem)
    assert result["action"] == "CONVERSATION"
    assert "flow" in result["message"].lower()


def test_memory_question_last_action_and_resume():
    mem = MemoryPersonalizationEngine()
    mem.record_turn(
        "u_resume",
        text="Ouvre Fusion",
        action="OPEN_FUSION",
        message="J'ouvre Fusion.",
        success=True,
    )
    last = _turn("u_resume", "Quelle est ma dernière action ?", memory=mem)
    assert "OPEN_FUSION" in last["message"]
    resume = _turn("u_resume", "Rappelle-moi ce que je faisais.", memory=mem)
    assert "fusion" in resume["message"].lower() or "OPEN_FUSION" in resume["message"]


def test_wipe_user_forgets_all():
    mem = MemoryPersonalizationEngine()
    mem.set_preference("u_wipe", "theme", "dark")
    mem.record_turn(
        "u_wipe",
        text="Ouvre Home",
        action="OPEN_HOME",
        message="ok",
        success=True,
    )
    mem.wipe_user("u_wipe")
    assert mem.get_preferences("u_wipe") == {}
    assert mem.get_context("u_wipe")["lastAction"] is None


def test_personalize_conversation_with_topic():
    mem = MemoryPersonalizationEngine()
    mem.ingest_event("u_pers", event_type="content_view", topic="technologie")
    styled = mem.personalize_message(
        "u_pers",
        "Voici les publications.",
        action="CONVERSATION",
    )
    assert "technologie" in styled.lower()
    # Navigation stays short
    nav = mem.personalize_message("u_pers", "J'ouvre Home.", action="OPEN_HOME")
    assert nav == "J'ouvre Home."


def test_public_memory_api_mounted():
    paths = set(create_app().openapi()["paths"])
    assert "/v1/jarvis/memory/{user_id}/context" in paths
    assert "/v1/jarvis/memory/{user_id}/preferences" in paths
    assert "/v1/jarvis/memory/{user_id}/event" in paths
    assert "/v1/jarvis/memory/{user_id}" in paths


def test_public_memory_api_handlers():
    uid = "u_api_mem"
    memory_personalization_engine.wipe_user(uid)

    asyncio.run(
        put_preference(uid, MemoryPreferenceRequest(key="theme", value="dark"))
    )
    prefs = asyncio.run(get_preferences(uid))
    assert prefs["preferences"]["theme"] == "dark"

    asyncio.run(
        remember(uid, MemoryRememberRequest(text="Note utile pour plus tard"))
    )
    ctx = asyncio.run(get_memory_context(uid))
    assert ctx.userId == uid
    assert ctx.preferences.get("theme") == "dark"

    asyncio.run(delete_preference(uid, "theme"))
    prefs2 = asyncio.run(get_preferences(uid))
    assert "theme" not in prefs2["preferences"]

    asyncio.run(wipe_memory(uid))
    ctx2 = asyncio.run(get_memory_context(uid))
    assert ctx2.preferences == {}
    assert ctx2.lastAction is None


def test_core_turn_records_memory_flag():
    mem = MemoryPersonalizationEngine()
    result = _turn(
        "u_flag",
        "Ouvre Chat",
        context={"current_screen": "home"},
        memory=mem,
    )
    assert result["action"] == "OPEN_CHAT"
    assert result["payload"].get("memory_engine") is True
    assert mem.get_context("u_flag")["lastAction"] == "OPEN_CHAT"
