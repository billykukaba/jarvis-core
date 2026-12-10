"""Honest inventory of engines, agents, and personality profiles for A10.5.

Registration ≠ operational. Absent handlers stay absent.
"""

from __future__ import annotations

from typing import Any

from app.engines.registry import _GROUPS, _HANDLERS, list_engines, run_engine

# Engines whose registry handler is an intentional stub (_absent).
_ABSENT_ENGINE_IDS = frozenset(
    {
        "multimodal",
        "voice",
        "vision",
        "avatar",
        "creative",
        "search",
        "social",
    }
)

# Handlers exist and report honestly; NOT_CONNECTED ≠ missing stub.
_FOUNDATION_GATE_ENGINE_IDS = frozenset({"model_router", "llm_gateway"})

_ENGINE_FUNCTION: dict[str, str] = {
    "intent": "Predictive intent labeling from utterance",
    "reasoning": "Counterfactual plan simulation",
    "decision": "Decision fabric choice over scenarios",
    "mission": "Mission create/transition",
    "reflection": "Reflection loop notes",
    "evaluation": "Self-evaluation layer",
    "memory": "In-process memory genome recall/store (user-scoped)",
    "knowledge": "Epistemic knowledge stubs",
    "world_model": "World model layer projections",
    "learning": "Failure learning notes",
    "contradiction": "Contradiction detection on claims",
    "provenance": "Provenance graph notes",
    "agent_orchestrator": "Agent orchestrator catalog/status bridge",
    "capability_registry": "Capability registry listing",
    "task_graph": "Task graph planning stub",
    "model_router": "Foundation model routing (no invent load)",
    "result_fusion": "Result fusion of agent/engine outputs",
    "recovery": "Recovery strategy selection",
    "llm_gateway": "Gateway status for local foundation adapter",
    "multimodal": "Unified sensors (not connected)",
    "tool_execution": "External tool execution gate (blocked by default)",
    "provider_adapter": "Provider selection (local / olmo / azure flags)",
    "resource_router": "Local placement / battery routing",
    "permission": "PermissionBoundary decide",
    "approval": "HITL approval gate",
    "audit": "Audit trace record (in-result)",
    "budget_deadline": "Budget / timeout policy",
    "continuous_task": "Continuous loop gate (requires auth)",
    "security_privacy": "Privacy scrub / block remote private send",
    "voice": "STT/TTS specialized (not connected)",
    "vision": "Vision detect (not connected)",
    "avatar": "Avatar mesh (not connected)",
    "creative": "Creative render (not connected)",
    "search": "Web search (not connected in registry)",
    "social": "Live social network (not connected)",
}


def _engine_level(engine_id: str, probe: dict[str, Any]) -> str:
    status = str(probe.get("status") or "")
    if engine_id in _ABSENT_ENGINE_IDS:
        return "registered_absent"
    if engine_id in _FOUNDATION_GATE_ENGINE_IDS and status == "NOT_CONNECTED":
        return "handler_available_not_loaded"
    if status == "NOT_CONNECTED":
        return "registered_absent"
    if status == "BLOCKED":
        return "handler_available_gated"
    if status in {"COMPLETED", "FAILED"}:
        return "handler_available"
    if status == "FAILED" and (probe.get("result") or {}).get("reason") == "unknown_engine":
        return "missing"
    return "registered_unverified"


def inventory_engines(*, probe: bool = True) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in list_engines():
        engine_id = row["engine_id"]
        group = row["group"]
        registered = engine_id in _HANDLERS
        probe_result: dict[str, Any] = {}
        if probe and registered:
            probe_result = run_engine(engine_id, {"text": "inventory_probe", "authorized": False})
        if probe:
            level = _engine_level(engine_id, probe_result)
        elif engine_id in _ABSENT_ENGINE_IDS:
            level = "registered_absent"
        elif engine_id in _FOUNDATION_GATE_ENGINE_IDS:
            level = "handler_available_not_loaded"
        else:
            level = "registered_unprobed"
        rows.append(
            {
                "name": engine_id,
                "group": group,
                "function": _ENGINE_FUNCTION.get(engine_id, ""),
                "interface": "run_engine(engine_id, payload) -> {status, result}",
                "level": level,
                "inputs": ["payload dict (text, constraints, authorized, …)"],
                "outputs": ["status", "result", "external_execution=false"],
                "permissions": "A9 authorize + PermissionBoundary for sensitive paths",
                "availability": level
                not in {"registered_absent", "missing", "handler_available_not_loaded"},
                "discoverable_by_olmo": registered,
                "olmo_compatible": True,
                "registered": registered,
                "probe_status": probe_result.get("status") if probe else None,
            }
        )
    return rows


def inventory_agents() -> list[dict[str, Any]]:
    """Orchestrator subset (legacy A10.5 shape). Prefer full_agent_ecosystem_inventory for A10.6+."""
    from app.agent_ecosystem.orchestrator import AgentOrchestrator

    orch = AgentOrchestrator()
    rows: list[dict[str, Any]] = []
    for item in orch.catalog():
        agent_id = str(item.get("agent_id") or item.get("id") or "")
        rows.append(
            {
                "name": agent_id,
                "function": str(item.get("role") or item.get("description") or "specialized_or_super_agent"),
                "interface": "AgentOrchestrator.submit(AgentTask)",
                "level": "handler_available",
                "inputs": ["objective", "context", "permissions", "available_tools"],
                "outputs": ["AgentOutput status/result/confidence"],
                "permissions": "agent.permission_block + ToolPolicy + A9 on proposal",
                "availability": True,
                "olmo_compatible": True,
                "profile_process": False,
                "scope": "orchestrator_subset",
            }
        )
    return rows


def inventory_profiles() -> dict[str, Any]:
    from app.personality.catalog import list_profiles

    profiles = list_profiles()
    return {
        "count": len(profiles),
        "kind": "communication_profiles",
        "independent_processes": False,
        "note": "110 personalities are style catalogs, not 110 agent processes.",
        "olmo_usage": "May influence controlled prompt tone via existing continuity settings; not spawned as tools.",
    }


def full_inventory(*, probe_engines: bool = True) -> dict[str, Any]:
    from app.foundation_model.agent_discovery import full_agent_ecosystem_inventory

    engines = inventory_engines(probe=probe_engines)
    agents = inventory_agents()
    ecosystem = full_agent_ecosystem_inventory(probe_orchestrator=True)
    available_engines = [e for e in engines if e.get("availability")]
    absent_engines = [e for e in engines if e.get("level") == "registered_absent"]
    return {
        "engines_total": len(engines),
        "engines_available_handlers": len(available_engines),
        "engines_absent": len(absent_engines),
        "engines": engines,
        "agents_total": len(agents),
        "agents_orchestrator_subset": len(agents),
        "agents": agents,
        "agent_ecosystem": ecosystem,
        "agents_discovered_total": ecosystem.get("total_discovered"),
        "profiles": inventory_profiles(),
        "groups": {g: list(ids) for g, ids in _GROUPS.items()},
        "honest_claim": {
            "all_35_operational": False,
            "all_20_agents_collaboration_proven": False,
            "ecosystem_not_limited_to_20": True,
            "reason": (
                "Absent specialized engines remain NOT_CONNECTED; "
                "orchestrator subset is 20; full ecosystem includes HTTP/domain agents."
            ),
        },
    }
