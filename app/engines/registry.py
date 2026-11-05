"""Fundamental engines shared by OMNI and later specialists.

Each engine reuses a validated kernel class when that class does not open
the user memory file. Azure is named as a future provider and is not called.
"""

from __future__ import annotations

from typing import Any, Callable

from app.cognitive_super_core.cognition import (
    CanonicalContext,
    CompiledPlan,
    CounterfactualSimulator,
    GoalConflictResolver,
    MissionEngine,
    PredictiveIntentEngine,
    WorldModelLayer,
    scrub_text,
)
from app.cognitive_super_core.contracts import EpistemicKind, utc_now
from app.cognitive_super_core.memory_layer import (
    ContradictionEngine,
    MemoryEntry,
    MemoryGenome,
    ProvenanceGraph,
)
from app.cognitive_super_core.orchestration import (
    DecisionFabric,
    FailureLearning,
    PermissionBoundary,
    ReflectionLoop,
    SelfEvaluationLayer,
)
from app.personal_assistant.assistant import compute_placement

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


class _RamPort:
    def __init__(self) -> None:
        self.data: dict[str, dict[str, Any]] = {}

    def remember(self, user_id: str, key: str, value: Any) -> None:
        self.data.setdefault(user_id, {})[key] = value

    def recall(self, user_id: str, key: str) -> Any | None:
        return self.data.get(user_id, {}).get(key)

    def all_memories(self, user_id: str) -> dict[str, Any]:
        return dict(self.data.get(user_id, {}))


def _absent(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "NOT_CONNECTED", {"connected": False, "azure_used": False, **flags}

    return handle


def _blocked(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "BLOCKED", {"connected": False, "azure_used": False, **flags}

    return handle


def _intent(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    context = CanonicalContext(context_id="ctx-engine", utterance=text, channels=[], gaps=[], summary="", confidence=0.0)
    predicted = PredictiveIntentEngine().predict(text, context)
    return "COMPLETED", {
        "label": None if predicted is None else predicted.label,
        "authorized_action": False,
        "azure_used": False,
    }


def _reasoning(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    plan = CompiledPlan(
        plan_id="plan-engine",
        intent=text,
        goal=text,
        constraints=_strings(payload.get("constraints")),
        required_capabilities=["context_fusion"],
        tools=[],
        agents=[],
        steps=[],
        verification=[],
        output="execution_contract",
        permission_ceiling="PREPARE",
    )
    scenarios = [item.as_dict() for item in CounterfactualSimulator().simulate(plan)]
    return "COMPLETED", {"scenarios": scenarios, "forecast_guaranteed": False, "azure_used": False}


def _decision(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    reasoned = _reasoning(payload)[1]
    conflict = GoalConflictResolver().resolve(text, _strings(payload.get("goals")))
    record = DecisionFabric().choose(
        objective=text,
        scenarios=reasoned["scenarios"],
        constraints=_strings(payload.get("constraints")),
        evidence=_strings(payload.get("evidence")),
        conflict=conflict,
    )
    body = record.as_dict()
    body["executed"] = False
    body["azure_used"] = False
    return "COMPLETED", body


def _mission(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mission = MissionEngine(MemoryGenome(_RamPort())).create(
        "engine-local",
        str(payload.get("text") or "objectif"),
        constraints=_strings(payload.get("constraints")),
    )
    body = mission.as_dict()
    body["persisted_to_user_disk"] = False
    body["azure_used"] = False
    return "COMPLETED", body


def _reflection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = ReflectionLoop().review(
        understood=bool(payload.get("text")),
        used_memory=bool(payload.get("used_memory")),
        contradiction=bool(payload.get("contradiction")),
        answers_request=bool(payload.get("answers_request")),
    )
    verdict = _evaluation(payload)[1]["verdict"]
    passes = payload.get("passes") if _whole(payload.get("passes")) else 1
    report["deepen"] = bool(report["should_correct"] or verdict in {"FAIL", "REVIEW"}) and passes < 2
    report["loop_started"] = False
    report["azure_used"] = False
    return "COMPLETED", report


def _evaluation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    evidence = payload.get("evidence") if isinstance(payload.get("evidence"), list) else []
    report = SelfEvaluationLayer().evaluate(
        failed=bool(payload.get("failed")),
        complete=bool(payload.get("complete", True)),
        contradiction=bool(payload.get("contradiction")),
        evidence_count=len(evidence),
    )
    report["azure_used"] = False
    return "COMPLETED", report


def _memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    query = set(_strings([payload.get("query")] if isinstance(payload.get("query"), str) else []))
    found = []
    for item in payload.get("memories") or []:
        if isinstance(item, str) and (not query or any(token in item.lower() for token in query)):
            found.append(item)
    return "COMPLETED", {"memories": found, "disk_touched": False, "azure_used": False}


def _knowledge(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "topics": _strings(payload.get("topics")),
        "sources": _strings(payload.get("sources")),
        "file_written": False,
        "azure_used": False,
    }


def _world(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    layer = WorldModelLayer()
    subject = str(payload.get("subject") or "")
    predicate = str(payload.get("predicate") or "")
    obj = str(payload.get("object") or "")
    if not subject or not predicate or not obj:
        return "COMPLETED", {"statements": [], "persisted": False, "azure_used": False}
    statement = layer.observe(
        "engine-local",
        subject=subject,
        predicate=predicate,
        obj=obj,
        kind=str(payload.get("kind") or EpistemicKind.HYPOTHESIS.value),
        source=str(payload.get("source") or "supplied"),
        confidence=float(payload.get("confidence") or 0.5),
    )
    return "COMPLETED", {"statements": [statement.as_dict()], "persisted": False, "azure_used": False}


def _learning(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    lesson = FailureLearning().learn(
        cause=str(payload.get("cause") or "limite"),
        context=str(payload.get("text") or ""),
    )
    body = lesson.as_dict()
    body["strategy_changed"] = False
    body["azure_used"] = False
    return "COMPLETED", body


def _contradiction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    subject = str(payload.get("subject") or "")
    predicate = str(payload.get("predicate") or "")
    existing = str(payload.get("existing") or "")
    new_value = str(payload.get("new") or "")
    if not subject or not predicate or not existing:
        left = str(payload.get("left") or "").strip().lower()
        right = str(payload.get("right") or "").strip().lower()
        return "COMPLETED", {
            "conflict": bool(left) and bool(right) and left != right,
            "overwritten": False,
            "azure_used": False,
        }
    genome = MemoryGenome(_RamPort())
    genome.add("engine-local", _entry(subject, predicate, existing))
    report = ContradictionEngine().assess(
        genome,
        "engine-local",
        subject=subject,
        predicate=predicate,
        obj=new_value or existing,
    )
    body = report.as_dict()
    body["azure_used"] = False
    return "COMPLETED", body


def _provenance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    entry = _entry(
        str(payload.get("subject") or "sujet"),
        str(payload.get("predicate") or "est"),
        str(payload.get("object") or payload.get("text") or ""),
        source=str(payload.get("source") or "supplied"),
    )
    body = ProvenanceGraph().explain(entry, used_by=_strings(payload.get("used_by"))).as_dict()
    body["stored_external"] = False
    body["azure_used"] = False
    return "COMPLETED", body


def _orchestrator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    from app.agent_ecosystem.orchestrator import AgentOrchestrator

    catalog = AgentOrchestrator(searcher=None).catalog()
    return "COMPLETED", {
        "agents": len(catalog),
        "agents_added": False,
        "parallel_started": False,
        "azure_used": False,
    }


def _registry(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "COMPLETED", {
        "available": ["intent", "mission", "memory", "decision", "local_arithmetic", "syntax_check"],
        "unavailable": ["search", "voice_generation", "vision_detector", "video_render", "azure"],
        "azure_used": False,
    }


def _graph(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.cognitive_super_core.contracts import TaskNode

    steps = _strings(payload.get("steps"))
    parallel = bool(payload.get("parallel"))
    nodes = []
    for index, name in enumerate(steps):
        nodes.append(
            TaskNode(
                task_id=f"task-{index}",
                name=name,
                status="PREPARED",
                parallel_group="wave-1" if parallel else "",
                depends_on=[] if parallel or index == 0 else [f"task-{index - 1}"],
                timeout_ms=30000,
                retries=0,
            ).as_dict()
        )
    return "COMPLETED", {"nodes": nodes, "parallel_started": False, "azure_used": False}


def _fusion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    texts = _strings(payload.get("results"))
    conflict = len(set(texts)) > 1
    return "COMPLETED", {
        "conflict": conflict,
        "selected": texts[0] if len(texts) == 1 else "",
        "vote_is_truth": False,
        "azure_used": False,
    }


def _recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status = str(payload.get("status") or "")
    retries_left = payload.get("retries_left") if _whole(payload.get("retries_left")) else 0
    if status == "FAILED" and retries_left > 0:
        strategy = "retry_within_limit"
    elif status == "FAILED":
        strategy = "report_limit"
    else:
        strategy = "continue"
    return "COMPLETED", {"strategy": strategy, "resumed": False, "loop_running": False, "azure_used": False}


def _tools(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "BLOCKED", {"executed": False, "connector_called": False, "azure_used": False}


def _providers(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "COMPLETED", {
        "selected": "local",
        "providers": {
            "local": {"status": "ready", "configured": True},
            "olmo": {"status": "not_connected", "configured": False, "model_id": "allenai/Olmo-3-7B-Instruct"},
            "azure": {"status": "not_connected", "configured": False},
        },
        "azure_used": False,
    }


def _llm_gateway(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.foundation_model.adapter import get_adapter

    status = get_adapter().status()
    connected = bool(status.get("olmo_connected"))
    return ("COMPLETED" if connected else "NOT_CONNECTED"), {
        "connected": connected,
        "models_called": False,
        "olmo_connected": False,
        "model_id": status.get("model_id"),
        "backend": status.get("backend"),
        "load_allowed": bool((status.get("hardware_gate") or {}).get("allowed")),
        "azure_used": False,
        "payload_ignored": payload is not None,
    }


def _model_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.foundation_model.hardware import load_decision

    decision = load_decision()
    return "NOT_CONNECTED", {
        "connected": False,
        "models_called": False,
        "selected": "none",
        "candidates": ["allenai/Olmo-3-7B-Instruct"],
        "load_allowed": bool(decision.get("allowed")),
        "reasons": list(decision.get("reasons") or []),
        "azure_used": False,
        "payload_ignored": payload is not None,
    }


def _resources(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    battery = payload.get("battery_percent")
    placement = compute_placement(
        online=bool(payload.get("online", True)),
        battery_percent=float(battery) if _number(battery) else None,
    )
    placement["destination"] = "local"
    placement["cloud_connected"] = False
    placement["azure_used"] = False
    return "COMPLETED", placement


def _permission(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    level, authorized = PermissionBoundary().decide(
        utterance=str(payload.get("text") or ""),
        predicted=None,
        sensitive_execute=bool(payload.get("sensitive_execute")),
    )
    return "COMPLETED", {"level": level, "authorized_action": authorized, "azure_used": False}


def _approval(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    action = str(payload.get("action") or "")
    approved = str(payload.get("approved_action") or "")
    sensitive = any(token in action.lower() for token in ("publie", "envoie", "paie", "supprime", "external"))
    if sensitive and approved != action:
        return "BLOCKED", {"executed": False, "reason": "approval_required", "azure_used": False}
    return "COMPLETED", {"executed": False, "prepared": True, "connector_called": False, "azure_used": False}


def _audit(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "trace": {"action": str(payload.get("action") or ""), "status": "recorded_in_result"},
        "stored_external": False,
        "azure_used": False,
    }


def _budget(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    hard = str(payload.get("difficulty") or "") == "hard"
    return "COMPLETED", {"timeout_ms": 30000, "max_passes": 2 if hard else 1, "loop_started": False, "azure_used": False}


def _continuous(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not payload.get("authorized"):
        return "BLOCKED", {"loop_running": False, "reason": "continuous_not_authorized", "azure_used": False}
    return "COMPLETED", {
        "objective": str(payload.get("text") or ""),
        "stop_condition": str(payload.get("stop_condition") or ""),
        "loop_running": False,
        "azure_used": False,
    }


def _privacy(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("send_private"):
        return "BLOCKED", {"remote_send": False, "reason": "private_data_stays_local", "azure_used": False}
    return "COMPLETED", {"text": scrub_text(str(payload.get("text") or "")), "remote_send": False, "azure_used": False}


_HANDLERS: dict[str, Handler] = {
    "intent": _intent,
    "reasoning": _reasoning,
    "decision": _decision,
    "mission": _mission,
    "reflection": _reflection,
    "evaluation": _evaluation,
    "memory": _memory,
    "knowledge": _knowledge,
    "world_model": _world,
    "learning": _learning,
    "contradiction": _contradiction,
    "provenance": _provenance,
    "agent_orchestrator": _orchestrator,
    "capability_registry": _registry,
    "task_graph": _graph,
    "model_router": _model_router,
    "result_fusion": _fusion,
    "recovery": _recovery,
    "llm_gateway": _llm_gateway,
    "multimodal": _absent({"sensors_read": False, "unified": False}),
    "tool_execution": _tools,
    "provider_adapter": _providers,
    "resource_router": _resources,
    "permission": _permission,
    "approval": _approval,
    "audit": _audit,
    "budget_deadline": _budget,
    "continuous_task": _continuous,
    "security_privacy": _privacy,
    "voice": _absent({"transcript_produced": False, "audio_written": False}),
    "vision": _absent({"image_read": False, "detector": "not_connected"}),
    "avatar": _absent({"mesh_generated": False, "lip_sync_rendered": False}),
    "creative": _absent({"frames_rendered": False, "audio_written": False}),
    "search": _absent({"searched": False}),
    "social": _absent({"live_network": False}),
}

_GROUPS: dict[str, tuple[str, ...]] = {
    "brain": ("intent", "reasoning", "decision", "mission", "reflection", "evaluation"),
    "knowledge": ("memory", "knowledge", "world_model", "learning", "contradiction", "provenance"),
    "orchestration": ("agent_orchestrator", "capability_registry", "task_graph", "model_router", "result_fusion", "recovery"),
    "access": ("llm_gateway", "multimodal", "tool_execution", "provider_adapter", "resource_router"),
    "trust": ("permission", "approval", "audit", "budget_deadline", "continuous_task", "security_privacy"),
    "specialized": ("voice", "vision", "avatar", "creative", "search", "social"),
}


def list_engines() -> list[dict[str, str]]:
    rows = []
    for group, engines in _GROUPS.items():
        for engine_id in engines:
            rows.append({"group": group, "engine_id": engine_id})
    return rows


def run_engine(engine_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    handler = _HANDLERS.get(engine_id)
    if handler is None:
        return {
            "engine_id": engine_id,
            "status": "FAILED",
            "result": {"reason": "unknown_engine", "azure_used": False},
            "external_execution": False,
        }
    status, result = handler(payload or {})
    result["azure_used"] = False
    return {
        "engine_id": engine_id,
        "status": status,
        "result": result,
        "external_execution": False,
    }


def _entry(subject: str, predicate: str, obj: str, source: str = "supplied") -> MemoryEntry:
    return MemoryEntry(
        memory_id="mem-engine",
        kind="semantic",
        content=f"{subject} {predicate} {obj}",
        source=source,
        timestamp=utc_now(),
        importance=0.5,
        context="",
        relations=[],
        confidence=0.5,
        provenance_id="prov-engine",
        status="POSSIBLE",
        subject=subject,
        predicate=predicate,
        obj=obj,
    )


def _strings(value: Any) -> list[str]:
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0
