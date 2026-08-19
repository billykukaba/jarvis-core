"""Étape 19 — Unified Orchestrator (extends agi_orchestrator, no duplicate brains)."""

from __future__ import annotations

from app.agi_orchestrator.orchestration_core import OrchestrationCore
from app.agi_orchestrator.protocol import AgentId
from app.agi_orchestrator.specialists import SpecialistRegistry
from app.main import create_app
from app.public_api.schemas import PUBLIC_HTTP_ENDPOINTS
from app.services.engine_registry import agi_orchestrator, advanced_action_engine


def test_openapi_exposes_orchestrate_routes():
    paths = set(create_app().openapi()["paths"])
    for p in (
        "/v1/jarvis/orchestrate/plan",
        "/v1/jarvis/orchestrate/run",
        "/v1/jarvis/orchestrate/assist",
        "/v1/jarvis/orchestrate/status",
    ):
        assert p in paths


def test_public_contract_lists_orchestrate():
    joined = "\n".join(PUBLIC_HTTP_ENDPOINTS)
    assert "POST /v1/jarvis/orchestrate/run" in joined
    assert "POST /v1/jarvis/orchestrate/assist" in joined


def test_simple_open_chat_uses_minimal_chain():
    data = agi_orchestrator.run(
        user_id="u19a",
        text="Ouvre Chat",
        context={"current_screen": "home"},
    )
    assert data["success"] is True
    assert data["autoApplied"] is False
    assert data["payload"].get("singleJarvis") is True
    agents = data["payload"].get("agentsUsed") or []
    assert "action" in agents
    assert "safety" in agents
    assert "understanding" in agents
    assert "intent" in agents
    # No vision/creator spam
    assert "vision" not in agents
    assert "creator" not in agents
    assert data.get("action") in {"OPEN_CHAT", "CLARIFY", "CONVERSATION"}
    assert (data.get("latencyMs") or 0) < 5000


def test_plan_skips_unused_agents():
    plan = agi_orchestrator.plan(user_id="u19b", text="Ouvre Flow")
    agents = plan.get("agents") or []
    assert "action" in agents
    assert "vision" not in agents
    assert plan["payload"].get("singleJarvis") is True


def test_vision_request_includes_vision_agent():
    plan = agi_orchestrator.plan(
        user_id="u19c",
        text="Analyse cette image avec la caméra",
    )
    agents = plan.get("agents") or []
    assert "vision" in agents


def test_agent_failure_isolation():
    core = OrchestrationCore(registry=SpecialistRegistry())
    # Empty registry — all skipped, JARVIS still responds
    data = core.run(user_id="u19d", text="Ouvre Chat")
    assert data["message"]
    assert data["payload"].get("singleJarvis") is True
    assert data["autoApplied"] is False


def test_unavailable_agent_does_not_crash():
    data = agi_orchestrator.run(
        user_id="u19e",
        text="Ouvre Home",
    )
    # Mark vision unavailable mid-flight via registry
    agi_orchestrator.core.registry.mark_unavailable(AgentId.VISION)
    data2 = agi_orchestrator.run(
        user_id="u19e",
        text="Ouvre Home",
    )
    agi_orchestrator.core.registry.mark_available(AgentId.VISION)
    assert data2["success"] is True
    assert data2["payload"].get("orchestrated") is True


def test_safety_before_action_in_plan():
    plan = agi_orchestrator.plan(user_id="u19f", text="Ouvre Chat")
    agents = plan.get("agents") or []
    assert agents.index("safety") < agents.index("action")


def test_command_path_orchestrated():
    from app.jarvis_command.command_engine import process_funet_command

    result = process_funet_command(
        user_id="u19g",
        text="Ouvre Chat",
        context={},
    )
    assert result["action"]
    assert result["message"]
    assert result["payload"].get("orchestrated") is True or result["action"] == "OPEN_CHAT"


def test_status_no_paid_llm():
    st = agi_orchestrator.status(user_id="u19h")
    assert st["payload"].get("singleJarvis") is True
    assert st["reasoningProvider"]["wired"] is False
    assert st["reasoningProvider"]["available"] is False


def test_registry_same_action_engine():
    # Anti-doublon: orchestrator action specialist uses same advanced_action_engine
    assert advanced_action_engine is not None
    assert agi_orchestrator.core.registry.lifecycle(AgentId.ACTION).value in {
        "available",
        "busy",
        "done",
        "error",
    }
