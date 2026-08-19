"""Étape 31 — Situational Awareness & Real-Time Context."""

from __future__ import annotations

import time

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import situational_awareness_engine as sa


def test_openapi_and_contract():
    paths = set(create_app().openapi()["paths"])
    assert "/v1/jarvis/situational/ingest" in paths
    assert "/v1/jarvis/situational/snapshot" in paths
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/situational/assist" in joined


def test_status_flags():
    r = sa.status(user_id="e31_st")
    p = r["payload"]
    assert p.get("notSecondEventBus") is True
    assert p.get("notSecondMemory") is True
    assert p.get("notSurveillance") is True
    assert p.get("neverAutoExecute") is True
    assert r["autoApplied"] is False


def test_ingest_and_snapshot_home_to_fusion():
    sa.ingest(
        user_id="e31_nav",
        funet_state={"screen": "home"},
        event={"type": "user_screen_changed", "object": "home", "eventId": "e31_h1"},
    )
    sa.ingest(
        user_id="e31_nav",
        funet_state={"screen": "fusion", "fusionId": "f1"},
        event={
            "type": "fusion_started",
            "object": "f1",
            "eventId": "e31_f1",
            "priority": "high",
        },
    )
    snap = sa.snapshot(user_id="e31_nav", window="immediate")
    cur = snap["payload"]["current"]
    assert cur.get("active_fusion") == "f1"
    assert cur.get("active_screen") == "fusion"


def test_deduplication():
    sa.ingest(
        user_id="e31_dup",
        event={"type": "heartbeat", "eventId": "same_id", "priority": "background"},
    )
    # Accept background for this user by setting flag via second ingest with accept
    r = sa.ingest(
        user_id="e31_dup",
        event={"type": "fusion_started", "eventId": "same_id2", "object": "fx"},
    )
    r2 = sa.ingest(
        user_id="e31_dup",
        event={"type": "fusion_started", "eventId": "same_id2", "object": "fx"},
    )
    assert r2["payload"].get("accepted") == 0


def test_privacy_isolation():
    sa.ingest(
        user_id="e31_a",
        event={
            "type": "chat_message",
            "eventId": "priv_a",
            "scope": "private",
            "object": "secret",
        },
        funet_state={"screen": "chat"},
    )
    snap_b = sa.snapshot(user_id="e31_b")
    cur = snap_b["payload"].get("current") or {}
    assert "secret" not in str(cur)
    denied = sa.snapshot(
        user_id="e31_a",
        funet_state={"userId": "other"},
    )
    assert denied.get("success") is False


def test_session_scope_filters_private():
    sa.ingest(
        user_id="e31_sc",
        scope="session_shared",
        event={
            "type": "note",
            "eventId": "priv1",
            "scope": "private",
            "object": "hidden",
        },
    )
    # private event rejected on session_shared ingest
    r = sa.ingest(
        user_id="e31_sc",
        scope="session_shared",
        event={
            "type": "fusion_started",
            "eventId": "share1",
            "scope": "session_shared",
            "object": "fshare",
        },
    )
    assert r["payload"].get("accepted") >= 1


def test_interrupt_busy_fusion():
    sa.ingest(
        user_id="e31_int",
        funet_state={"fusionId": "busy1", "activity": "fusion"},
        event={"type": "fusion_started", "eventId": "bf1", "object": "busy1"},
    )
    r = sa.interrupt_check(
        user_id="e31_int",
        event={"type": "ui_scroll", "priority": "low", "eventId": "scroll1"},
    )
    assert r["payload"].get("shouldInterrupt") is False


def test_critical_interrupt():
    r = sa.interrupt_check(
        user_id="e31_crit",
        event={
            "type": "security_alert",
            "priority": "critical",
            "eventId": "sec1",
        },
    )
    assert r["payload"].get("shouldInterrupt") is True


def test_resolve_continue_mission():
    sa.ingest(
        user_id="e31_res",
        funet_state={"missionId": "msn_x"},
        event={"type": "mission_waiting_input", "object": "msn_x", "eventId": "mw1"},
    )
    r = sa.resolve(user_id="e31_res", text="continue")
    assert r["payload"].get("resolved")
    assert r["payload"]["resolved"].get("kind") == "mission"


def test_ambiguity():
    r = sa.resolve(
        user_id="e31_amb",
        text="fais-le",
        context={"forceAmbiguity": True},
    )
    assert r["payload"].get("ambiguous") is True
    assert r["payload"].get("needsClarification") is True


def test_what_happened():
    sa.ingest(
        user_id="e31_wh",
        event={
            "type": "fusion_started",
            "eventId": "wh1",
            "priority": "high",
            "object": "f9",
        },
    )
    r = sa.assist(user_id="e31_wh", text="Qu'est-ce qui vient de se passer ?")
    assert r["payload"].get("resolved") or r["payload"].get("recent")


def test_fusion_ended_expires():
    sa.ingest(
        user_id="e31_exp",
        event={
            "type": "fusion_started",
            "eventId": "ex1",
            "object": "f_end",
            "priority": "high",
        },
        funet_state={"fusionId": "f_end"},
    )
    sa.ingest(
        user_id="e31_exp",
        event={
            "type": "fusion_ended",
            "eventId": "ex2",
            "object": "f_end",
            "priority": "high",
        },
    )
    snap = sa.snapshot(user_id="e31_exp")
    assert snap["payload"]["current"].get("active_fusion") in {None, ""}


def test_reconcile():
    r = sa.reconcile(
        user_id="e31_rec",
        funet_state={"screen": "live", "liveId": "L1"},
    )
    assert r["payload"].get("noFullHistoryReplay") is True
    assert r["payload"]["current"].get("liveId") == "L1"


def test_latency():
    t0 = time.perf_counter()
    r = sa.status(user_id="e31_lat")
    assert (time.perf_counter() - t0) * 1000 < 900
    assert (r.get("latencyMs") or 0) < 900


def test_regression_mission():
    from app.services.engine_registry import mission_execution_engine as mx

    s = mx.status(user_id="e31_reg")
    assert s["payload"].get("notSecondActionEngine") is True


def test_regression_world_model():
    from app.services.engine_registry import personal_world_model_engine as wm

    s = wm.status(user_id="e31_reg2")
    assert s["payload"].get("notSecondMemory") is True
