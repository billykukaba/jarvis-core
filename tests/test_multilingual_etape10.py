"""Étape 10 — Live Multilingual Engine + Polyglot Mode."""

from __future__ import annotations

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import (
    memory_personalization_engine,
    multilingual_suite,
)


def test_openapi_exposes_multilingual_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/multilingual/detect",
        "/v1/jarvis/multilingual/translate",
        "/v1/jarvis/multilingual/polyglot",
        "/v1/jarvis/multilingual/content",
        "/v1/jarvis/multilingual/voice",
        "/v1/jarvis/multilingual/prefs/get",
        "/v1/jarvis/multilingual/prefs/set",
        "/v1/jarvis/multilingual/assist",
        "/v1/jarvis/multilingual/feedback",
    ):
        assert p in paths


def test_public_contract_lists_multilingual():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/multilingual/translate" in joined


def test_detect_french_and_english():
    fr = multilingual_suite.detect(user_id="m1", text="Bonjour comment ça va merci")
    en = multilingual_suite.detect(user_id="m1", text="Hello how are you thanks")
    assert fr["detectedLocale"] == "fr"
    assert en["detectedLocale"] == "en"


def test_translate_ephemeral_by_default():
    result = multilingual_suite.translate(
        user_id="m2",
        text="Bonjour tout le monde",
        target_locale="en",
    )
    assert result["success"] is True
    assert result["translatedText"]
    assert result["ephemeral"] is True
    assert result["autoApplied"] is False
    assert result["latencyMs"] is not None
    assert result["latencyMs"] < 200


def test_polyglot_language_switch():
    sid = "poly_session_1"
    multilingual_suite.polyglot_turn(
        user_id="m3",
        session_id=sid,
        text="Bonjour les amis",
        target_locale="en",
    )
    second = multilingual_suite.polyglot_turn(
        user_id="m3",
        session_id=sid,
        text="Hello friends how are you",
        target_locale="fr",
    )
    assert second["payload"].get("switched") is True
    assert "en" in (second["payload"].get("sessionLocales") or [])


def test_content_and_voice():
    content = multilingual_suite.content_translate(
        user_id="m4",
        text="Nouvelle publication FUNET",
        surface="post",
        target_locale="en",
    )
    assert content["translatedText"]
    voice = multilingual_suite.voice_translate(
        user_id="m4",
        text="Bonjour",
        target_locale="en",
    )
    assert voice["payload"].get("ttsText")
    assert "speech_to_text" in (voice["payload"].get("pipeline") or [])


def test_prefs_require_consent_and_isolate():
    denied = multilingual_suite.set_prefs(
        user_id="alice_ml",
        primary_locale="en",
        secondary_locales=["es"],
        display_mode="auto",
        consent_store_prefs=False,
    )
    assert denied["payload"].get("stored") is False

    multilingual_suite.set_prefs(
        user_id="alice_ml",
        primary_locale="en",
        secondary_locales=["es"],
        display_mode="side_by_side",
        consent_store_prefs=True,
    )
    multilingual_suite.set_prefs(
        user_id="bob_ml",
        primary_locale="fr",
        secondary_locales=["ln"],
        display_mode="on_demand",
        consent_store_prefs=True,
    )
    alice = memory_personalization_engine.get_preferences("alice_ml")
    bob = memory_personalization_engine.get_preferences("bob_ml")
    assert alice.get("multilingual.primary") == "en"
    assert bob.get("multilingual.primary") == "fr"
    assert alice.get("multilingual.primary") != bob.get("multilingual.primary")


def test_no_persist_without_consent():
    result = multilingual_suite.translate(
        user_id="m5",
        text="Secret message",
        target_locale="en",
        consent_persist_translation=False,
    )
    assert result["ephemeral"] is True
    assert result["payload"].get("persisted") is False
