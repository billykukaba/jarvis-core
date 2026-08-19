"""Étape 23 — Self-Diagnostics & System Health Engine."""

from __future__ import annotations

import time

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import system_health_engine


def test_openapi_exposes_health_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/health/status",
        "/v1/jarvis/health/heartbeat",
        "/v1/jarvis/health/simulate",
        "/v1/jarvis/health/recover",
        "/v1/jarvis/health/funet",
        "/v1/jarvis/health/can-execute",
        "/v1/jarvis/health/assist",
    ):
        assert p in paths


def test_public_contract_lists_health():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/health/status" in joined
    assert "POST /v1/jarvis/health/assist" in joined


def test_1_healthy_system():
    system_health_engine.heartbeat(user_id="e23_h")
    r = system_health_engine.status(user_id="e23_h")
    assert r["globalStatus"] == "healthy"
    assert r["autoApplied"] is False
    assert r["payload"].get("neverRewriteCode") is True


def test_2_noncritical_degraded():
    system_health_engine.simulate(
        user_id="e23_d", component="vision", status="degraded"
    )
    r = system_health_engine.status(user_id="e23_d")
    assert r["globalStatus"] == "degraded"
    # chat/nav still allowed
    ok = system_health_engine.can_execute(user_id="e23_d", action="OPEN_CHAT")
    assert ok["payload"].get("blocked") is not True
    system_health_engine.resolve_component(user_id="e23_d", component="vision")


def test_3_critical_safe_mode():
    system_health_engine.simulate(
        user_id="e23_c", component="trust_safety", status="critical"
    )
    r = system_health_engine.status(user_id="e23_c")
    assert r["safeMode"] is True
    assert r["globalStatus"] == "critical"
    blocked = system_health_engine.can_execute(
        user_id="e23_c", action="CREATE_POST"
    )
    assert blocked["payload"].get("blocked") is True
    safe = system_health_engine.can_execute(user_id="e23_c", action="OPEN_HOME")
    assert safe["payload"].get("blocked") is not True
    system_health_engine.resolve_component(
        user_id="e23_c", component="trust_safety"
    )


def test_4_timeout_retry_limit():
    uid = "e23_to"
    system_health_engine.report_error(
        user_id=uid,
        component="memory",
        message="timeout memory",
        severity="high",
    )
    system_health_engine.report_error(
        user_id=uid,
        component="api",
        message="timeout api",
        severity="high",
    )
    # recover with retries
    k = "act_timeout_1"
    system_health_engine.recover(
        user_id=uid, component="memory", idempotency_key=k
    )
    # already succeeded — duplicate block
    dup = system_health_engine.recover(
        user_id=uid, component="memory", idempotency_key=k
    )
    assert dup["payload"].get("duplicateBlocked") is True


def test_5_duplicate_protection():
    k = "publish_once"
    system_health_engine.recover(
        user_id="e23_dup", component="action", idempotency_key=k
    )
    again = system_health_engine.recover(
        user_id="e23_dup", component="action", idempotency_key=k
    )
    assert again["payload"].get("duplicateBlocked") is True


def test_6_fallback():
    r = system_health_engine.fallback(user_id="e23_fb", component="voice")
    assert r["payload"].get("fallback")
    assert r["payload"].get("continueOtherCapabilities") is True


def test_7_voice_never_silent():
    r = system_health_engine.voice_failure(
        user_id="e23_v", reason="incomprehensible"
    )
    assert r["message"]
    assert r["payload"].get("neverSilent") is True
    assert r["payload"].get("speak") is True


def test_8_funet_disconnect_and_reconnect():
    d = system_health_engine.funet_link(
        user_id="e23_f", status="disconnected"
    )
    assert d["funetStatus"] == "disconnected"
    assert "interrompu" in d["message"].lower() or "FUNET" in d["message"]
    up = system_health_engine.funet_link(user_id="e23_f", status="connected")
    assert up["funetStatus"] == "connected"


def test_9_high_latency_anomaly():
    r = system_health_engine.record_latency(
        user_id="e23_lat", operation="voice_command", latency_ms=5000
    )
    assert r["payload"].get("anomaly") is True


def test_10_resource_pressure():
    r = system_health_engine.resources(
        user_id="e23_res", simulate_pressure=True
    )
    assert r["payload"].get("resources", {}).get("pressure") is True
    assert r["payload"].get("noCrash") is True


def test_11_security_failure_blocks_sensitive():
    system_health_engine.simulate(
        user_id="e23_sec", component="trust_safety", status="critical"
    )
    r = system_health_engine.can_execute(
        user_id="e23_sec", action="CREATE_POST"
    )
    assert r["success"] is False
    assert r["payload"].get("blocked") is True
    assert r["payload"].get("safeFunctionsContinue") is True
    system_health_engine.resolve_component(
        user_id="e23_sec", component="trust_safety"
    )


def test_12_recovery_to_healthy():
    for c in (
        "vision",
        "trust_safety",
        "prediction",
        "memory",
        "api",
        "funet_link",
        "voice",
    ):
        system_health_engine.resolve_component(user_id="e23_rec", component=c)
    system_health_engine.funet_link(user_id="e23_rec", status="connected")
    system_health_engine.simulate(
        user_id="e23_rec", component="prediction", status="degraded"
    )
    system_health_engine.resolve_component(
        user_id="e23_rec", component="prediction"
    )
    system_health_engine.heartbeat(user_id="e23_rec")
    r = system_health_engine.status(user_id="e23_rec")
    assert r["globalStatus"] == "healthy"


def test_correlate_timeouts():
    uid = "e23_corr"
    for c in ("voice", "memory", "api"):
        system_health_engine.report_error(
            user_id=uid,
            component=c,
            message=f"timeout {c}",
            severity="high",
        )
    c = system_health_engine.correlate(user_id=uid)
    assert "dépendance" in (c.get("message") or "").lower() or c["payload"].get(
        "rootCause"
    )


def test_explain_user():
    r = system_health_engine.assist(
        user_id="e23_ex", text="Jarvis, qu'est-ce qui ne va pas ?"
    )
    assert r["message"]
    assert r["payload"].get("mode") == "explain"


def test_version_incompatible():
    r = system_health_engine.funet_link(
        user_id="e23_ver",
        status="connected",
        host_api_version="v9",
    )
    assert (r.get("payload") or {}).get("funet", {}).get("incompatible") is True


def test_performance_overhead():
    t0 = time.perf_counter()
    system_health_engine.heartbeat(user_id="e23_perf")
    assert (time.perf_counter() - t0) * 1000 < 500
