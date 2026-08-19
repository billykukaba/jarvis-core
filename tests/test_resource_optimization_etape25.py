"""Étape 25 — Intelligent Resource & Cost Optimization Engine."""

from __future__ import annotations

import time

from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import resource_optimization_engine


def test_openapi_exposes_optimize_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/optimize/status",
        "/v1/jarvis/optimize/route",
        "/v1/jarvis/optimize/cache/put",
        "/v1/jarvis/optimize/assist",
    ):
        assert p in paths


def test_public_contract_lists_optimize():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/optimize/status" in joined
    assert "POST /v1/jarvis/optimize/assist" in joined


def test_1_simple_command_no_heavy_ai():
    r = resource_optimization_engine.assist(
        user_id="e25_1", text="Jarvis, ouvre Chat."
    )
    assert r["payload"].get("noHeavyAI") is True or r["payload"].get("provider") == (
        "deterministic_router"
    )
    assert r["payload"].get("noAzure") is True or r["payload"].get("kind") == "local"
    assert r["payload"].get("llmDisabled") is True


def test_2_cache_second_hit():
    resource_optimization_engine.cache_put(
        user_id="e25_2", key="meta:lang", value={"lang": "fr"}
    )
    missish = resource_optimization_engine.cache_get(
        user_id="e25_2", key="meta:lang"
    )
    assert missish["payload"].get("hit") is True
    again = resource_optimization_engine.cache_get(
        user_id="e25_2", key="meta:lang"
    )
    assert again["payload"].get("hit") is True


def test_3_local_first_azure_disabled():
    resource_optimization_engine.set_azure_enabled(enabled=False)
    r = resource_optimization_engine.route(
        user_id="e25_3", capability="stt", text="dit bonjour", quality="Normal"
    )
    assert r["success"] is True
    assert r["payload"].get("kind") in {"local", "opensource"}
    resource_optimization_engine.set_azure_enabled(enabled=True)


def test_4_azure_fallback_when_local_disabled():
    resource_optimization_engine.set_azure_enabled(enabled=True)
    resource_optimization_engine.disable_local(capability="stt", disabled=True)
    r = resource_optimization_engine.route(
        user_id="e25_4", capability="stt", text="hello", quality="High"
    )
    assert r["payload"].get("kind") == "azure"
    resource_optimization_engine.disable_local(capability="stt", disabled=False)


def test_5_cost_threshold_defers_secondary():
    resource_optimization_engine.set_threshold(user_id="e25_5", threshold="reached")
    r = resource_optimization_engine.schedule_background(
        user_id="e25_5", task="learning_job", priority="learning"
    )
    assert r["payload"].get("deferred") is True
    resource_optimization_engine.set_threshold(user_id="e25_5", threshold="normal")


def test_6_latency_aware_routing():
    resource_optimization_engine.set_profile(user_id="e25_6", profile="PERFORMANCE")
    resource_optimization_engine.set_provider_latency(
        capability="tts", provider_id="local_piper", latency_ms=5000
    )
    resource_optimization_engine.set_provider_latency(
        capability="tts", provider_id="opensource_piper", latency_ms=150
    )
    r = resource_optimization_engine.route(
        user_id="e25_6",
        capability="tts",
        text="parle",
        quality="Normal",
        interactive=True,
    )
    assert r["payload"].get("provider") == "opensource_piper"
    # reset overrides
    resource_optimization_engine.core._provider_overrides.pop("tts", None)
    resource_optimization_engine.set_profile(user_id="e25_6", profile="BALANCED")


def test_7_quality_routing():
    resource_optimization_engine.set_profile(user_id="e25_7", profile="QUALITY")
    resource_optimization_engine.disable_local(capability="vision", disabled=False)
    r = resource_optimization_engine.route(
        user_id="e25_7",
        capability="vision",
        text="analyse image",
        quality="Critical",
        interactive=False,
    )
    # Critical quality prefers higher quality provider
    assert float(
        next(
            c["quality"]
            for c in resource_optimization_engine.core._chain_for("vision")
            if c["id"] == r["payload"].get("provider")
        )
    ) >= 0.85
    resource_optimization_engine.set_profile(user_id="e25_7", profile="BALANCED")


def test_8_privacy_stays_local():
    r = resource_optimization_engine.route(
        user_id="e25_8",
        capability="stt",
        text="données privées",
        privacy_local=True,
        sensitive=True,
    )
    assert r["payload"].get("kind") in {"local", "opensource"}
    assert r["payload"].get("kind") != "azure"


def test_9_request_deduplication():
    resource_optimization_engine.dedupe(
        user_id="e25_9",
        request_key="emb:hello",
        idempotent=True,
        store=True,
        result={"v": 1},
    )
    d = resource_optimization_engine.dedupe(
        user_id="e25_9", request_key="emb:hello", idempotent=True
    )
    assert d["payload"].get("deduped") is True
    assert d["payload"].get("treatments") == 1


def test_10_user_priority_over_background():
    resource_optimization_engine.set_pressure(user_id="e25_10", pressure=True)
    bg = resource_optimization_engine.schedule_background(
        user_id="e25_10", task="analytics", priority="analytics"
    )
    assert bg["payload"].get("deferred") is True
    user = resource_optimization_engine.schedule_background(
        user_id="e25_10", task="OPEN_CHAT", priority="user"
    )
    assert user["payload"].get("deferred") is not True
    resource_optimization_engine.set_pressure(user_id="e25_10", pressure=False)


def test_11_resource_pressure():
    r = resource_optimization_engine.set_pressure(user_id="e25_11", pressure=True)
    assert r["payload"].get("secondaryDeferred") is True
    resource_optimization_engine.set_pressure(user_id="e25_11", pressure=False)


def test_12_no_unnecessary_ai():
    for cmd in ("ouvre Home", "open Chat", "ouvre Flow"):
        r = resource_optimization_engine.route(
            user_id="e25_12", capability="action", text=cmd
        )
        assert r["payload"].get("provider") == "deterministic_router"
        assert r["payload"].get("noHeavyAI") is True


def test_13_cost_tracking():
    resource_optimization_engine.record_azure_call(service="azure_speech", units=2)
    st = resource_optimization_engine.status(user_id="e25_13")
    assert (st["payload"].get("azureCalls") or {}).get("azure_speech", 0) >= 2
    assert st["payload"].get("estimatedCost") == "coût inconnu"


def test_14_llm_disabled():
    r = resource_optimization_engine.route(
        user_id="e25_14",
        capability="intent",
        text="explique en détail ce raisonnement complexe",
        quality="Critical",
    )
    # must not select future_llm
    assert r["payload"].get("provider") != "future_llm"
    assert r["payload"].get("llmDisabled") is True
    esc = resource_optimization_engine.escalate(
        user_id="e25_14",
        capability="intent",
        failed_provider="specialized_agent",
    )
    assert esc["payload"].get("provider") != "future_llm" or esc["success"] is False


def test_sensitive_cache_refused():
    r = resource_optimization_engine.cache_put(
        user_id="e25_s",
        key="password:user",
        value="secret",
        sensitive=True,
    )
    assert r["payload"].get("refused") is True


def test_never_billing():
    b = resource_optimization_engine.set_budget(user_id="e25_b", daily=10.0)
    assert b["payload"].get("neverAutoBilling") is True
    st = resource_optimization_engine.status(user_id="e25_b")
    assert st["payload"].get("neverPurchase") is True
    assert st["autoApplied"] is False


def test_performance_overhead():
    t0 = time.perf_counter()
    resource_optimization_engine.status(user_id="e25_perf")
    assert (time.perf_counter() - t0) * 1000 < 400
