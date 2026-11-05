"""Speed specialties for decisions, answers, coordination, and missions.

The six anti-latency super-agents already cover reasoning, memory, parallel
plans, routing, cache, and calls. These four cover the remaining speed work:
a supplied 4000 ms to 100 ms reading, a held sensitive path, and coordination
that is planned without being started.
"""

from __future__ import annotations

from typing import Any, Callable

from app.anti_latency import registry as latency

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]
_TARGET_MS = 100.0


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _stamp(fn: Handler) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        status, body = fn(payload or {})
        merged = dict(body)
        merged["speed_claimed"] = False
        merged["measured"] = False
        merged["executed"] = False
        merged["models_called"] = False
        merged["parallel_started"] = False
        merged["agents_launched"] = False
        return status, merged

    return handle


def _pair(payload: dict[str, Any]) -> tuple[float | None, float | None]:
    before = payload.get("before_ms")
    after = payload.get("after_ms")
    return (float(before) if _number(before) else None, float(after) if _number(after) else None)


def decision_ratio(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    before, after = _pair(payload)
    ratio = before / after if before is not None and after is not None and after > 0 else None
    return "COMPLETED", {
        "ratio": ratio,
        "within_target": after is not None and after <= _TARGET_MS,
        "target_ms": _TARGET_MS,
        "speed_claimed": False,
        "measured": False,
        "executed": False,
        "models_called": False,
        "agents_launched": False,
    }


def answer_gap(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    before, after = _pair(payload)
    gap = before - after if before is not None and after is not None else None
    return "COMPLETED", {
        "gap_ms": gap,
        "within_target": after is not None and after <= _TARGET_MS,
        "target_ms": _TARGET_MS,
        "speed_claimed": False,
        "measured": False,
        "executed": False,
        "models_called": False,
    }


def answer_report(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    before, after = _pair(payload)
    supplied = before is not None and after is not None
    return "COMPLETED", {
        "supplied": supplied,
        "speed_claimed": False,
        "measured": False,
        "executed": False,
        "models_called": False,
        "continued": False,
    }


def mission_continue(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = payload.get("text") if isinstance(payload.get("text"), str) else ""
    return "COMPLETED", {
        "ready": bool(text.strip()),
        "continued": False,
        "agents_launched": False,
        "executed": False,
        "speed_claimed": False,
        "measured": False,
        "models_called": False,
    }


def coordination_count(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = [item for item in payload.get("specialists") or [] if isinstance(item, str)]
    return "COMPLETED", {
        "specialists": len(names),
        "agents_launched": False,
        "parallel_started": False,
        "executed": False,
        "speed_claimed": False,
        "measured": False,
        "models_called": False,
    }


_HANDLERS: dict[str, Handler] = {
    "spd_decision_ratio": decision_ratio,
    "spd_decision_hold": _stamp(latency._route_guard),
    "spd_decision_checks": _stamp(latency._verification_keeper),
    "spd_decision_budget": _stamp(latency._budget_cap),
    "spd_decision_local": _stamp(latency._local_first),
    "spd_decision_quality": _stamp(latency._quality_floor),
    "spd_decision_order": _stamp(latency._dependency_sorter),
    "spd_decision_retry": _stamp(latency._retry_cap),
    "spd_decision_parallel": _stamp(latency._parallel_plan),
    "spd_decision_scope": _stamp(latency._user_partition),
    "spd_answer_gap": answer_gap,
    "spd_answer_early": _stamp(latency._early_answer_gate),
    "spd_answer_path": _stamp(latency._depth_selector),
    "spd_answer_stop": _stamp(latency._reflection_limiter),
    "spd_answer_evidence": _stamp(latency._duplicate_evidence_folder),
    "spd_answer_sensitive": _stamp(latency._sensitive_skip),
    "spd_answer_floor": _stamp(latency._quality_floor),
    "spd_answer_prune": _stamp(latency._redundant_step_pruner),
    "spd_answer_cost": _stamp(latency._step_cost_estimator),
    "spd_answer_report": answer_report,
    "spd_coordination_width": _stamp(latency._width_cap),
    "spd_coordination_order": _stamp(latency._dependency_sorter),
    "spd_coordination_groups": _stamp(latency._independent_grouper),
    "spd_coordination_serial": _stamp(latency._serial_guard),
    "spd_coordination_join": _stamp(latency._join_point),
    "spd_coordination_failure": _stamp(latency._failure_stop),
    "spd_coordination_permission": _stamp(latency._permission_before_parallel),
    "spd_coordination_skip": _stamp(latency._delegation_skip),
    "spd_coordination_path": _stamp(latency._critical_path),
    "spd_coordination_count": coordination_count,
    "spd_mission_timeout": _stamp(latency._timeout_marker),
    "spd_mission_retry": _stamp(latency._retry_cap),
    "spd_mission_idle": _stamp(latency._idle_gap),
    "spd_mission_calls": _stamp(latency._call_plan),
    "spd_mission_duplicates": _stamp(latency._duplicate_call_folder),
    "spd_mission_size": _stamp(latency._payload_sizer),
    "spd_mission_serial": _stamp(latency._serial_blocker),
    "spd_mission_connector": _stamp(latency._connector_skip),
    "spd_mission_batch": _stamp(latency._batch_suggester),
    "spd_mission_continue": mission_continue,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("spd_decision", "Rapidité des décisions", tuple(list(_HANDLERS)[0:10])),
    ("spd_answer", "Rapidité des réponses", tuple(list(_HANDLERS)[10:20])),
    ("spd_coordination", "Rapidité de la coordination", tuple(list(_HANDLERS)[20:30])),
    ("spd_mission", "Rapidité des missions", tuple(list(_HANDLERS)[30:40])),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [{"super_id": super_id, "name": name, "agents": list(agents)} for super_id, name, agents in _SUPERS]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(agents)
    return []


def run_agent(super_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id not in set(list_agents(super_id)):
        return {"super_id": super_id, "agent_id": agent_id, "status": "FAILED", "result": {"reason": "unknown_agent"}, "external_execution": False}
    status, result = _HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)
