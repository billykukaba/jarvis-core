"""Étape 15 — Context Memory Engine (extends MemoryPersonalizationEngine)."""

from __future__ import annotations

from app.jarvis_core.core_engine import process_jarvis_core
from app.main import create_app
from app.memory_personalization.engine import MemoryPersonalizationEngine
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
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


def test_openapi_exposes_context_memory_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/memory/{user_id}/search",
        "/v1/jarvis/memory/{user_id}/items",
        "/v1/jarvis/memory/{user_id}/forget",
        "/v1/jarvis/memory/{user_id}/layers",
        "/v1/jarvis/memory/{user_id}/resolve",
        "/v1/jarvis/memory/{user_id}/assist",
    ):
        assert p in paths


def test_public_contract_lists_context_memory():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/memory/{userId}/search" in joined


def test_reply_to_lui_uses_last_contact():
    mem = MemoryPersonalizationEngine()
    mem.record_turn(
        "u15a",
        text="cherche Jean",
        action="SEARCH_USER",
        message="Je recherche Jean.",
        payload={"query": "Jean"},
        success=True,
    )
    result = _turn("u15a", "réponds-lui", memory=mem)
    assert result["action"] == "SEARCH_USER"
    assert result["payload"].get("query") == "Jean"
    assert result["payload"].get("kind") == "reply_to_contact"


def test_continue_uses_last_action():
    mem = MemoryPersonalizationEngine()
    mem.record_turn(
        "u15b",
        text="ouvre flow",
        action="OPEN_FLOW",
        message="J'ouvre Flow.",
        success=True,
    )
    result = _turn("u15b", "continue", memory=mem)
    assert result["action"] == "OPEN_FLOW"
    assert result["payload"].get("kind") == "continue"


def test_preference_mode_sombre():
    mem = MemoryPersonalizationEngine()
    result = _turn(
        "u15c",
        "Je préfère toujours le mode sombre.",
        memory=mem,
    )
    assert result["action"] == "CONVERSATION"
    assert mem.get_preference("u15c", "theme") == "dark"


def test_search_memory_semantic():
    mem = MemoryPersonalizationEngine()
    mem.remember("u15d", "J'aime le mode sombre le soir", kind="note")
    mem.remember("u15d", "Aller sur Fusion chaque vendredi", kind="note")
    data = mem.search_memory("u15d", "sombre")
    assert data["success"] is True
    assert data["results"]
    assert data["autoApplied"] is False
    assert data["latencyMs"] is not None
    assert data["latencyMs"] < 100


def test_forget_and_list():
    mem = MemoryPersonalizationEngine()
    note = mem.remember("u15e", "note à oublier", kind="note")
    items = mem.list_items("u15e")
    assert any(i.get("id") == note["id"] for i in items)
    forgotten = mem.forget_item("u15e", note["id"])
    assert forgotten["ok"] is True
    items2 = mem.list_items("u15e", kind="note")
    assert not any(i.get("id") == note["id"] for i in items2)


def test_layer_disable_short():
    mem = MemoryPersonalizationEngine()
    mem.set_layer_enabled("u15f", "short", False)
    mem.record_turn(
        "u15f",
        text="ouvre chat",
        action="OPEN_CHAT",
        message="ok",
        success=True,
    )
    ctx = mem.get_context("u15f")
    assert ctx["lastAction"] is None
    assert ctx["layers"]["short"] is False


def test_user_isolation_search():
    mem = MemoryPersonalizationEngine()
    mem.remember("alice15", "secret alice sombre", kind="note")
    bob = mem.search_memory("bob15", "sombre")
    assert not any("alice" in str(r.get("text") or "") for r in bob["results"])


def test_no_invented_memory():
    mem = MemoryPersonalizationEngine()
    data = mem.search_memory("u15g", "xyzabc_nonexistent_memory_token")
    assert data["results"] == []
    assert data["payload"].get("invented") is False


def test_analyze_context_assist():
    data = memory_personalization_engine.analyze_context("u15h", "où suis-je")
    assert data["success"] is True
    assert "context" in data
    assert data["autoApplied"] is False
