"""Study poles named after the persistent-intelligence plan.

Each pole keeps the capabilities that were actually named. Proofs, climate
models, instrument control, and physical actuation stay disconnected.
"""

from __future__ import annotations

from typing import Any, Callable

from app.cognitive_super_core.cognition import GoalConflictResolver
from app.group_personal.registry import run_agent as run_personal_agent

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _absent(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        from app.catalog_ops import local_dossier

        return "COMPLETED", local_dossier(payload, flags)

    return handle


def _blocked(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "BLOCKED", {"connected": False, **flags}

    return handle


def _constraints(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    values = payload.get("values") if isinstance(payload.get("values"), dict) else {}
    missing = [item for item in _strings(payload.get("required")) if item not in values]
    return "COMPLETED", {"missing": missing, "solved": False}


def _math(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    solved = run_personal_agent("metric_calculator", "math_solver", {"expression": payload.get("expression")})
    return "COMPLETED", {"solved": solved["result"]["solved"], "value": solved["result"]["value"], "proof": False}


def _syntax(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    checked = run_personal_agent("code_assistant", "syntax_validator", {"source": payload.get("source")})
    return checked["status"], {**checked["result"], "deployed": False}


def _dependencies(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"packages": _strings(payload.get("packages")), "installed": False}


def _steps(key: str, flag: str) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        return "COMPLETED", {key: _strings(payload.get(key)), flag: False}

    return handle


def _conflict(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    goals = _strings(payload.get("goals"))
    report = GoalConflictResolver().resolve(str(payload.get("text") or ""), goals)
    body = report.as_dict()
    body["consensus"] = False
    return "COMPLETED", body


def _protocol(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not payload.get("protocol_accepted"):
        return "BLOCKED", {"controlled": False, "reason": "protocol_required"}
    return "COMPLETED", {"datasets": _strings(payload.get("datasets")), "controlled": False, "measured": False}


_HANDLERS: dict[str, Handler] = {
    "formal_proof": _absent({"proof_produced": False}),
    "symbolic_solver": _absent({"solved": False}),
    "constraint_verifier": _constraints,
    "math_error_detector": _math,
    "software_architecture": _steps("components", "designed"),
    "code_generation": _blocked({"generated": False, "executed": False}),
    "test_runner": _blocked({"executed": False}),
    "migration": _blocked({"migrated": False}),
    "dependency_analysis": _dependencies,
    "controlled_repair": _blocked({"source_modified": False}),
    "syntax_check": _syntax,
    "system_simulation": _absent({"simulated": False}),
    "network_simulation": _absent({"simulated": False}),
    "application_simulation": _absent({"simulated": False}),
    "infrastructure_simulation": _absent({"simulated": False}),
    "physical_action_planner": _blocked({"actuated": False}),
    "spatial_perception": _absent({"perceived": False}),
    "safe_control": _blocked({"actuated": False}),
    "process_analysis": _steps("steps", "automated"),
    "project_management": _steps("tasks", "executed"),
    "economic_scenario": _absent({"modeled": False}),
    "admin_automation": _blocked({"executed": False}),
    "legal_document_analysis": _steps("clauses", "legal_advice"),
    "obligation_list": _steps("obligations", "decided"),
    "legal_trace": _steps("sources", "stored"),
    "legal_risk": _steps("risks", "decided"),
    "adaptive_teaching": _absent({"adapted": False}),
    "progression": _steps("levels", "inferred"),
    "exercise_list": _steps("exercises", "generated"),
    "assessment": _steps("answers", "graded"),
    "environmental_analysis": _absent({"modeled": False}),
    "geographic_data": _absent({"loaded": False}),
    "climate_scenario": _absent({"modeled": False}),
    "instrument_control": _blocked({"controlled": False}),
    "dataset_index": _steps("datasets", "measured"),
    "protocol_gate": _protocol,
    "preservation_index": _steps("titles", "preserved"),
    "reconstruction": _absent({"reconstructed": False}),
    "heritage_index": _steps("titles", "transmitted"),
    "goal_conflict": _conflict,
    "constraint_negotiation": _steps("constraints", "settled"),
    "multiparty_coordination": _steps("parties", "consensus"),
    "fault_tolerance": _steps("faults", "healed"),
    "load_test": _absent({"load_generated": False}),
    "incident_analysis": _steps("incidents", "root_cause_invented"),
    "resilience_failover": _blocked({"failed_over": False}),
}

_POLES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "formal_reasoning",
        "Mathématiques et raisonnement formel",
        ("formal_proof", "symbolic_solver", "constraint_verifier", "math_error_detector"),
    ),
    (
        "software_factory",
        "Usine logicielle",
        (
            "software_architecture",
            "code_generation",
            "test_runner",
            "migration",
            "dependency_analysis",
            "controlled_repair",
            "syntax_check",
        ),
    ),
    (
        "system_digital_twin",
        "Jumeau des systèmes",
        ("system_simulation", "network_simulation", "application_simulation", "infrastructure_simulation"),
    ),
    (
        "embodied_intelligence",
        "Robotique",
        ("physical_action_planner", "spatial_perception", "safe_control"),
    ),
    (
        "business_operations",
        "Affaires et opérations",
        ("process_analysis", "project_management", "economic_scenario", "admin_automation"),
    ),
    (
        "legal_compliance",
        "Droit et conformité",
        ("legal_document_analysis", "obligation_list", "legal_trace", "legal_risk"),
    ),
    (
        "education_transfer",
        "Éducation",
        ("adaptive_teaching", "progression", "exercise_list", "assessment"),
    ),
    (
        "earth_systems",
        "Climat et systèmes terrestres",
        ("environmental_analysis", "geographic_data", "climate_scenario"),
    ),
    (
        "scientific_instruments",
        "Instruments scientifiques",
        ("instrument_control", "dataset_index", "protocol_gate"),
    ),
    (
        "digital_heritage",
        "Patrimoine",
        ("preservation_index", "reconstruction", "heritage_index"),
    ),
    (
        "negotiation",
        "Négociation",
        ("goal_conflict", "constraint_negotiation", "multiparty_coordination"),
    ),
    (
        "reliability_engineering",
        "Fiabilité",
        ("fault_tolerance", "load_test", "incident_analysis", "resilience_failover"),
    ),
)


def _ten(owner_id: str, agents: tuple[str, ...]) -> tuple[str, ...]:
    slots = list(agents)
    number = 1
    while len(slots) < 10:
        candidate = f"{owner_id}_reserved_{number:02d}"
        number += 1
        if candidate not in slots:
            slots.append(candidate)
    return tuple(slots)


def list_poles() -> list[dict[str, Any]]:
    return [
        {"pole_id": pole_id, "name": name, "agents": list(_ten(pole_id, agents))}
        for pole_id, name, agents in _POLES
    ]


def list_agents(pole_id: str) -> list[str]:
    for current, _name, agents in _POLES:
        if current == pole_id:
            return list(_ten(current, agents))
    return []


def run_agent(pole_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id not in set(list_agents(pole_id)):
        return {
            "pole_id": pole_id,
            "agent_id": agent_id,
            "status": "FAILED",
            "result": {"reason": "unknown_agent"},
            "external_execution": False,
        }
    handler = _HANDLERS.get(agent_id)
    if handler is None:
        from app.catalog_ops import local_dossier

        status, result = "COMPLETED", local_dossier(payload, {"named_in_source": False})
    else:
        status, result = handler(payload or {})
    from app.common_intelligence import attach

    return attach("pole_id", pole_id, agent_id, status, result, payload)


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]
