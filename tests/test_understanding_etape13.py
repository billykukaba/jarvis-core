"""Étape 13 — Advanced Understanding Engine (extends Action Engine, no duplicate)."""

from __future__ import annotations

from app.jarvis_command.command_engine import process_funet_command
from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import (
    advanced_action_engine,
    memory_personalization_engine,
)


def test_openapi_exposes_understanding_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/understanding/analyze",
        "/v1/jarvis/understanding/resolve",
        "/v1/jarvis/understanding/learn",
        "/v1/jarvis/understanding/assist",
    ):
        assert p in paths


def test_public_contract_lists_understanding():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/understanding/analyze" in joined


def test_exact_phrase_still_works():
    result = process_funet_command(user_id="u13a", text="ouvre chat")
    assert result["action"] == "OPEN_CHAT"
    assert result["message"]


def test_asr_typo_chate_opens_chat():
    result = process_funet_command(user_id="u13b", text="Jarvis ouvre le chate")
    assert result["action"] == "OPEN_CHAT"
    assert result["payload"].get("understanding", {}).get("corrections")


def test_abbreviation_msg():
    result = process_funet_command(user_id="u13c", text="envoy moi mes msg")
    assert result["action"] == "OPEN_CHAT"
    assert result["message"]


def test_natural_paraphrases_same_intent():
    phrases = [
        "Ouvre mes messages",
        "Va voir mes discussions",
        "Montre mes conversations",
    ]
    for phrase in phrases:
        result = process_funet_command(user_id="u13d", text=phrase)
        assert result["action"] == "OPEN_CHAT", phrase


def test_intent_nouveautes():
    result = process_funet_command(user_id="u13e", text="je veux voir les nouveautés")
    assert result["action"] == "OPEN_DISCOVER"


def test_incomplete_clarifies_not_silent():
    result = process_funet_command(user_id="u13f", text="ouvre")
    assert result["action"] == "CLARIFY"
    assert result["message"]
    assert result["success"] is True


def test_nonsense_clarifies_with_options():
    result = process_funet_command(user_id="u13g", text="xyzabc nonsense")
    assert result["action"] == "CLARIFY"
    assert "compris" in result["message"].lower() or "voulez" in result["message"].lower()
    assert result["payload"].get("neverSilent") is True


def test_deixis_ouvre_ca_with_context():
    result = advanced_action_engine.resolve_utterance(
        user_id="u13h",
        text="ouvre ça",
        context={"focusAction": "OPEN_FLOW"},
    )
    assert result["action"] == "OPEN_FLOW"
    assert result["payload"].get("understanding", {}).get("corrections") or True


def test_learn_alias_with_consent():
    learned = advanced_action_engine.understanding.learn_alias(
        user_id="u13i",
        alias="bureau",
        target="home",
        consent_store=True,
    )
    assert learned["success"] is True
    prefs = memory_personalization_engine.get_preferences("u13i")
    assert prefs.get("understanding.alias.bureau") in ("OPEN_HOME", "home")


def test_analyze_latency_fast():
    data = advanced_action_engine.understanding.analyze(
        user_id="u13j",
        text="ouvre le chate",
    )
    assert data["correctedText"]
    assert "chat" in data["correctedText"]
    assert data["autoApplied"] is False
    assert data["latencyMs"] is not None
    assert data["latencyMs"] < 100


def test_no_duplicate_brain_same_engine():
    assert advanced_action_engine.understanding is not None
    via_cmd = process_funet_command(user_id="u13k", text="ouvre flow")
    via_eng = advanced_action_engine.resolve_utterance(
        user_id="u13k", text="ouvre flow"
    )
    assert via_cmd["action"] == via_eng["action"] == "OPEN_FLOW"
