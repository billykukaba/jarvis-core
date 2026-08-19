"""Étape 20 — Goal & Task Planning Engine (extends goal_collaboration)."""

from __future__ import annotations

import time

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import goal_collaboration_suite


def test_openapi_exposes_planning_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/goals/understand",
        "/v1/jarvis/goals/validate",
        "/v1/jarvis/goals/run/start",
        "/v1/jarvis/goals/run/status",
        "/v1/jarvis/goals/run/pause",
        "/v1/jarvis/goals/run/resume",
        "/v1/jarvis/goals/run/interrupt",
        "/v1/jarvis/goals/run/advance",
        "/v1/jarvis/goals/run/recover",
        "/v1/jarvis/goals/conflicts",
    ):
        assert p in paths


def test_public_contract_lists_planning():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/goals/run/start" in joined
    assert "POST /v1/jarvis/goals/conflicts" in joined


def test_1_simple_goal_plan_execute_verify():
    uid = "e20_simple"
    plan = goal_collaboration_suite.plan(
        user_id=uid,
        title="Préparer un rappel",
        description="étape simple",
    )
    assert len(plan["steps"]) >= 5
    assert plan["autoApplied"] is False

    started = goal_collaboration_suite.start_run(
        user_id=uid,
        title="Préparer un rappel",
        description="étape simple",
        steps=plan["steps"],
        force=True,
    )
    assert started["success"] is True
    run_id = (started.get("payload") or {}).get("runId")
    assert run_id

    advanced = goal_collaboration_suite.advance_run(
        user_id=uid,
        run_id=run_id,
        confirm=True,
        host_result={"success": True},
    )
    assert advanced["success"] is True
    assert (advanced.get("payload") or {}).get("done", 0) >= 1
    assert advanced["autoApplied"] is False


def test_2_complex_fusion_decomposition():
    uid = "e20_complex"
    plan = goal_collaboration_suite.plan(
        user_id=uid,
        title="Organiser une Fusion avec mes amis ce soir",
        description="Salon vidéo",
        context={"when": "ce soir", "participants": ["a", "b"]},
    )
    steps = plan["steps"]
    assert len(steps) >= 5
    ids = {s["id"] for s in steps}
    for s in steps:
        for dep in s.get("dependsOn") or []:
            assert dep in ids
    # Order: first task has no deps
    assert not (steps[0].get("dependsOn") or [])
    assert any(s.get("requiresConfirmation") for s in steps)


def test_3_interrupt_stops_future():
    uid = "e20_stop"
    started = goal_collaboration_suite.start_run(
        user_id=uid,
        title="Organiser une Fusion avec amis ce soir",
        force=True,
    )
    run_id = started["payload"]["runId"]
    goal_collaboration_suite.advance_run(
        user_id=uid, run_id=run_id, confirm=True, host_result={"success": True}
    )
    stopped = goal_collaboration_suite.interrupt_run(user_id=uid, run_id=run_id)
    assert stopped["payload"]["state"] == "cancelled"
    pending = [
        t
        for t in stopped["steps"]
        if t.get("status") in {"pending", "ready", "running"}
    ]
    assert not pending
    completed = [t for t in stopped["steps"] if t.get("status") == "completed"]
    assert completed  # already done kept


def test_4_pause_resume_no_rerun():
    uid = "e20_pause"
    started = goal_collaboration_suite.start_run(
        user_id=uid,
        title="Organiser une Fusion avec amis ce soir",
        force=True,
    )
    run_id = started["payload"]["runId"]
    goal_collaboration_suite.advance_run(
        user_id=uid, run_id=run_id, confirm=True, host_result={"success": True}
    )
    done_before = goal_collaboration_suite.run_status(user_id=uid, run_id=run_id)[
        "payload"
    ]["done"]
    goal_collaboration_suite.pause_run(user_id=uid, run_id=run_id)
    resumed = goal_collaboration_suite.resume_run(user_id=uid, run_id=run_id)
    assert resumed["payload"]["state"] == "running"
    assert resumed["payload"]["done"] == done_before


def test_5_failure_recover_replan():
    uid = "e20_fail"
    started = goal_collaboration_suite.start_run(
        user_id=uid,
        title="Publier mon contenu maintenant",
        description="texte prêt",
        force=True,
    )
    run_id = started["payload"]["runId"]
    # first tasks may need confirm — force fail on first ready after confirms
    for _ in range(3):
        r = goal_collaboration_suite.advance_run(
            user_id=uid,
            run_id=run_id,
            confirm=True,
            force_fail=True,
            host_result={"success": False, "detail": "boom"},
        )
        if r["payload"].get("state") == "failed":
            break
    assert r["payload"]["state"] == "failed"
    retry = goal_collaboration_suite.recover_run(user_id=uid, run_id=run_id)
    assert "tentative" in (retry.get("message") or "").lower() or retry[
        "payload"
    ].get("state") in {"running", "waiting_user"}
    # exhaust retry then propose replan
    goal_collaboration_suite.advance_run(
        user_id=uid,
        run_id=run_id,
        confirm=True,
        force_fail=True,
        host_result={"success": False},
    )
    replan = goal_collaboration_suite.recover_run(user_id=uid, run_id=run_id)
    assert replan["payload"].get("needsConfirmReplan") is True
    applied = goal_collaboration_suite.recover_run(
        user_id=uid, run_id=run_id, confirm_replan=True
    )
    assert applied["payload"]["state"] == "running"


def test_6_ambiguity_asks_one_thing():
    u = goal_collaboration_suite.understand_goal(
        user_id="e20_amb",
        title="Organiser une Fusion",
    )
    assert u["payload"].get("needsClarification") is True
    clar = u["payload"].get("clarification") or ""
    assert "Quelle" in clar
    # only one clarification question
    assert clar.count("?") <= 1


def test_7_permissions_block_before_confirm():
    uid = "e20_perm"
    started = goal_collaboration_suite.start_run(
        user_id=uid,
        title="Publier mon contenu maintenant",
        description="ok",
        force=True,
    )
    run_id = started["payload"]["runId"]
    # advance until waiting_user (confirmation task)
    waiting = False
    for _ in range(8):
        r = goal_collaboration_suite.advance_run(
            user_id=uid, run_id=run_id, confirm=False, host_result={"success": True}
        )
        if r["payload"].get("state") == "waiting_user":
            waiting = True
            assert r.get("requiresConfirmation") is True or r.get("needsUserChoice")
            break
        if r["payload"].get("state") == "completed":
            break
    assert waiting
    # without confirm still waiting
    again = goal_collaboration_suite.advance_run(
        user_id=uid, run_id=run_id, confirm=False
    )
    assert again["payload"]["state"] == "waiting_user"
    # with confirm progresses
    ok = goal_collaboration_suite.advance_run(
        user_id=uid, run_id=run_id, confirm=True, host_result={"success": True}
    )
    assert ok["payload"]["state"] in {"running", "completed", "waiting_user"}


def test_8_conflict_detection():
    uid = "e20_conflict"
    goal_collaboration_suite.upsert(
        user_id=uid,
        title="Publier maintenant",
        consent_store=True,
    )
    goal_collaboration_suite.upsert(
        user_id=uid,
        title="Ne rien publier avant une certaine heure",
        consent_store=True,
    )
    c = goal_collaboration_suite.conflicts(user_id=uid)
    assert c["payload"].get("conflicts")
    assert c["payload"].get("needsUserChoice") is True
    assert "conflit" in (c.get("message") or "").lower()


def test_9_multi_agent_prepare_not_execute():
    uid = "e20_ma"
    started = goal_collaboration_suite.start_run(
        user_id=uid,
        title="Organiser une Fusion avec amis ce soir",
        force=True,
    )
    run_id = started["payload"]["runId"]
    # advance a few non-confirm steps
    for _ in range(3):
        r = goal_collaboration_suite.advance_run(
            user_id=uid, run_id=run_id, confirm=True, host_result={"success": True}
        )
        if r["payload"].get("state") == "waiting_user":
            break
    assert started["autoApplied"] is False
    assert r["autoApplied"] is False
    assert r["payload"].get("neverAutoExecute") is True
    assert r["payload"].get("noPaidLLM") is True


def test_10_performance_planning():
    t0 = time.perf_counter()
    plan = goal_collaboration_suite.plan(
        user_id="e20_perf",
        title="Organiser une Fusion avec amis ce soir",
    )
    plan_ms = (time.perf_counter() - t0) * 1000
    assert plan_ms < 200
    assert (plan.get("latencyMs") or 0) < 200

    t1 = time.perf_counter()
    started = goal_collaboration_suite.start_run(
        user_id="e20_perf2",
        title="Organiser une Fusion avec amis ce soir",
        force=True,
    )
    start_ms = (time.perf_counter() - t1) * 1000
    assert start_ms < 300
    assert started["success"] is True


def test_assist_nl_interrupt():
    uid = "e20_nl"
    goal_collaboration_suite.start_run(
        user_id=uid,
        title="Organiser une Fusion avec amis ce soir",
        force=True,
    )
    stopped = goal_collaboration_suite.assist(user_id=uid, question="Jarvis, arrête.")
    assert stopped["payload"]["state"] == "cancelled"
