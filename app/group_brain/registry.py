"""Ten brain super-intelligences. They call the existing OMNI pieces.

Reasoner, reflection, predictive intelligence, and learning also carry the
discovery roles: depth, alternatives, assumptions, contradictions, evidence,
hypotheses, stopping, cost, and confidence. World model and learning also
carry knowledge gaps, sources, links, provenance, literature, conflicts,
updates, and quality. Search stays routed and uncalled.

They do not start a second orchestrator, a second kernel cycle, a model,
or a write to the user memory file.
"""

from __future__ import annotations

import math
from typing import Any, Callable

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.agent_ecosystem.runtime import AgentOutput
from app.anti_latency.registry import run_agent as run_latency
from app.cognitive_super_core.cognition import ConflictResolution
from app.cognitive_super_core.orchestration import (
    CapabilityRegistry,
    CognitiveRouter,
    DecisionFabric,
    ReflectionLoop,
    SelfEvaluationLayer,
)
from app.cognitive_super_core.orchestration import _DELEGATED_AGENTS, _FUTURE_UNAVAILABLE
from app.group_personal.registry import run_agent as run_personal
from app.personal_assistant.assistant import split_commands

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_SENSITIVE = ("supprime", "publie", "envoie", "paie")
_UNAVAILABLE_TOOLS = frozenset({"search", "voice", "vision", "avatar", "creative", "azure", "llm_gateway", "model_router"})
_MISSIONS: dict[str, dict[str, Any]] = {}
_CHECKPOINTS: dict[str, dict[str, Any]] = {}
_DECISIONS: list[dict[str, Any]] = []
_ORCHESTRATOR: AgentOrchestrator | None = None


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", body


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text")
    return value if isinstance(value, str) else ""


def _sensitive(text: str) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in _SENSITIVE)


def _orchestrator() -> AgentOrchestrator:
    global _ORCHESTRATOR
    if _ORCHESTRATOR is None:
        _ORCHESTRATOR = AgentOrchestrator()
    return _ORCHESTRATOR


def _catalog() -> set[str]:
    return {str(row.get("agent_id")) for row in _orchestrator().catalog() if row.get("agent_id")}


def intent_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = CognitiveRouter().route(_text(payload))
    return _done({"route": route, "kernel_called": False, "second_brain": False})


def capability_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = CognitiveRouter().route(_text(payload))
    capability = CapabilityRegistry().get(route)
    available = bool(capability and capability.available)
    return _done({"capability": route, "available": available, "kernel_called": False})


def context_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    allowed = set(_strings(payload.get("authorized")))
    context = payload.get("context") if isinstance(payload.get("context"), dict) else {}
    kept = {key: value for key, value in context.items() if key in allowed}
    return _done({"context": kept, "disk_touched": False})


def agent_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = CognitiveRouter().route(_text(payload))
    catalog = _catalog()
    selected = _DELEGATED_AGENTS.get(route, "")
    if not selected and route in catalog:
        selected = route
    if not selected and route == "direct_response" and "omni_listener" in catalog:
        selected = "omni_listener"
    return _done({
        "agent_id": selected,
        "available": route not in _FUTURE_UNAVAILABLE,
        "agents_launched": False,
        "catalog_size": len(catalog),
    })


def tool_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tools = [item for item in _strings(payload.get("tools")) if item not in _UNAVAILABLE_TOOLS]
    return _done({"tools": tools, "called": False, "models_called": False})


def model_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return _done({"selected": None, "connected": False, "models_called": False})


def parallel_executor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    planned = run_latency("al_parallel", "dependency_sorter", payload)
    body = dict(planned["result"])
    body["status"] = planned["status"]
    body["threads_started"] = False
    body["kernel_called"] = False
    return planned["status"], body


def priority_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rank = {"high": 0, "normal": 1, "low": 2}
    tasks = [item for item in payload.get("tasks") or [] if isinstance(item, dict) and isinstance(item.get("task_id"), str)]
    ordered = sorted(tasks, key=lambda item: rank.get(str(item.get("priority") or "normal"), 1))
    return _done({"order": [item["task_id"] for item in ordered], "executed": False})


def result_fusioner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parts = [str(item.get("text")) for item in payload.get("parts") or [] if isinstance(item, dict) and isinstance(item.get("text"), str)]
    return _done({"text": " ".join(parts), "second_brain": False})


def response_composer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parts = _strings(payload.get("parts"))
    return _done({"text": " ".join(parts), "absolute_certainty": False, "kernel_called": False})


def model_capability_profiler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, discovered = capability_discovery({})
    connected = model_router({})[1]
    profiles = [{"model": name, "available": False, "connected": False} for name in _strings(payload.get("models"))]
    return _done({
        "profiles": profiles,
        "search_available": discovered["search_available"],
        "connected": connected["connected"],
        "models_called": False,
        "agents_launched": False,
    })


def model_task_matcher(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    routed = run_latency("al_routing", "availability_filter", payload)
    allowed = routed["result"].get("allowed") if isinstance(routed["result"].get("allowed"), list) else []
    return _done({
        "matched": allowed,
        "selected": allowed[0] if allowed else None,
        "connected": False,
        "models_called": False,
        "agents_launched": False,
    })


def model_agreement_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = agent_consensus(payload)
    body["models_called"] = False
    body["second_brain"] = False
    return status, body


def model_disagreement_investigator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = agent_arbitration(payload)
    body["vote_is_truth"] = False
    body["models_called"] = False
    return status, body


def model_output_validator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = final_validator({
        "text": payload.get("output"),
        "failed": payload.get("failed"),
        "contradiction": payload.get("contradiction"),
    })
    body["used"] = False
    body["models_called"] = False
    body["absolute_certainty"] = False
    return status, body


def mission_planner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    steps = split_commands(_text(payload))
    return _done({"steps": steps, "persisted": False, "executed": False})


def task_decomposer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return mission_planner(payload)


def autonomous_executor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    steps = _strings(payload.get("steps")) or split_commands(_text(payload))
    if any(_sensitive(step) for step in steps) and payload.get("confirmed") is not True:
        return "BLOCKED", {"executed": False, "reason": "confirmation_required"}
    return _done({"steps": steps, "executed": False, "authorized_action": False})


def observation_loop(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    observations = _strings(payload.get("observations"))
    return _done({"count": len(observations), "loop_running": False})


def self_corrector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    alternatives = _strings(payload.get("alternatives"))
    return _done({"alternative": alternatives[0] if alternatives else "", "retried": False})


def recovery_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    error = str(payload.get("error") or "")
    return _done({"plan": "retry" if error else "", "retried": False})


def long_running_task_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    started = payload.get("started_ms")
    now = payload.get("now_ms")
    budget = payload.get("budget_ms")
    if not all(_number(item) for item in (started, now, budget)):
        return _done({"open": False, "tracked": False})
    return _done({"open": float(now) - float(started) < float(budget), "tracked": True, "disk_touched": False})


def checkpoint_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mission_id = str(payload.get("mission_id") or "")
    step = str(payload.get("step") or "")
    if mission_id and step:
        _CHECKPOINTS[mission_id] = {"step": step}
    saved = _CHECKPOINTS.get(mission_id, {})
    return _done({"step": saved.get("step", ""), "disk_touched": False})


def escalation_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    escalate = bool(payload.get("blocked")) or bool(str(payload.get("error") or ""))
    return _done({"escalate": escalate, "sent": False})


def completion_verifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    reached = payload.get("expected") == payload.get("actual") and payload.get("expected") is not None
    return _done({"reached": reached, "executed": False})


def logical_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    statements = _strings(payload.get("statements"))
    contradiction = any(item.startswith("non ") and item[4:] in statements for item in statements)
    return _done({"contradiction": contradiction, "count": len(statements)})


def causal_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    cause = str(payload.get("cause") or "")
    effect = str(payload.get("effect") or "")
    return _done({"cause": cause, "effect": effect, "linked": bool(cause and effect), "is_fact": False})


def mathematical_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    solved = run_personal("metric_calculator", "math_solver", {"expression": payload.get("expression")})
    return _done({"value": solved["result"].get("value"), "solved": solved["result"].get("solved"), "proof": False})


def symbolic_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    facts = set(_strings(payload.get("facts")))
    conclusions = []
    for rule in payload.get("rules") or []:
        if isinstance(rule, dict) and rule.get("if") in facts and isinstance(rule.get("then"), str):
            conclusions.append(rule["then"])
    return _done({"conclusions": conclusions, "applied": False})


def probabilistic_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    probability = payload.get("probability")
    if not _number(probability) or not 0 <= float(probability) <= 1:
        return _done({"accepted": False, "certainty": False})
    return _done({"probability": float(probability), "accepted": True, "certainty": False})


def temporal_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    events = [item for item in payload.get("events") or [] if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("at"))]
    events.sort(key=lambda item: float(item["at"]))
    return _done({"order": [item["name"] for item in events], "is_fact": False})


def spatial_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _number(payload.get("x")) or not _number(payload.get("y")):
        return _done({"distance": None})
    return _done({"distance": math.hypot(float(payload["x"]), float(payload["y"]))})


def social_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    relations = [item for item in payload.get("relations") or [] if isinstance(item, dict) and isinstance(item.get("kind"), str)]
    return _done({"count": len(relations), "inferred": False})


def counterfactual_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    alternative = str(payload.get("alternative") or "")
    return _done({"alternative": alternative, "is_fact": False})


def meta_reasoner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload).lower()
    if any(token in text for token in ("+", "*", "calcul")):
        method = "mathematical"
    elif "parce que" in text or "cause" in text:
        method = "causal"
    else:
        method = "logical"
    return _done({"method": method, "kernel_called": False})


def _listed(payload: dict[str, Any], key: str) -> tuple[str, dict[str, Any]]:
    return _done({"items": _strings(payload.get(key)), "fetched": False})


def entity_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _listed(payload, "entities")


def environment_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    place = str(payload.get("place") or "")
    return _done({"place": place, "known": bool(place), "fetched": False})


def event_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"name": str(payload.get("name") or ""), "at": payload.get("at"), "fetched": False})


def temporal_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return temporal_reasoner(payload)


def causal_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return causal_reasoner(payload)


def social_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return social_reasoner(payload)


def device_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    devices = _strings(payload.get("devices"))
    return _done({"devices": devices, "connected": False})


def application_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _listed(payload, "applications")


def physical_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mass = payload.get("mass")
    if not _number(mass):
        return _done({"weight": None, "simulated": False})
    return _done({"weight": float(mass) * 9.81, "simulated": False})


def world_state_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    previous = payload.get("previous") if isinstance(payload.get("previous"), dict) else {}
    current = payload.get("current") if isinstance(payload.get("current"), dict) else {}
    changed = sorted(key for key in set(previous) | set(current) if previous.get(key) != current.get(key))
    return _done({"changed": changed, "disk_touched": False})


def self_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = SelfEvaluationLayer().evaluate(
        failed=payload.get("failed") is True,
        complete=payload.get("complete") is True,
        contradiction=payload.get("contradiction") is True,
        evidence_count=len(_strings(payload.get("evidence"))),
    )
    report["kernel_called"] = False
    return "COMPLETED", report


def confidence_estimator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    evidence = len(_strings(payload.get("evidence")))
    confidence = 0.7 if evidence else 0.45
    return _done({"confidence": confidence, "confidence_is_not_truth": True})


def error_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    errors = _strings(payload.get("errors"))
    return _done({"errors": errors, "found": bool(errors)})


def bias_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = _strings(payload.get("options"))
    return _done({"narrow": len(options) == 1, "corrected": False})


def reasoning_critic(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    steps = _strings(payload.get("steps"))
    return _done({"repeated": len(steps) != len(set(steps)), "count": len(steps)})


def answer_critic(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    answer = str(payload.get("answer") or "").strip()
    return _done({"complete": bool(answer), "absolute_certainty": False})


def plan_critic(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    steps = _strings(payload.get("steps"))
    return _done({"acceptable": bool(steps), "executed": False})


def action_critic(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    hold = _sensitive(_text(payload)) and payload.get("confirmed") is not True
    return _done({"hold": hold, "executed": False})


def reflection_loop(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = ReflectionLoop().review(
        understood=bool(_text(payload).strip()),
        used_memory=False,
        contradiction=payload.get("contradiction") is True,
        answers_request=payload.get("answers_request") is True,
    )
    report["kernel_called"] = False
    return "COMPLETED", report


def final_validator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    accepted = payload.get("failed") is not True and payload.get("contradiction") is not True and not _sensitive(_text(payload))
    return _done({"accepted": accepted, "executed": False})


def mission_registry(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mission_id = str(payload.get("mission_id") or "")
    objective = _text(payload)
    if mission_id and objective:
        _MISSIONS.setdefault(mission_id, {"objective": objective, "state": "created"})
    return _done({"known": mission_id in _MISSIONS, "disk_touched": False})


def mission_scheduler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = [item for item in payload.get("missions") or [] if isinstance(item, dict) and isinstance(item.get("mission_id"), str) and _number(item.get("at"))]
    items.sort(key=lambda item: float(item["at"]))
    return _done({"order": [item["mission_id"] for item in items], "executed": False})


def mission_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mission_id = str(payload.get("mission_id") or "")
    state = str(payload.get("state") or "")
    if mission_id and state in {"created", "running", "waiting", "done", "failed"}:
        _MISSIONS.setdefault(mission_id, {})["state"] = state
    current = _MISSIONS.get(mission_id, {}).get("state", "")
    return _done({"state": current, "disk_touched": False})


def mission_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    allowed = set(_strings(payload.get("authorized")))
    context = payload.get("context") if isinstance(payload.get("context"), dict) else {}
    kept = {key: value for key, value in context.items() if key in allowed}
    return _done({"context": kept, "disk_touched": False})


def mission_priority(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    missions = []
    for item in payload.get("missions") or []:
        if not isinstance(item, dict):
            continue
        row = dict(item)
        if not isinstance(row.get("task_id"), str) and isinstance(row.get("mission_id"), str):
            row["task_id"] = row["mission_id"]
        missions.append(row)
    return priority_manager({"tasks": missions})


def mission_dependency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    planned = parallel_executor(payload)
    return planned


def mission_retry(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    attempts = payload.get("attempts")
    limit = payload.get("limit")
    allowed = _whole(attempts) and _whole(limit) and int(attempts) < int(limit)
    return _done({"allowed": allowed, "retried": False})


def mission_timeout(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    elapsed = payload.get("elapsed_ms")
    limit = payload.get("limit_ms")
    if not _number(elapsed) or not _number(limit):
        return _done({"timed_out": False, "killed": False})
    return _done({"timed_out": float(elapsed) > float(limit), "killed": False})


def mission_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    saved = checkpoint_manager(payload)[1]
    return _done({"step": saved["step"], "retried": False, "disk_touched": False})


def mission_archive(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mission_id = str(payload.get("mission_id") or "")
    if mission_id in _MISSIONS:
        _MISSIONS[mission_id]["state"] = "archived"
    return _done({"archived": _MISSIONS.get(mission_id, {}).get("state") == "archived", "disk_touched": False})


def _prediction(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body["prediction_is_fact"] = False
    return "COMPLETED", body


def intent_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _prediction({"route": CognitiveRouter().route(_text(payload))})


def need_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload).lower()
    need = "rappel" if "rappel" in text else ""
    return _prediction({"need": need})


def action_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    actions = _strings(payload.get("actions"))
    return _prediction({"next": actions[0] if actions else ""})


def risk_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _prediction({"risk": _sensitive(_text(payload))})


def trend_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts = payload.get("counts") if isinstance(payload.get("counts"), dict) else {}
    ranked = [(int(value), key) for key, value in counts.items() if isinstance(key, str) and _whole(value)]
    ranked.sort(reverse=True)
    return _prediction({"top": ranked[0][1] if ranked else ""})


def behavior_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[str, int] = {}
    for item in _strings(payload.get("events")):
        counts[item] = counts.get(item, 0) + 1
    repeated = [item for item, count in counts.items() if count >= 2]
    return _prediction({"repeated": repeated, "inferred": False})


def resource_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rate = payload.get("rate")
    count = payload.get("count")
    estimate = float(rate) * float(count) if _number(rate) and _number(count) else None
    return _prediction({"estimate": estimate})


def failure_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _prediction({"likely": bool(str(payload.get("error") or ""))})


def context_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = set(_text(payload).lower().split())
    hints = [item for item in _strings(payload.get("hints")) if item.lower() in text]
    return _prediction({"hints": hints})


def opportunity_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    interests = set(_strings(payload.get("interests")))
    matches = [item for item in _strings(payload.get("options")) if item in interests]
    return _prediction({"matches": matches})


def decision_matrix(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = [item for item in payload.get("options") or [] if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("score"))]
    options.sort(key=lambda item: float(item["score"]), reverse=True)
    return _done({"chosen": options[0]["name"] if options else "", "executed": False})


def cost_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = [item for item in payload.get("options") or [] if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("cost"))]
    options.sort(key=lambda item: float(item["cost"]))
    return _done({"cheapest": options[0]["name"] if options else ""})


def risk_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = [item for item in payload.get("options") or [] if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("risk"))]
    options.sort(key=lambda item: float(item["risk"]), reverse=True)
    return _done({"highest": options[0]["name"] if options else ""})


def benefit_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = [item for item in payload.get("options") or [] if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("benefit"))]
    options.sort(key=lambda item: float(item["benefit"]), reverse=True)
    return _done({"highest": options[0]["name"] if options else ""})


def constraint_solver(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    required = set(_strings(payload.get("required")))
    available = set(_strings(payload.get("available")))
    missing = sorted(required - available)
    return _done({"missing": missing, "satisfied": not missing and bool(required)})


def utility_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = []
    for item in payload.get("options") or []:
        if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("benefit")) and _number(item.get("cost")):
            options.append((float(item["benefit"]) - float(item["cost"]), item["name"]))
    options.sort(reverse=True)
    return _done({"chosen": options[0][1] if options else "", "applied": False})


def tradeoff_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = str(payload.get("left") or "")
    right = str(payload.get("right") or "")
    return _done({"pair": [left, right] if left and right else [], "decided": False})


def priority_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return decision_matrix(payload)


def decision_explainer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = _strings(payload.get("options"))
    record = DecisionFabric().choose(
        objective=_text(payload) or "choix",
        scenarios=[{"name": name} for name in options],
        constraints=_strings(payload.get("constraints")),
        evidence=_strings(payload.get("evidence")),
        conflict=ConflictResolution(detected=False, priorities=[], reason="", compromise=""),
    )
    body = record.as_dict()
    body["kernel_called"] = False
    return "COMPLETED", body


def decision_auditor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    choice = str(payload.get("choice") or "")
    if choice:
        _DECISIONS.append({"choice": choice})
    return _done({"recorded": bool(choice), "count": len(_DECISIONS), "disk_touched": False})


def _votes(payload: dict[str, Any]) -> list[dict[str, str]]:
    votes = []
    for item in payload.get("votes") or []:
        if isinstance(item, dict) and isinstance(item.get("agent_id"), str) and isinstance(item.get("answer"), str):
            votes.append({"agent_id": item["agent_id"], "answer": item["answer"]})
    return votes


def _outputs(votes: list[dict[str, str]]) -> list[AgentOutput]:
    outputs = []
    for vote in votes:
        outputs.append(
            AgentOutput(
                task_id=vote["agent_id"],
                mission_id="",
                agent_id=vote["agent_id"],
                status="COMPLETED",
                result={"answer": vote["answer"]},
                confidence=0.5,
                evidence=[],
                artifacts=[],
                errors=[],
                side_effects=[],
                recommendations=[],
                next_actions=[],
                state_history=["COMPLETED"],
            )
        )
    return outputs


def agent_negotiator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    votes = _votes(payload)
    return _done({"agents": [item["agent_id"] for item in votes], "agents_launched": False})


def agent_consensus(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = _orchestrator().consensus(_outputs(_votes(payload)))
    report["agents_launched"] = False
    return "COMPLETED", report


def agent_voting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[str, int] = {}
    for vote in _votes(payload):
        counts[vote["answer"]] = counts.get(vote["answer"], 0) + 1
    winner = sorted(counts, key=counts.get, reverse=True)[0] if counts else ""
    return _done({"winner": winner, "vote_is_truth": False, "agents_launched": False})


def agent_arbitration(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    answers = {vote["answer"] for vote in _votes(payload)}
    rule = str(payload.get("rule") or "")
    chosen = _votes(payload)[0]["answer"] if len(answers) > 1 and rule == "first" and _votes(payload) else ""
    return _done({"disagreement": len(answers) > 1, "chosen": chosen, "agents_launched": False})


def task_contract(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"objective": _text(payload), "done_when": str(payload.get("done_when") or ""), "executed": False})


def agent_reputation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    scores = [item for item in payload.get("scores") or [] if isinstance(item, dict) and isinstance(item.get("agent_id"), str) and _number(item.get("score"))]
    scores.sort(key=lambda item: float(item["score"]), reverse=True)
    return _done({"highest": scores[0]["agent_id"] if scores else "", "learned": False})


def agent_capability_match(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    skill = str(payload.get("skill") or "")
    matched = []
    for item in payload.get("agents") or []:
        if isinstance(item, dict) and skill and skill in _strings(item.get("skills")) and isinstance(item.get("agent_id"), str):
            matched.append(item["agent_id"])
    return _done({"matched": matched, "agents_launched": False})


def agent_conflict_resolver(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    answers = {vote["answer"] for vote in _votes(payload)}
    return _done({"conflict": len(answers) > 1, "agents_launched": False})


def agent_escalation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    answers = {vote["answer"] for vote in _votes(payload)}
    return _done({"escalate": len(answers) > 1, "sent": False})


def council_validator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = agent_consensus(payload)[1]
    return _done({"coherent": report.get("verdict") == "AGREEMENT", "vote_is_truth": False, "agents_launched": False})


def interaction_learner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"feedback": _strings(payload.get("feedback")), "learned": False, "disk_touched": False})


def failure_learner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    error = str(payload.get("error") or "")
    return _done({"lesson": error, "learned": False, "modifies_source_code": False})


def skill_learner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"skills": _strings(payload.get("skills")), "learned": False})


def preference_learner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    preferences = payload.get("preferences") if isinstance(payload.get("preferences"), dict) else {}
    return _done({"keys": [key for key in preferences if isinstance(key, str)], "learned": False, "disk_touched": False})


def strategy_learner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    options = [item for item in payload.get("options") or [] if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("score"))]
    options.sort(key=lambda item: float(item["score"]), reverse=True)
    return _done({"preferred": options[0]["name"] if options else "", "applied": False})


def model_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return _done({"connected": False, "models_called": False, "score": None})


def capability_discovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    available = [item.capability_id for item in CapabilityRegistry().list_all() if item.available]
    unavailable = [item.capability_id for item in CapabilityRegistry().list_all() if not item.available]
    return _done({"available_count": len(available), "search_available": "omni_search" not in unavailable and "omni_search" in available, "models_called": False})


def skill_evolution(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    current = _strings(payload.get("skills"))
    proposed = str(payload.get("proposed") or "")
    return _done({"proposed": proposed if proposed and proposed not in current else "", "applied": False})


def learning_planner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"steps": _strings(payload.get("steps")), "executed": False})


def _latency(agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = run_latency("al_reasoning", agent_id, payload)
    return result["status"], dict(result["result"])


def adaptive_thinking_controller(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = _latency("depth_selector", payload)
    risk = _sensitive(_text(payload))
    if risk:
        body["passes"] = max(int(body.get("passes") or 1), 2)
        body["path"] = "full"
    body["risk"] = risk
    body["checks_skipped"] = False
    body["authorized_action"] = False
    body["kernel_called"] = False
    return status, body


def reasoning_depth_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = SelfEvaluationLayer().evaluate(
        failed=payload.get("failed") is True,
        complete=payload.get("complete") is True,
        contradiction=payload.get("contradiction") is True,
        evidence_count=len(_strings(payload.get("evidence"))),
    )
    return _done({"sufficient": report["verdict"] == "PASS", "verdict": report["verdict"], "kernel_called": False})


def alternative_solution_explorer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = decision_matrix(payload)
    options = [item for item in payload.get("options") or [] if isinstance(item, dict) and isinstance(item.get("name"), str) and _number(item.get("score"))]
    options.sort(key=lambda item: float(item["score"]), reverse=True)
    body["options"] = [item["name"] for item in options]
    body["compared"] = len(options) >= 2
    body["generated"] = False
    body["kernel_called"] = False
    return status, body


def hidden_assumption_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    evidence = {item.lower() for item in _strings(payload.get("evidence"))}
    assumptions = [claim for claim in _strings(payload.get("claims")) if claim.lower() not in evidence]
    return _done({"assumptions": assumptions, "found": bool(assumptions), "invented": False})


def contradiction_resolver(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = logical_reasoner(payload)
    if body.get("contradiction") is True:
        body["resolution"] = "hold_both"
    else:
        body["resolution"] = "none"
    body["resolved"] = False
    body["overwritten"] = False
    return status, body


def evidence_strength_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, folded = _latency("duplicate_evidence_folder", payload)
    evidence = folded.get("evidence") if isinstance(folded.get("evidence"), list) else []
    _confidence_status, confidence = confidence_estimator({"evidence": evidence})
    count = len(evidence)
    if count >= 2:
        strength = "supported"
    elif count == 1:
        strength = "limited"
    else:
        strength = "none"
    return _done({
        "evidence": evidence,
        "count": count,
        "strength": strength,
        "confidence": confidence["confidence"],
        "confidence_is_not_truth": True,
        "invented": False,
    })


def hypothesis_tester(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    hypothesis = str(payload.get("hypothesis") or "").strip()
    data = _strings(payload.get("data"))
    matched = [item for item in data if hypothesis and item.lower() == hypothesis.lower()]
    contradicted = any(hypothesis and (item.lower() == f"non {hypothesis.lower()}" or hypothesis.lower() == f"non {item.lower()}") for item in data)
    return _prediction({
        "matched": matched,
        "supported": bool(matched) and not contradicted,
        "contradicted": contradicted,
        "tested": bool(hypothesis),
    })


def stopping_criterion_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = SelfEvaluationLayer().evaluate(
        failed=payload.get("failed") is True,
        complete=payload.get("complete") is True,
        contradiction=payload.get("contradiction") is True,
        evidence_count=len(_strings(payload.get("evidence"))),
    )
    _status, cap = _latency("budget_cap", payload)
    passes = payload.get("passes")
    used = passes if isinstance(passes, int) and not isinstance(passes, bool) and passes >= 0 else 0
    quality = report["verdict"] == "PASS"
    limit = used > 0 and used >= int(cap.get("passes") or 0)
    if quality:
        reason = "quality"
    elif limit:
        reason = "limit"
    else:
        reason = ""
    return _done({
        "stop": quality or limit,
        "reason": reason,
        "verdict": report["verdict"],
        "loop_started": False,
        "checks_skipped": False,
    })


def reasoning_cost_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = _latency("redundant_step_pruner", payload)
    body["gain_claimed"] = False
    body["learned"] = False
    body["disk_touched"] = False
    return status, body


def final_confidence_calibrator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = confidence_estimator(payload)
    if payload.get("contradiction") is True:
        body["confidence"] = min(float(body["confidence"]), 0.4)
    body["calibrated"] = True
    body["confidence_is_not_truth"] = True
    return status, body


def knowledge_gap_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    known = payload.get("known") if isinstance(payload.get("known"), dict) else {}
    missing = [item for item in _strings(payload.get("required")) if known.get(item) in (None, "")]
    _status, route = tool_router({"tools": ["search", "notes"]})
    return _done({
        "missing": missing,
        "found": bool(missing),
        "tools": route["tools"],
        "called": False,
        "searched": False,
        "fetched": False,
    })


def knowledge_source_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ratings = []
    for item in payload.get("sources") or []:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        if item.get("official") is True:
            reliability = "high"
        elif isinstance(item.get("author"), str) and item.get("author") and (item.get("date") or item.get("year")):
            reliability = "medium"
        else:
            reliability = "low"
        ratings.append({"name": item["name"], "reliability": reliability})
    return _done({"ratings": ratings, "searched": False, "fetched": False})


def cross_domain_linker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    owners: dict[str, list[str]] = {}
    for domain in payload.get("domains") or []:
        if not isinstance(domain, dict) or not isinstance(domain.get("name"), str):
            continue
        for item in _strings(domain.get("items")):
            owners.setdefault(item, [])
            if domain["name"] not in owners[item]:
                owners[item].append(domain["name"])
    links = [{"item": item, "domains": sorted(names)} for item, names in owners.items() if len(names) >= 2]
    return _done({"links": links, "linked": bool(links), "invented": False, "fetched": False})


def fact_hypothesis_separator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups = {"fact": [], "hypothesis": [], "deduction": []}
    for item in payload.get("items") or []:
        if not isinstance(item, dict) or not isinstance(item.get("text"), str):
            continue
        kind = item.get("kind")
        if kind in groups:
            groups[kind].append(item["text"])
    return _done({"facts": groups["fact"], "hypotheses": groups["hypothesis"], "deductions": groups["deduction"], "separated": True, "invented": False})


def knowledge_provenance_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_personal_ia.registry import memory_provenance

    status, body = memory_provenance(payload)
    body["tracked"] = bool(body.get("source"))
    body["searched"] = False
    return status, body


def scientific_literature_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_funet.registry import run_agent as run_funet

    text = str(payload.get("text") or "")
    checked = run_funet("moderation_fact_check", "fact_verifier", {"claim": payload.get("claim"), "sources": [text] if text else []})
    body = dict(checked["result"])
    body["year"] = payload.get("year") if isinstance(payload.get("year"), int) and not isinstance(payload.get("year"), bool) else None
    body["analyzed"] = bool(text)
    body["papers_fetched"] = False
    body["searched"] = False
    return checked["status"], body


def knowledge_conflict_resolver(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_personal_ia.registry import memory_contradiction

    status, body = memory_contradiction(payload)
    body["compared"] = True
    body["searched"] = False
    return status, body


def knowledge_update_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_personal_ia.registry import memory_forgetting

    status, body = memory_forgetting(payload)
    body["outdated"] = body.get("decision") == "review"
    body["searched"] = False
    return status, body


def discovery_hypothesis_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    hypotheses = [f"examiner: {item}" for item in _strings(payload.get("gaps"))]
    return _done({
        "hypotheses": hypotheses,
        "generated": bool(hypotheses),
        "examined": False,
        "prediction_is_fact": False,
        "searched": False,
    })


def knowledge_quality_auditor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = knowledge_consolidator(payload)
    _logic_status, logic = logical_reasoner(payload)
    body["coherent"] = logic.get("contradiction") is not True
    body["searched"] = False
    return status, body


def knowledge_consolidator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = []
    for item in payload.get("items") or []:
        if isinstance(item, dict) and item.get("validated") is True and isinstance(item.get("text"), str):
            kept.append(item["text"])
    return _done({"kept": kept, "written": False, "disk_touched": False})


HANDLERS: dict[str, Handler] = {
    "intent_router": intent_router,
    "capability_router": capability_router,
    "context_router": context_router,
    "agent_router": agent_router,
    "tool_router": tool_router,
    "model_router": model_router,
    "parallel_executor": parallel_executor,
    "priority_manager": priority_manager,
    "result_fusioner": result_fusioner,
    "response_composer": response_composer,
    "model_capability_profiler": model_capability_profiler,
    "model_task_matcher": model_task_matcher,
    "model_agreement_analyzer": model_agreement_analyzer,
    "model_disagreement_investigator": model_disagreement_investigator,
    "model_output_validator": model_output_validator,
    "mission_planner": mission_planner,
    "task_decomposer": task_decomposer,
    "autonomous_executor": autonomous_executor,
    "observation_loop": observation_loop,
    "self_corrector": self_corrector,
    "recovery_manager": recovery_manager,
    "long_running_task_manager": long_running_task_manager,
    "checkpoint_manager": checkpoint_manager,
    "escalation_manager": escalation_manager,
    "completion_verifier": completion_verifier,
    "logical_reasoner": logical_reasoner,
    "causal_reasoner": causal_reasoner,
    "mathematical_reasoner": mathematical_reasoner,
    "symbolic_reasoner": symbolic_reasoner,
    "probabilistic_reasoner": probabilistic_reasoner,
    "temporal_reasoner": temporal_reasoner,
    "spatial_reasoner": spatial_reasoner,
    "social_reasoner": social_reasoner,
    "counterfactual_reasoner": counterfactual_reasoner,
    "meta_reasoner": meta_reasoner,
    "adaptive_thinking_controller": adaptive_thinking_controller,
    "alternative_solution_explorer": alternative_solution_explorer,
    "contradiction_resolver": contradiction_resolver,
    "entity_model": entity_model,
    "environment_model": environment_model,
    "event_model": event_model,
    "temporal_model": temporal_model,
    "causal_model": causal_model,
    "social_model": social_model,
    "device_model": device_model,
    "application_model": application_model,
    "physical_model": physical_model,
    "world_state_tracker": world_state_tracker,
    "knowledge_gap_detector": knowledge_gap_detector,
    "knowledge_source_evaluator": knowledge_source_evaluator,
    "cross_domain_linker": cross_domain_linker,
    "fact_hypothesis_separator": fact_hypothesis_separator,
    "knowledge_provenance_tracker": knowledge_provenance_tracker,
    "scientific_literature_analyzer": scientific_literature_analyzer,
    "self_evaluator": self_evaluator,
    "confidence_estimator": confidence_estimator,
    "error_detector": error_detector,
    "bias_detector": bias_detector,
    "reasoning_critic": reasoning_critic,
    "answer_critic": answer_critic,
    "plan_critic": plan_critic,
    "action_critic": action_critic,
    "reflection_loop": reflection_loop,
    "final_validator": final_validator,
    "reasoning_depth_evaluator": reasoning_depth_evaluator,
    "hidden_assumption_detector": hidden_assumption_detector,
    "evidence_strength_evaluator": evidence_strength_evaluator,
    "stopping_criterion_manager": stopping_criterion_manager,
    "final_confidence_calibrator": final_confidence_calibrator,
    "mission_registry": mission_registry,
    "mission_scheduler": mission_scheduler,
    "mission_state": mission_state,
    "mission_memory": mission_memory,
    "mission_priority": mission_priority,
    "mission_dependency": mission_dependency,
    "mission_retry": mission_retry,
    "mission_timeout": mission_timeout,
    "mission_recovery": mission_recovery,
    "mission_archive": mission_archive,
    "intent_predictor": intent_predictor,
    "need_predictor": need_predictor,
    "action_predictor": action_predictor,
    "risk_predictor": risk_predictor,
    "trend_predictor": trend_predictor,
    "behavior_predictor": behavior_predictor,
    "resource_predictor": resource_predictor,
    "failure_predictor": failure_predictor,
    "context_predictor": context_predictor,
    "opportunity_predictor": opportunity_predictor,
    "hypothesis_tester": hypothesis_tester,
    "decision_matrix": decision_matrix,
    "cost_analyzer": cost_analyzer,
    "risk_analyzer": risk_analyzer,
    "benefit_analyzer": benefit_analyzer,
    "constraint_solver": constraint_solver,
    "utility_optimizer": utility_optimizer,
    "tradeoff_engine": tradeoff_engine,
    "priority_engine": priority_engine,
    "decision_explainer": decision_explainer,
    "decision_auditor": decision_auditor,
    "agent_negotiator": agent_negotiator,
    "agent_consensus": agent_consensus,
    "agent_voting": agent_voting,
    "agent_arbitration": agent_arbitration,
    "task_contract": task_contract,
    "agent_reputation": agent_reputation,
    "agent_capability_match": agent_capability_match,
    "agent_conflict_resolver": agent_conflict_resolver,
    "agent_escalation": agent_escalation,
    "council_validator": council_validator,
    "interaction_learner": interaction_learner,
    "failure_learner": failure_learner,
    "skill_learner": skill_learner,
    "preference_learner": preference_learner,
    "strategy_learner": strategy_learner,
    "model_evaluator": model_evaluator,
    "capability_discovery": capability_discovery,
    "skill_evolution": skill_evolution,
    "learning_planner": learning_planner,
    "knowledge_consolidator": knowledge_consolidator,
    "reasoning_cost_optimizer": reasoning_cost_optimizer,
    "knowledge_conflict_resolver": knowledge_conflict_resolver,
    "knowledge_update_detector": knowledge_update_detector,
    "discovery_hypothesis_generator": discovery_hypothesis_generator,
    "knowledge_quality_auditor": knowledge_quality_auditor,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("brain_orchestrator", "OMNI Orchestrator", (
        "intent_router", "capability_router", "context_router", "agent_router", "tool_router",
        "model_router", "parallel_executor", "priority_manager", "result_fusioner", "response_composer",
        "model_capability_profiler", "model_task_matcher", "model_agreement_analyzer",
        "model_disagreement_investigator", "model_output_validator",
    )),
    ("brain_autonomous", "OMNI-AUTONOMOUS", (
        "mission_planner", "task_decomposer", "autonomous_executor", "observation_loop", "self_corrector",
        "recovery_manager", "long_running_task_manager", "checkpoint_manager", "escalation_manager", "completion_verifier",
    )),
    ("brain_reasoner", "OMNI Reasoner", (
        "logical_reasoner", "causal_reasoner", "mathematical_reasoner", "symbolic_reasoner", "probabilistic_reasoner",
        "temporal_reasoner", "spatial_reasoner", "social_reasoner", "counterfactual_reasoner", "meta_reasoner",
        "adaptive_thinking_controller", "alternative_solution_explorer", "contradiction_resolver",
    )),
    ("brain_world_model", "OMNI World Model", (
        "entity_model", "environment_model", "event_model", "temporal_model", "causal_model",
        "social_model", "device_model", "application_model", "physical_model", "world_state_tracker",
        "knowledge_gap_detector", "knowledge_source_evaluator", "cross_domain_linker",
        "fact_hypothesis_separator", "knowledge_provenance_tracker", "scientific_literature_analyzer",
    )),
    ("brain_reflection", "OMNI Reflection", (
        "self_evaluator", "confidence_estimator", "error_detector", "bias_detector", "reasoning_critic",
        "answer_critic", "plan_critic", "action_critic", "reflection_loop", "final_validator",
        "reasoning_depth_evaluator", "hidden_assumption_detector", "evidence_strength_evaluator",
        "stopping_criterion_manager", "final_confidence_calibrator",
    )),
    ("brain_mission_control", "OMNI Mission Control", (
        "mission_registry", "mission_scheduler", "mission_state", "mission_memory", "mission_priority",
        "mission_dependency", "mission_retry", "mission_timeout", "mission_recovery", "mission_archive",
    )),
    ("brain_predictive", "OMNI Predictive Intelligence", (
        "intent_predictor", "need_predictor", "action_predictor", "risk_predictor", "trend_predictor",
        "behavior_predictor", "resource_predictor", "failure_predictor", "context_predictor", "opportunity_predictor",
        "hypothesis_tester",
    )),
    ("brain_decision", "OMNI Decision Fabric", (
        "decision_matrix", "cost_analyzer", "risk_analyzer", "benefit_analyzer", "constraint_solver",
        "utility_optimizer", "tradeoff_engine", "priority_engine", "decision_explainer", "decision_auditor",
    )),
    ("brain_council", "OMNI Multi-Agent Council", (
        "agent_negotiator", "agent_consensus", "agent_voting", "agent_arbitration", "task_contract",
        "agent_reputation", "agent_capability_match", "agent_conflict_resolver", "agent_escalation", "council_validator",
    )),
    ("brain_learning", "OMNI Learning", (
        "interaction_learner", "failure_learner", "skill_learner", "preference_learner", "strategy_learner",
        "model_evaluator", "capability_discovery", "skill_evolution", "learning_planner", "knowledge_consolidator",
        "reasoning_cost_optimizer", "knowledge_conflict_resolver", "knowledge_update_detector",
        "discovery_hypothesis_generator", "knowledge_quality_auditor",
    )),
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
    status, result = HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)
