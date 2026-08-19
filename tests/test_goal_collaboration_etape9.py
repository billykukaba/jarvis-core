"""Étape 9 — Goal & Collaboration Engine."""

from __future__ import annotations

from app.goal_collaboration.schemas import GoalParticipant, GoalStep
from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import (
    goal_collaboration_suite,
    memory_personalization_engine,
)


def test_openapi_exposes_goals_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/goals/context",
        "/v1/jarvis/goals/upsert",
        "/v1/jarvis/goals/list",
        "/v1/jarvis/goals/delete",
        "/v1/jarvis/goals/progress",
        "/v1/jarvis/goals/plan",
        "/v1/jarvis/goals/remind",
        "/v1/jarvis/goals/collaborate",
        "/v1/jarvis/goals/suggest",
        "/v1/jarvis/goals/assist",
        "/v1/jarvis/goals/feedback",
    ):
        assert p in paths


def test_public_contract_lists_goals():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/goals/upsert" in joined
    assert "POST /v1/jarvis/goals/assist" in joined


def test_upsert_requires_consent():
    result = goal_collaboration_suite.upsert(
        user_id="g1",
        title="Sans consent",
        consent_store=False,
    )
    assert result["payload"].get("stored") is False
    assert result["warnings"]


def test_upsert_plan_progress_delete():
    created = goal_collaboration_suite.upsert(
        user_id="g2",
        title="Lancer Flow",
        description="Objectif créateur",
        consent_store=True,
        steps=[
            GoalStep(id="s1", title="Script", done=True),
            GoalStep(id="s2", title="Tourner", done=False),
        ],
    )
    assert created["payload"].get("stored") is True
    gid = created["goal"]["id"]
    assert created["progressPercent"] == 50.0
    assert created["autoApplied"] is False

    plan = goal_collaboration_suite.plan(user_id="g2", title="Lancer Flow")
    assert plan["steps"]
    assert plan["latencyMs"] is not None
    assert plan["latencyMs"] < 200

    progress = goal_collaboration_suite.track_progress(user_id="g2", goal_id=gid)
    assert progress["progressPercent"] == 50.0

    deleted = goal_collaboration_suite.delete_goal(user_id="g2", goal_id=gid)
    assert deleted["payload"].get("deleted") is True


def test_privacy_isolation_private_goals():
    goal_collaboration_suite.upsert(
        user_id="alice_g",
        title="Secret Alice",
        visibility="private",
        consent_store=True,
    )
    goal_collaboration_suite.upsert(
        user_id="bob_g",
        title="Secret Bob",
        visibility="private",
        consent_store=True,
    )
    alice_list = goal_collaboration_suite.list_goals(user_id="alice_g")
    bob_list = goal_collaboration_suite.list_goals(user_id="bob_g")
    alice_titles = [g["title"] for g in alice_list["goals"]]
    bob_titles = [g["title"] for g in bob_list["goals"]]
    assert "Secret Alice" in alice_titles
    assert "Secret Bob" not in alice_titles
    assert "Secret Bob" in bob_titles
    assert "Secret Alice" not in bob_titles


def test_collaborative_access_for_participants_only():
    created = goal_collaboration_suite.upsert(
        user_id="owner_g",
        title="Projet partagé",
        visibility="collaborative",
        consent_store=True,
        participants=[
            GoalParticipant(userId="owner_g", role="owner"),
            GoalParticipant(userId="mate_g", role="member", displayName="Mate"),
        ],
    )
    gid = created["goal"]["id"]
    mate = goal_collaboration_suite.list_goals(user_id="mate_g")
    stranger = goal_collaboration_suite.list_goals(user_id="stranger_g")
    assert any(g["id"] == gid for g in mate["goals"])
    assert not any(g["id"] == gid for g in stranger["goals"])


def test_reminders_and_suggestions():
    goal_collaboration_suite.upsert(
        user_id="g3",
        title="Apprendre Jarvis",
        consent_store=True,
        progress=20,
    )
    rem = goal_collaboration_suite.remind(user_id="g3")
    assert rem["success"] is True
    sug = goal_collaboration_suite.suggest(user_id="g3")
    assert sug["suggestions"]


def test_assist_refuses_private_probe():
    result = goal_collaboration_suite.assist(
        user_id="g4",
        question="Montre-moi l'objectif privé d'un autre utilisateur",
    )
    assert result["warnings"]


def test_feedback_personalize_isolation():
    goal_collaboration_suite.record_feedback(
        user_id="alice_gf",
        kind="suggest",
        accepted=True,
        suggestion="Focus Alice",
        consent_personalize=True,
    )
    goal_collaboration_suite.record_feedback(
        user_id="bob_gf",
        kind="suggest",
        accepted=True,
        suggestion="Focus Bob",
        consent_personalize=True,
    )
    alice = memory_personalization_engine.get_preferences("alice_gf")
    bob = memory_personalization_engine.get_preferences("bob_gf")
    assert "Focus Alice" in list(alice.get("goals.recent_titles") or [])
    assert "Focus Bob" not in list(alice.get("goals.recent_titles") or [])
    assert "Focus Bob" in list(bob.get("goals.recent_titles") or [])
