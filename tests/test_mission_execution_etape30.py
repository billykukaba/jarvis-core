"""Étape 30 — Mission Execution & Adaptive Orchestration."""

from __future__ import annotations

import time

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import mission_execution_engine as mx


def test_openapi_and_contract():
    paths = set(create_app().openapi()["paths"])
    assert "/v1/jarvis/mission/start" in paths
    assert "/v1/jarvis/mission/tick" in paths
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/mission/assist" in joined


def test_status_flags():
    r = mx.status(user_id="e30_st")
    p = r["payload"]
    assert p.get("notSecondActionEngine") is True
    assert p.get("notSecondGoalEngine") is True
    assert p.get("notSecondOrchestrator") is True
    assert p.get("neverAutoExecute") is True
    assert r["autoApplied"] is False


def test_create_needs_approval():
    r = mx.create(
        user_id="e30_c1",
        text="Organiser une Fusion avec l'équipe",
        autonomy_level=1,
    )
    p = r["payload"]
    assert p.get("needsUserConfirmation") is True
    assert (p.get("mission") or {}).get("status") == "waiting_approval"


def test_approve_start_tick_progress():
    c = mx.create(
        user_id="e30_flow",
        text="Préparer une Fusion simple",
        steps=[
            {"id": "t1", "title": "Choisir participants"},
            {"id": "t2", "title": "Choisir horaire"},
            {"id": "t3", "title": "Inviter"},
        ],
        autonomy_level=1,
    )
    mid = c["payload"]["mission"]["missionId"]
    a = mx.approve(user_id="e30_flow", mission_id=mid, approved=True)
    assert a["payload"]["mission"]["status"] == "ready"
    s = mx.start(user_id="e30_flow", mission_id=mid, approved=True)
    assert s["payload"]["mission"]["status"] == "running"
    assert s["payload"].get("hostMustExecute") is True
    t = mx.tick(user_id="e30_flow", mission_id=mid, confirm=True)
    assert t["success"] is True
    p = mx.progress(user_id="e30_flow", mission_id=mid)
    assert p["payload"].get("mode") == "progress"


def test_pause_resume_cancel():
    c = mx.create(
        user_id="e30_prc",
        text="Mission pause test",
        steps=[{"id": "t1", "title": "A"}, {"id": "t2", "title": "B"}],
        approved=True,
        autonomy_level=3,
    )
    mid = c["payload"]["mission"]["missionId"]
    mx.approve(user_id="e30_prc", mission_id=mid, approved=True)
    mx.start(user_id="e30_prc", mission_id=mid, approved=True)
    p = mx.pause(user_id="e30_prc", mission_id=mid)
    assert p["payload"]["mission"]["status"] == "paused"
    r = mx.resume(user_id="e30_prc", mission_id=mid)
    assert r["payload"]["mission"]["status"] == "running"
    x = mx.cancel(user_id="e30_prc", mission_id=mid)
    assert x["payload"]["mission"]["status"] == "cancelled"


def test_idempotency():
    op = "e30_idem_op_unique"
    a = mx.create(
        user_id="e30_idem",
        text="Mission idem",
        operation_id=op,
        steps=[{"id": "t1", "title": "A"}],
        approved=True,
        autonomy_level=3,
    )
    b = mx.create(
        user_id="e30_idem",
        text="Mission idem",
        operation_id=op,
        steps=[{"id": "t1", "title": "A"}],
        approved=True,
        autonomy_level=3,
    )
    assert b["payload"].get("idempotent") is True
    assert a["payload"]["mission"]["missionId"] == b["payload"]["mission"]["missionId"]


def test_isolation_other_user():
    c = mx.create(
        user_id="e30_a",
        text="Privée",
        steps=[{"id": "t1", "title": "A"}],
        approved=True,
        autonomy_level=3,
    )
    mid = c["payload"]["mission"]["missionId"]
    g = mx.get(user_id="e30_b", mission_id=mid)
    assert g.get("success") is False
    assert g["payload"].get("denied") is True


def test_sensitive_needs_confirm_on_tick():
    c = mx.create(
        user_id="e30_sens",
        text="Supprimer les données du projet",
        steps=[{"id": "t1", "title": "Delete"}],
        autonomy_level=1,
        approved=True,
    )
    mid = c["payload"]["mission"]["missionId"]
    mx.approve(user_id="e30_sens", mission_id=mid, approved=True)
    mx.start(user_id="e30_sens", mission_id=mid, approved=True)
    t = mx.tick(user_id="e30_sens", mission_id=mid, confirm=False)
    assert t["payload"].get("needsUserConfirmation") is True or t["payload"].get(
        "waitingForUser"
    )


def test_recover():
    c = mx.create(
        user_id="e30_rec",
        text="Mission recover",
        steps=[{"id": "t1", "title": "A"}, {"id": "t2", "title": "B"}],
        approved=True,
        autonomy_level=3,
    )
    mid = c["payload"]["mission"]["missionId"]
    mx.approve(user_id="e30_rec", mission_id=mid, approved=True)
    mx.start(user_id="e30_rec", mission_id=mid, approved=True)
    mx.tick(user_id="e30_rec", mission_id=mid, confirm=True, force_fail=True)
    r = mx.recover(
        user_id="e30_rec",
        mission_id=mid,
        confirm_replan=False,
        change={"reason": "task_failed"},
    )
    assert r["payload"].get("mode") == "recover"
    assert r["payload"].get("needsUserConfirmation") is True


def test_assist_voice_routes():
    c = mx.create(
        user_id="e30_v",
        text="Mission voix",
        steps=[{"id": "t1", "title": "A"}],
        approved=True,
        autonomy_level=3,
    )
    mid = c["payload"]["mission"]["missionId"]
    mx.approve(user_id="e30_v", mission_id=mid, approved=True)
    mx.start(user_id="e30_v", mission_id=mid, approved=True)
    p = mx.assist(user_id="e30_v", text="mets ça en pause", mission_id=mid)
    assert p["payload"]["mission"]["status"] == "paused"
    p2 = mx.assist(user_id="e30_v", text="continue", mission_id=mid)
    assert p2["payload"]["mission"]["status"] == "running"


def test_latency():
    t0 = time.perf_counter()
    r = mx.status(user_id="e30_lat")
    assert (time.perf_counter() - t0) * 1000 < 900
    assert (r.get("latencyMs") or 0) < 900


def test_regression_deep_reasoning():
    from app.services.engine_registry import deep_reasoning_engine as dr

    s = dr.status(user_id="e30_reg")
    assert s["payload"].get("notSecondGoalEngine") is True


def test_regression_world_model():
    from app.services.engine_registry import personal_world_model_engine as wm

    s = wm.status(user_id="e30_reg2")
    assert s["payload"].get("notSecondMemory") is True
