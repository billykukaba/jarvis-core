"""Étape 14 — Intent Understanding Engine (extends Action path, no duplicate)."""

from __future__ import annotations

from app.jarvis_command.command_engine import process_funet_command
from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import (
    advanced_action_engine,
    memory_personalization_engine,
)


def test_openapi_exposes_intent_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/intent/classify",
        "/v1/jarvis/intent/resolve",
        "/v1/jarvis/intent/learn",
        "/v1/jarvis/intent/assist",
    ):
        assert p in paths


def test_public_contract_lists_intent():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/intent/classify" in joined


def test_simple_nav_intents():
    cases = {
        "ouvre home": "OPEN_HOME",
        "ouvre chat": "OPEN_CHAT",
        "ouvre flow": "OPEN_FLOW",
        "ouvre fusion": "OPEN_FUSION",
        "ouvre moi": "OPEN_ME",
    }
    for phrase, action in cases.items():
        result = process_funet_command(user_id="i14a", text=phrase)
        assert result["action"] == action, phrase
        assert result["payload"].get("intent")


def test_synonym_intents_chat():
    for phrase in (
        "Montre-moi mes messages",
        "Va voir mes discussions",
        "Mes conversations",
        "Je veux répondre à quelqu'un",
    ):
        result = process_funet_command(user_id="i14b", text=phrase)
        assert result["action"] == "OPEN_CHAT", phrase


def test_synonym_intents_flow():
    for phrase in (
        "lance une vidéo",
        "ouvre Flow",
        "montre-moi les vidéos",
        "je veux regarder",
    ):
        result = process_funet_command(user_id="i14c", text=phrase)
        assert result["action"] == "OPEN_FLOW", phrase


def test_publish_intent():
    result = process_funet_command(user_id="i14d", text="Je veux publier quelque chose")
    assert result["action"] in {"CREATE_POST", "CLARIFY"}
    assert result["message"]


def test_asr_typo_still_intent():
    result = process_funet_command(user_id="i14e", text="Jarvis ouvre le chate")
    assert result["action"] == "OPEN_CHAT"


def test_multi_intent_plan():
    result = advanced_action_engine.resolve_utterance(
        user_id="i14f",
        text="Jarvis ouvre mes messages et répond à Jean",
    )
    intent = result["payload"].get("intent") or {}
    assert intent.get("multiIntent") is True
    assert result["action"] == "OPEN_CHAT"
    plan = intent.get("plan") or []
    assert len(plan) >= 2
    assert plan[0]["actionId"] == "OPEN_CHAT"
    assert plan[1]["actionId"] == "SEARCH_USER"
    assert result["payload"].get("plannedActions")


def test_context_flow_live_medium_confirm():
    result = advanced_action_engine.resolve_utterance(
        user_id="i14g",
        text="ouvre le live",
        context={"current_screen": "flow"},
    )
    assert result["action"] in {"OPEN_FUSION", "CLARIFY"}
    if result["action"] == "OPEN_FUSION":
        assert result.get("requires_confirmation") is True


def test_intent_pref_learn():
    learned = advanced_action_engine.intent.learn_preference(
        user_id="i14h",
        alias="mes videos",
        target="flow",
        consent_store=True,
    )
    assert learned["success"] is True
    prefs = memory_personalization_engine.get_preferences("i14h")
    assert prefs.get("intent.alias.mes videos") == "OPEN_FLOW"
    result = process_funet_command(user_id="i14h", text="mes videos")
    assert result["action"] == "OPEN_FLOW"


def test_classify_latency():
    data = advanced_action_engine.intent.classify(
        user_id="i14i",
        text="ouvre chat",
        corrected_text="ouvre chat",
    )
    assert data["primaryIntent"]["actionId"] == "OPEN_CHAT"
    assert data["latencyMs"] is not None
    assert data["latencyMs"] < 100
    assert data["autoApplied"] is False


def test_no_duplicate_same_engine():
    assert advanced_action_engine.intent is not None
    assert advanced_action_engine.understanding is not None
    a = process_funet_command(user_id="i14j", text="ouvre flow")
    b = advanced_action_engine.resolve_utterance(user_id="i14j", text="ouvre flow")
    assert a["action"] == b["action"] == "OPEN_FLOW"
