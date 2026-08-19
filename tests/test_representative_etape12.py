"""Étape 12 — AI Representative Mode."""

from __future__ import annotations

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import (
    memory_personalization_engine,
    representative_suite,
)


def test_openapi_exposes_representative_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/representative/permissions",
        "/v1/jarvis/representative/permissions/grant",
        "/v1/jarvis/representative/permissions/revoke",
        "/v1/jarvis/representative/propose",
        "/v1/jarvis/representative/delegate",
        "/v1/jarvis/representative/run",
        "/v1/jarvis/representative/interrupt",
        "/v1/jarvis/representative/explain",
        "/v1/jarvis/representative/assist",
        "/v1/jarvis/representative/feedback",
    ):
        assert p in paths


def test_public_contract_lists_representative():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/representative/propose" in joined


def test_grant_and_propose():
    representative_suite.grant_permission(
        user_id="r12_a",
        permission_key="draft_reply",
        level="propose",
        granted=True,
        consent_store=True,
    )
    result = representative_suite.propose(
        user_id="r12_a",
        permission_key="draft_reply",
        title="Réponse",
        description="Proposition test",
        surface="me",
    )
    assert result["success"] is True
    assert result["autoApplied"] is False
    assert result["proposal"]
    assert result["requiresConfirmation"] is True
    assert result["latencyMs"] is not None
    assert result["latencyMs"] < 200


def test_no_action_without_permission():
    representative_suite.revoke_permission(
        user_id="r12_b", permission_key="publish_post"
    )
    result = representative_suite.propose(
        user_id="r12_b",
        permission_key="publish_post",
        title="Publier",
    )
    assert "permission_denied" in (result.get("warnings") or [])
    assert result["autoApplied"] is False


def test_run_blocked_without_confirmation():
    representative_suite.grant_permission(
        user_id="r12_c",
        permission_key="open_home",
        level="assist",
        granted=True,
        consent_store=True,
    )
    result = representative_suite.run_task(
        user_id="r12_c",
        permission_key="open_home",
        title="Accueil",
        auto_execute=False,
        user_confirmed=False,
    )
    assert result["autoApplied"] is False
    assert result["payload"].get("executed") is False
    assert "requires_confirmation" in str(result.get("warnings") or [])


def test_run_with_confirmation_host_only():
    representative_suite.grant_permission(
        user_id="r12_d",
        permission_key="open_home",
        level="assist",
        granted=True,
        consent_store=True,
    )
    result = representative_suite.run_task(
        user_id="r12_d",
        permission_key="open_home",
        title="Accueil",
        user_confirmed=True,
    )
    assert result["tasks"]
    assert result["autoApplied"] is False
    assert result["payload"].get("executed") is False
    assert result["payload"].get("hostAction")


def test_interrupt_immediate():
    representative_suite.grant_permission(
        user_id="r12_e",
        permission_key="open_home",
        level="auto",
        granted=True,
        consent_store=True,
    )
    run = representative_suite.run_task(
        user_id="r12_e",
        permission_key="open_home",
        title="Accueil",
        auto_execute=True,
        user_confirmed=True,
    )
    tid = (run.get("tasks") or [{}])[0].get("id")
    result = representative_suite.interrupt(user_id="r12_e", task_id=tid)
    assert result["interrupted"] is True
    assert result["autoApplied"] is False


def test_delegation_revocable_via_permission():
    representative_suite.grant_permission(
        user_id="r12_f",
        permission_key="schedule_reminder",
        level="assist",
        granted=True,
        consent_store=True,
    )
    d = representative_suite.delegate(
        user_id="r12_f",
        permission_key="schedule_reminder",
        title="Rappel",
    )
    assert d["tasks"]
    representative_suite.revoke_permission(
        user_id="r12_f", permission_key="schedule_reminder"
    )
    blocked = representative_suite.delegate(
        user_id="r12_f",
        permission_key="schedule_reminder",
        title="Rappel 2",
    )
    assert "permission_denied" in (blocked.get("warnings") or [])


def test_explain_clear():
    result = representative_suite.explain(
        user_id="r12_g",
        permission_key="draft_reply",
        surface="me",
    )
    assert result["explain"]
    assert result["autoApplied"] is False


def test_privacy_isolation_feedback():
    representative_suite.record_feedback(
        user_id="alice_rep",
        kind="propose",
        accepted=True,
        consent_personalize=True,
    )
    alice = memory_personalization_engine.get_preferences("alice_rep")
    bob = memory_personalization_engine.get_preferences("bob_rep")
    assert alice.get("representative.tone") == "utile"
    assert bob.get("representative.tone") != "utile"
