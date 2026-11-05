"""Fundamental and human super-intelligences, ten specialties each.

The first fourteen call reflection, thought, recall, knowledge, emotion,
generation, understanding, management, expression, respect, loyalty, memory,
responsibility, and legality. The human nine call awareness, checked knowledge,
judgment, the existing catalogs, voice, writing, humor, consent, and named
entities. Nothing here removes a catalog, starts a second kernel, calls a
model, or treats a local result as a finished act.
"""

from __future__ import annotations

from typing import Any, Callable

from app.anti_latency.registry import run_agent as run_latency
from app.group_brain import registry as brain
from app.group_funet.pole import tone_adjuster
from app.group_infrastructure.registry import action_firewall
from app.group_personal.pole import code_generator, voice_response
from app.group_personal import work as personal_work
from app.group_personal_ia.registry import (
    consent_controller,
    empathy_engine,
    grammar,
    humor_engine,
    memory_genome,
    memory_relevance_selector,
    mood_estimation,
    personality_consistency_guard,
)
from app.study_poles.registry import run_agent as run_pole

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body["models_called"] = False
    body["kernel_called"] = False
    return "COMPLETED", body


def fast_reflection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    depth = run_latency("al_reasoning", "depth_selector", payload)["result"]
    evaluation = brain.self_evaluator(payload)[1]
    return _done({
        "path": depth.get("path"),
        "passes": depth.get("passes"),
        "checks_skipped": False,
        "verdict": evaluation.get("verdict"),
        "authorized_action": False,
    })


def think(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    logic = brain.logical_reasoner(payload)[1]
    method = brain.meta_reasoner(payload)[1]
    return _done({
        "contradiction": logic.get("contradiction"),
        "method": method.get("method"),
        "count": logic.get("count"),
    })


def recall(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = memory_relevance_selector(payload)
    body["models_called"] = False
    body["kernel_called"] = False
    return status, body


def know(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    gaps = brain.knowledge_gap_detector(payload)[1]
    discovered = brain.capability_discovery({})[1]
    return _done({
        "missing": gaps.get("missing"),
        "searched": False,
        "fetched": False,
        "search_available": discovered.get("search_available"),
    })


def emotion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mood = mood_estimation(payload)[1]
    reply = empathy_engine(payload)[1]
    return _done({
        "label": mood.get("label"),
        "text": reply.get("text"),
        "sensor_read": False,
        "diagnosis": False,
        "model_used": False,
    })


def generate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = code_generator(payload)[1]
    spoken = brain.response_composer(payload)[1]
    return _done({
        "source": source.get("source"),
        "generated": source.get("generated"),
        "text": spoken.get("text"),
        "executed": False,
        "written": False,
        "absolute_certainty": False,
    })


def understand(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = brain.intent_router(payload)[1]
    return _done({
        "route": route.get("route"),
        "second_brain": False,
    })


def manage(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = brain.priority_manager(payload)[1]
    missions = brain.mission_scheduler(payload)[1]
    return _done({
        "order": tasks.get("order"),
        "missions": missions.get("order"),
        "executed": False,
    })


def express(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    spoken = tone_adjuster(payload)[1]
    return _done({
        "text": spoken.get("text"),
        "accepted": spoken.get("accepted"),
        "rewritten": False,
        "model_used": False,
        "absolute_certainty": False,
    })


def respect(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    critic = brain.action_critic(payload)[1]
    return _done({
        "hold": critic.get("hold"),
        "executed": False,
        "user_master": True,
    })


def loyalty(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    guard = personality_consistency_guard(payload)[1]
    return _done({
        "profile": guard.get("profile"),
        "current": guard.get("current"),
        "consistent": guard.get("consistent"),
        "changed": False,
        "is_the_person": False,
    })


def memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    genome = memory_genome(payload)[1]
    return _done({
        "count": genome.get("count"),
        "user_separated": True,
        "disk_touched": False,
        "leaked": False,
    })


def responsibility(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    verdict = brain.final_validator(payload)[1]
    audit = brain.decision_auditor(payload)[1]
    return _done({
        "accepted": verdict.get("accepted"),
        "recorded": audit.get("recorded"),
        "executed": False,
        "disk_touched": False,
    })


def conscience(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    state = brain.world_state_tracker(payload)[1]
    review = brain.reflection_loop(payload)[1]
    return _done({
        "changed": state.get("changed"),
        "understood_goal": review.get("understood_goal"),
        "should_verify": review.get("should_verify"),
        "expose_to_user": False,
        "disk_touched": False,
    })


def connaissance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    audit = brain.knowledge_quality_auditor(payload)[1]
    return _done({
        "kept": audit.get("kept"),
        "coherent": audit.get("coherent"),
        "written": False,
        "searched": False,
        "disk_touched": False,
    })


def sagesse(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    pair = brain.tradeoff_engine(payload)[1]
    stop = brain.stopping_criterion_manager(payload)[1]
    return _done({
        "pair": pair.get("pair"),
        "decided": False,
        "stop": stop.get("stop"),
        "reason": stop.get("reason"),
        "checks_skipped": False,
        "loop_started": False,
    })


def intelligence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    from app.agent_ecosystem.orchestrator import AgentOrchestrator
    from app.anti_latency.registry import list_super_agents as latency_supers
    from app.group_brain.registry import list_super_agents as brain_supers
    from app.group_calls.registry import list_super_agents as call_supers
    from app.group_communication.registry import list_super_agents as communication_supers
    from app.group_creation.registry import list_super_agents as creation_supers
    from app.group_funet.registry import list_super_agents as funet_supers
    from app.group_hyper_lives.registry import list_super_agents as live_supers
    from app.group_infrastructure.registry import list_super_agents as infrastructure_supers
    from app.group_personal.registry import list_super_agents as personal_supers
    from app.group_personal_ia.registry import list_super_agents as personal_ia_supers
    from app.group_propositions.registry import list_super_agents as proposition_supers
    from app.group_search.registry import list_super_agents as search_supers
    from app.group_social.registry import list_super_agents as social_supers
    from app.group_speed.registry import list_super_agents as speed_supers
    from app.group_validation.registry import list_super_agents as validation_supers
    from app.study_poles.registry import list_poles

    def slots(rows: list[dict[str, Any]]) -> int:
        return sum(len(row["agents"]) for row in rows)

    groups = {
        "kernel": len(AgentOrchestrator().catalog()),
        "brain": slots(brain_supers()),
        "personal": slots(personal_supers()),
        "personal_ia": slots(personal_ia_supers()),
        "funet": slots(funet_supers()),
        "hyper_lives": slots(live_supers()),
        "calls": slots(call_supers()),
        "communication": slots(communication_supers()),
        "creation": slots(creation_supers()),
        "social": slots(social_supers()),
        "search": slots(search_supers()),
        "propositions": slots(proposition_supers()),
        "infrastructure": slots(infrastructure_supers()),
        "validation": slots(validation_supers()),
        "anti_latency": slots(latency_supers()),
        "speed": slots(speed_supers()),
        "study": slots(list_poles()),
        "fundamental": slots(list_super_agents()),
    }
    return _done({
        "groups": groups,
        "total": sum(groups.values()),
        "agents_launched": False,
        "second_brain": False,
    })


def vocal(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    heard = personal_work.wake_word(payload)[1]
    script = voice_response(payload)[1]
    return _done({
        "detected": heard.get("detected"),
        "script": script.get("script"),
        "listening": False,
        "spoken": False,
        "audio_written": False,
    })


def ecrit(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    written = grammar(payload)[1]
    return _done({
        "text": written.get("text"),
        "rewritten": written.get("rewritten"),
        "model_used": False,
        "spoken": False,
    })


def humour(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    joke = humor_engine(payload)[1]
    return _done({
        "text": joke.get("text"),
        "generated": False,
        "model_used": False,
    })


def confiance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, consent = consent_controller(payload)
    estimate = brain.confidence_estimator(payload)[1]
    if status != "COMPLETED":
        consent["confidence_is_not_truth"] = True
        consent["models_called"] = False
        consent["kernel_called"] = False
        return status, consent
    return _done({
        "recorded": consent.get("recorded"),
        "analysis_started": False,
        "confidence": estimate.get("confidence"),
        "confidence_is_not_truth": True,
        "disk_touched": False,
    })


def reconnaissance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    named = brain.entity_model(payload)[1]
    return _done({
        "items": named.get("items"),
        "fetched": False,
        "biometric": False,
        "samples_taken": False,
    })


def legality(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    obligations = run_pole("legal_compliance", "obligation_list", payload)["result"]
    clauses = run_pole("legal_compliance", "legal_document_analysis", payload)["result"]
    gate = action_firewall(payload)[1]
    return _done({
        "obligations": obligations.get("obligations"),
        "decided": False,
        "clauses": clauses.get("clauses"),
        "legal_advice": False,
        "allowed": gate.get("allowed"),
        "executed": False,
    })


HANDLERS: dict[str, Handler] = {
    "fund_fast_reflection": fast_reflection,
    "fund_think": think,
    "fund_recall": recall,
    "fund_know": know,
    "fund_emotion": emotion,
    "fund_generate": generate,
    "fund_understand": understand,
    "fund_manage": manage,
    "fund_express": express,
    "fund_respect": respect,
    "fund_loyalty": loyalty,
    "fund_memory": memory,
    "fund_responsibility": responsibility,
    "fund_legality": legality,
    "fund_conscience": conscience,
    "fund_connaissance": connaissance,
    "fund_sagesse": sagesse,
    "fund_intelligence": intelligence,
    "fund_vocal": vocal,
    "fund_ecrit": ecrit,
    "fund_humour": humour,
    "fund_confiance": confiance,
    "fund_reconnaissance": reconnaissance,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("fund_reflection", "Réflexion", ("fund_fast_reflection",)),
    ("fund_think", "Penser", ("fund_think",)),
    ("fund_recall", "Souvenir", ("fund_recall",)),
    ("fund_know", "Savoir", ("fund_know",)),
    ("fund_emotion", "Émotion", ("fund_emotion",)),
    ("fund_generate", "Génération", ("fund_generate",)),
    ("fund_understand", "Compréhension", ("fund_understand",)),
    ("fund_manage", "Gestion", ("fund_manage",)),
    ("fund_express", "Expression", ("fund_express",)),
    ("fund_respect", "Respect", ("fund_respect",)),
    ("fund_loyalty", "Loyauté", ("fund_loyalty",)),
    ("fund_memory", "Mémoire", ("fund_memory",)),
    ("fund_responsibility", "Responsabilité", ("fund_responsibility",)),
    ("fund_legality", "Légalité", ("fund_legality",)),
    ("fund_conscience", "Conscience", ("fund_conscience",)),
    ("fund_connaissance", "Connaissance", ("fund_connaissance",)),
    ("fund_sagesse", "Sagesse", ("fund_sagesse",)),
    ("fund_intelligence", "Intelligence", ("fund_intelligence",)),
    ("fund_vocal", "Vocal", ("fund_vocal",)),
    ("fund_ecrit", "Écrit", ("fund_ecrit",)),
    ("fund_humour", "Humour", ("fund_humour",)),
    ("fund_confiance", "Confiance", ("fund_confiance",)),
    ("fund_reconnaissance", "Reconnaissance", ("fund_reconnaissance",)),
)

from app.group_fundamental.specialists import EXTRA_HANDLERS, TEAMS

HANDLERS.update(EXTRA_HANDLERS)
_SUPERS = tuple((super_id, name, agents + TEAMS[super_id]) for super_id, name, agents in _SUPERS)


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
