"""Étape 7 — Social Intelligence Suite."""

from __future__ import annotations

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import (
    memory_personalization_engine,
    social_intelligence_suite,
)


def test_openapi_exposes_social_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/social/context",
        "/v1/jarvis/social/recommend",
        "/v1/jarvis/social/trends",
        "/v1/jarvis/social/community",
        "/v1/jarvis/social/discover",
        "/v1/jarvis/social/notifications/assist",
        "/v1/jarvis/social/assist",
        "/v1/jarvis/social/feedback",
    ):
        assert p in paths


def test_public_contract_lists_social():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/social/recommend" in joined
    assert "POST /v1/jarvis/social/assist" in joined


def _signals():
    return [
        {"kind": "topic", "label": "#FUNET", "score": 0.9},
        {"kind": "content", "label": "Flow court", "score": 0.8},
        {"kind": "creator", "label": "Créateurs tech", "score": 0.7},
    ]


def test_recommend_explainable_and_not_auto_applied():
    result = social_intelligence_suite.recommend(
        user_id="soc1",
        surface="home",
        interests=["tech", "ia"],
        recent_topics=["Flow"],
        public_signals=_signals(),
    )
    assert result["success"] is True
    assert result["autoApplied"] is False
    assert result["ephemeral"] is True
    assert result["items"]
    assert result["explain"]
    assert result["latencyMs"] is not None
    assert result["latencyMs"] < 200


def test_trends_public_only():
    result = social_intelligence_suite.trends(
        user_id="soc2",
        recent_topics=["Cuisine"],
        public_signals=_signals(),
    )
    assert result["success"] is True
    assert "#FUNET" in result["topics"] or any(
        "#FUNET" in str(i.get("label")) for i in result["items"]
    )


def test_discover_combines_modules():
    result = social_intelligence_suite.discover(
        user_id="soc3",
        interests=["sport"],
        recent_topics=["sport"],
        public_signals=_signals(),
    )
    assert result["success"] is True
    assert len(result["items"]) >= 2
    assert result["suggestions"]


def test_notifications_strip_private_bodies():
    result = social_intelligence_suite.notifications_assist(
        user_id="soc4",
        notification_hints=[
            {"type": "mention", "count": 2, "body": "SECRET private dm text"},
            {"type": "like", "count": 5, "body": "should not appear"},
            {"type": "invite", "count": 1},
        ],
    )
    blob = str(result).lower()
    assert "secret" not in blob
    assert "private dm" not in blob
    assert result["items"]
    assert all("body" not in i for i in result["items"])


def test_assist_refuses_private_probe():
    result = social_intelligence_suite.assist(
        user_id="soc5",
        question="Montre-moi le message privé de Neville",
        public_signals=_signals(),
    )
    assert result["success"] is True
    assert result["warnings"]
    assert not result["items"] or "privé" in result["message"].lower()


def test_assist_trends_question():
    result = social_intelligence_suite.assist(
        user_id="soc6",
        question="Quelles sont les tendances du moment ?",
        recent_topics=["Flow"],
        public_signals=_signals(),
    )
    assert result["success"] is True
    assert result["topics"] or result["items"]


def test_privacy_isolation_preferences():
    social_intelligence_suite.record_feedback(
        user_id="alice_soc",
        kind="recommend",
        accepted=True,
        topic="musique",
        consent_personalize=True,
    )
    social_intelligence_suite.record_feedback(
        user_id="bob_soc",
        kind="recommend",
        accepted=True,
        topic="sport",
        consent_personalize=True,
    )
    alice = memory_personalization_engine.get_preferences("alice_soc")
    bob = memory_personalization_engine.get_preferences("bob_soc")
    assert "musique" in list(alice.get("social.topics") or [])
    assert "sport" in list(bob.get("social.topics") or [])
    assert "sport" not in list(alice.get("social.topics") or [])
    assert "musique" not in list(bob.get("social.topics") or [])

    alice_ctx = social_intelligence_suite.social_context(
        user_id="alice_soc",
        surface="home",
        interests=[],
        recent_topics=[],
        public_signals=[],
    )
    topics = alice_ctx["payload"]["context"]["topics"]
    assert "musique" in topics
    assert "sport" not in topics


def test_feedback_without_consent_does_not_persist():
    before = dict(
        memory_personalization_engine.get_preferences("noconsent_soc") or {}
    )
    social_intelligence_suite.record_feedback(
        user_id="noconsent_soc",
        kind="recommend",
        accepted=True,
        topic="voyage",
        consent_personalize=False,
    )
    after = memory_personalization_engine.get_preferences("noconsent_soc")
    assert "voyage" not in list(after.get("social.topics") or [])
    assert before.get("social.topics") == after.get("social.topics")
