"""Étape 11 — Trust & Safety Engine."""

from __future__ import annotations

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import (
    memory_personalization_engine,
    trust_safety_suite,
)


def test_openapi_exposes_trust_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/trust/analyze",
        "/v1/jarvis/trust/risk",
        "/v1/jarvis/trust/content",
        "/v1/jarvis/trust/account",
        "/v1/jarvis/trust/conversation",
        "/v1/jarvis/trust/score",
        "/v1/jarvis/trust/incidents",
        "/v1/jarvis/trust/assist",
        "/v1/jarvis/trust/feedback",
    ):
        assert p in paths


def test_public_contract_lists_trust():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/trust/analyze" in joined


def test_analyze_clean_content():
    result = trust_safety_suite.analyze(
        user_id="t1",
        text="Bonjour FUNET, belle journée",
        consent_analyze=True,
    )
    assert result["success"] is True
    assert result["autoApplied"] is False
    assert result["riskLevel"] in ("none", "low")
    assert result["latencyMs"] is not None
    assert result["latencyMs"] < 200


def test_analyze_abuse_requires_confirmation_path():
    result = trust_safety_suite.analyze(
        user_id="t2",
        text="Ceci est une arnaque phishing mot de passe",
        consent_analyze=True,
    )
    assert result["riskLevel"] in ("medium", "high", "critical")
    assert result["autoApplied"] is False
    assert result["findings"]


def test_refuse_without_consent():
    result = trust_safety_suite.analyze(
        user_id="t3",
        text="secret",
        consent_analyze=False,
    )
    assert result["warnings"]
    assert result["payload"].get("authorized") is False


def test_conversation_no_body_in_incidents():
    trust_safety_suite.conversation_protect(
        user_id="t4",
        text="Message privé avec menace je vais te",
        consent_analyze=True,
    )
    incidents = trust_safety_suite.list_incidents(user_id="t4")
    blob = str(incidents)
    assert "Message privé" not in blob
    assert incidents["payload"].get("bodiesLogged") is False


def test_account_protection_graduated():
    result = trust_safety_suite.account_protect(
        user_id="t5",
        signals=[{"kind": "unusual_login"}],
        event_type="login",
    )
    assert result["findings"]
    assert "soft_challenge" in str(result["payload"].get("graduation") or [])
    assert result["autoApplied"] is False


def test_trust_score_advisory_only():
    result = trust_safety_suite.trust_score(user_id="t6", text="ok")
    assert result["trustScore"] is not None
    assert result["payload"].get("advisoryOnly") is True


def test_privacy_isolation_feedback():
    trust_safety_suite.record_feedback(
        user_id="alice_ts",
        kind="false_positive",
        accepted=True,
        consent_personalize=True,
    )
    alice = memory_personalization_engine.get_preferences("alice_ts")
    bob = memory_personalization_engine.get_preferences("bob_ts")
    assert alice.get("trust.known_good") is True
    assert bob.get("trust.known_good") is not True
