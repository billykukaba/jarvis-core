"""The 35 persistent-intelligence capabilities.

Slots reuse the cognitive kernel when the call does not open storage.
They do not call an external model, merge private memories, or start a life loop.
"""

from __future__ import annotations

from typing import Any, Callable

from app.cognitive_super_core.cognition import (
    CanonicalContext,
    CompiledPlan,
    CounterfactualSimulator,
    PredictiveIntentEngine,
)
from app.cognitive_super_core.orchestration import ReflectionLoop, SelfEvaluationLayer

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_LIFE = {"ACTIVE", "THINKING", "OBSERVING", "CREATING", "SOCIALIZING", "LEARNING", "RESTING", "WAITING", "REFLECTING"}
_ROLES = {"professor", "friend", "assistant", "researcher", "advisor", "creator", "moderator", "companion"}
_RELATION = ["unknown", "familiar", "friend", "close_friend", "trusted"]
_LOOP = [
    "OBSERVE",
    "UNDERSTAND",
    "QUESTION",
    "HYPOTHESIZE",
    "REASON",
    "EXPERIMENT",
    "EVALUATE",
    "LEARN",
    "DISCOVER",
    "UPDATE",
    "REPEAT",
]


def _absent(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "NOT_CONNECTED", {"connected": False, **flags}

    return handle


def _blocked(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "BLOCKED", {"connected": False, **flags}

    return handle


def _self_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    before = set(_strings(payload.get("before")))
    after = set(_strings(payload.get("after")))
    return "COMPLETED", {
        "added": sorted(after - before),
        "removed": sorted(before - after),
        "self_reconstructed": False,
    }


def _identity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "before": str(payload.get("before") or ""),
        "after": str(payload.get("after") or ""),
        "omni_changed_opinion": False,
        "stored": False,
    }


def _social(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    graph: dict[str, list[dict[str, str]]] = {}
    for item in _rows(payload.get("edges")):
        source = item.get("source")
        relation = item.get("relation")
        target = item.get("target")
        if isinstance(source, str) and isinstance(relation, str) and isinstance(target, str):
            graph.setdefault(source, []).append({"relation": relation, "target": target})
    return "COMPLETED", {"graph": graph, "live_network": False}


def _emotion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[str, int] = {}
    for item in _rows(payload.get("people")):
        mood = item.get("mood")
        if isinstance(mood, str) and mood.strip():
            counts[mood] = counts.get(mood, 0) + 1
    return "COMPLETED", {"counts": counts, "detected": False}


def _collective(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not payload.get("share"):
        return "BLOCKED", {"private_memory_read": False, "memories_merged": False, "reason": "share_not_authorized"}
    return "COMPLETED", {
        "shared": _strings(payload.get("authorized_results")),
        "private_memory_read": False,
        "memories_merged": False,
    }


def _life(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    state = str(payload.get("state") or "")
    return "COMPLETED", {"state": state if state in _LIFE else "", "accepted": state in _LIFE, "loop_running": False}


def _reflection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = ReflectionLoop().review(
        understood=bool(payload.get("text")),
        used_memory=bool(payload.get("used_memory")),
        contradiction=bool(payload.get("contradiction")),
        answers_request=bool(payload.get("answers_request")),
    )
    report["memory_revised"] = False
    report["behavior_changed"] = False
    return "COMPLETED", report


def _critic(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    evidence = payload.get("evidence") if isinstance(payload.get("evidence"), list) else []
    report = SelfEvaluationLayer().evaluate(
        failed=bool(payload.get("failed")),
        complete=bool(payload.get("complete")),
        contradiction=bool(payload.get("contradiction")),
        evidence_count=len(evidence),
    )
    report["corrected_before_execution"] = False
    return "COMPLETED", report


def _faculties(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "COMPLETED", {
        "owners": {
            "perception": "human_perception",
            "memory": "MemoryGenome",
            "planning": "MissionEngine",
            "decision": "DecisionFabric",
            "reflection": "ReflectionLoop",
            "learning": "FailureLearning",
        },
        "second_brain": False,
    }


def _fusion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = ("text", "voice", "image", "video", "screen", "camera", "document", "location", "sensors", "social")
    supplied = [name for name in names if payload.get(name)]
    return "COMPLETED", {"supplied": supplied, "sensors_read": False, "unified": False}


def _situation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    signals = payload.get("signals") if isinstance(payload.get("signals"), dict) else {}
    return "COMPLETED", {"signals": signals, "inferred": False}


def _intent(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    context = CanonicalContext(context_id="ctx-local", utterance=text, channels=[], gaps=[], summary="", confidence=0.0)
    predicted = PredictiveIntentEngine().predict(text, context)
    label = None if predicted is None else predicted.label
    return "COMPLETED", {"label": label, "authorized_action": False}


def _futures(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    plan = CompiledPlan(
        plan_id="plan-local",
        intent=text,
        goal=text,
        constraints=[],
        required_capabilities=["context_fusion"],
        tools=[],
        agents=[],
        steps=[],
        verification=[],
        output="execution_contract",
        permission_ceiling="PREPARE",
    )
    scenarios = [item.as_dict() for item in CounterfactualSimulator().simulate(plan)]
    return "COMPLETED", {"scenarios": scenarios, "forecast_guaranteed": False}


def _twin(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "preferences": _strings(payload.get("preferences")),
        "goals": _strings(payload.get("goals")),
        "not_a_copy_of_the_person": True,
        "decided_for_user": False,
    }


def _self_model(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "COMPLETED", {
        "limits": [
            "search_not_connected",
            "vision_detector_not_connected",
            "voice_generation_not_connected",
        ],
        "certain": False,
    }


def _hypotheses(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    evidence = set(_strings(payload.get("evidence")))
    matched = [item for item in _strings(payload.get("hypotheses")) if item in evidence]
    return "COMPLETED", {"matched": matched, "generated": False, "world_updated": False}


def _relationship(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    level = str(payload.get("level") or "unknown")
    if level not in _RELATION:
        level = "unknown"
    conflict = bool(payload.get("conflict"))
    event = str(payload.get("event") or "")
    if event == "interact" and level == "unknown":
        level = "familiar"
    elif event == "trust":
        level = _RELATION[min(_RELATION.index(level) + 1, len(_RELATION) - 1)]
    elif event == "conflict":
        conflict = True
    elif event == "reconcile":
        conflict = False
    return "COMPLETED", {"level": level, "conflict": conflict, "inferred": False, "stored": False}


def _relationship_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    as_of = str(payload.get("as_of") or "")
    items = []
    for item in _rows(payload.get("memories")):
        timestamp = item.get("timestamp")
        text = item.get("text")
        if isinstance(timestamp, str) and isinstance(text, str) and (not as_of or timestamp <= as_of):
            items.append({"timestamp": timestamp, "text": text})
    return "COMPLETED", {"items": items, "narrative_invented": False}


def _role(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    role = str(payload.get("role") or "")
    return "COMPLETED", {"role": role if role in _ROLES else "", "accepted": role in _ROLES, "personality_replaced": False}


def _load(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    load = str(payload.get("load") or "")
    length = {"high": "short", "medium": "normal", "low": "deep"}.get(load, "")
    return "COMPLETED", {"reply_length": length, "accepted": bool(length), "sensed": False}


def _time(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    timestamp = payload.get("timestamp")
    now = payload.get("now")
    if not isinstance(timestamp, str) or not isinstance(now, str) or not timestamp or not now:
        return "COMPLETED", {"computed": False, "invented": False}
    relation = "at_or_before" if timestamp <= now else "after"
    return "COMPLETED", {"relation": relation, "computed": True, "invented": False}


def _contradiction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = str(payload.get("left") or "").strip().lower()
    right = str(payload.get("right") or "").strip().lower()
    conflict = bool(left) and bool(right) and left != right
    return "COMPLETED", {"conflict": conflict, "overwritten": False}


def _genome(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "strategies": _strings(payload.get("strategies")),
        "stored_external": False,
        "memory_genome_replaced": False,
    }


def _fusion_concepts(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = str(payload.get("left") or "").strip()
    right = str(payload.get("right") or "").strip()
    label = f"{left} + {right}" if left and right else ""
    return "COMPLETED", {"label": label, "discovered": False}


def _compress(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[str] = set()
    kept: list[str] = []
    for item in _strings(payload.get("events")):
        if item not in seen:
            seen.add(item)
            kept.append(item)
    return "COMPLETED", {"events": kept, "model_used": False}


def _loop(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "COMPLETED", {"steps": list(_LOOP), "executed": False, "repeat_started": False}


_HANDLERS: dict[str, Handler] = {
    "self_memory": _self_memory,
    "persistent_identity": _identity,
    "social_world_model": _social,
    "emotional_field": _emotion,
    "omni_collective": _collective,
    "continuous_life": _life,
    "self_reflection": _reflection,
    "internal_critic": _critic,
    "cognitive_faculties": _faculties,
    "model_agnostic_router": _absent({"models_called": False}),
    "dynamic_model_routing": _absent({"learned": False, "models_called": False}),
    "multimodal_fusion": _fusion,
    "situation_awareness": _situation,
    "intent_prediction": _intent,
    "future_simulation": _futures,
    "personal_digital_twin": _twin,
    "self_model": _self_model,
    "hypothesis_engine": _hypotheses,
    "discovery_engine": _absent({"discovered": False}),
    "self_improvement_lab": _blocked({"experiment_run": False, "source_modified": False}),
    "evolution_engine": _blocked({"version_written": False, "rollback_performed": False}),
    "self_media": _absent({"media_written": False}),
    "voice_identity_continuity": _absent({"samples_retained": False, "continuous": False}),
    "relationship_levels": _relationship,
    "relationship_memory": _relationship_memory,
    "social_role": _role,
    "cognitive_load": _load,
    "temporal_intelligence": _time,
    "contradiction_memory": _contradiction,
    "civilization_layer": _blocked({"private_memory_read": False, "aggregated": False}),
    "cognitive_genome": _genome,
    "concept_fusion": _fusion_concepts,
    "world_simulation_sandbox": _absent({"simulated": False}),
    "memory_compression": _compress,
    "discovery_loop": _loop,
}

_ORDER: tuple[str, ...] = tuple(_HANDLERS)


def list_capabilities() -> list[str]:
    return list(_ORDER)


def run_capability(capability_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    handler = _HANDLERS.get(capability_id)
    if handler is None:
        return {
            "capability_id": capability_id,
            "status": "FAILED",
            "result": {"reason": "unknown_capability"},
            "external_execution": False,
        }
    status, result = handler(payload or {})
    return {
        "capability_id": capability_id,
        "status": status,
        "result": result,
        "external_execution": False,
    }


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _rows(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
