"""The fifty advanced responsibilities, each with one precise job.

Model selection stays local. Voice control prepares a plan and waits when the
action is sensitive. FUNET assistance organizes supplied material and does not
publish, send, or render it.
"""

from __future__ import annotations

from typing import Any, Callable

from app.group_brain import registry as brain
from app.group_funet.work import copyright_sentinel, fake_news_cross_referencer
from app.group_infrastructure.registry import action_firewall, model_fallback_selector, model_weakness_registry
from app.group_personal import work as personal_work
from app.group_personal.pole import voice_response
from app.group_personal_ia.registry import memory_genome, mood_estimation, spoken_command_splitter, voice_interrupt
from app.group_validation.registry import hypothesis_generator
from app.study_poles.registry import run_agent as run_pole

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]
_VOICE_TURNS: dict[str, list[str]] = {}


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body["models_called"] = False
    body["kernel_called"] = False
    body["executed"] = False
    body["agents_launched"] = False
    return "COMPLETED", body


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text") or payload.get("claim") or ""
    return value if isinstance(value, str) else ""


def _strings(value: Any) -> list[str]:
    return [item for item in value or [] if isinstance(item, str)]


def _pole(pole_id: str, agent_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    found = run_pole(pole_id, agent_id, payload)
    return {key: value for key, value in dict(found["result"]).items() if key != "common"}


def adaptive_selector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    matched = brain.model_task_matcher(payload)[1]
    selected = matched.get("selected")
    if selected == "model_router":
        selected = "local"
    return _done({"selected": selected or "local", "connected": False, "family": str(payload.get("family") or "local")})


def weakness_compensation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    recorded = model_weakness_registry(payload)[1]
    fallback = model_fallback_selector(payload)[1]
    return _done({"records": recorded.get("records"), "selected": fallback.get("selected") or "local", "measured": False})


def multi_model_consensus(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = brain.agent_consensus(payload)[1]
    return _done({"verdict": report.get("verdict"), "vote_is_truth": False, "second_brain": False})


def deep_problem_solver(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.mission_planner(payload)[1]
    logic = brain.logical_reasoner(payload)[1]
    return _done({"steps": plan.get("steps"), "contradiction": logic.get("contradiction"), "persisted": False})


def research_planner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_search.registry import search_context

    context = search_context(payload)[1]
    plan = brain.mission_planner(payload)[1]
    return _done({"search_needed": context.get("search_needed"), "steps": plan.get("steps"), "fetched": False, "web_connected": False})


def discovery_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = hypothesis_generator(payload)[1]
    return _done({"hypotheses": body.get("hypotheses"), "prediction_is_fact": False, "examined": False})


def proof_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = _pole("formal_reasoning", "formal_proof", payload)
    return _done({"proof_produced": False, "expression": payload.get("expression") if isinstance(payload.get("expression"), str) else "", "checked": body.get("proof_produced") is False})


def code_architect(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = _pole("software_factory", "software_architecture", payload)
    return _done({"components": body.get("components"), "designed": False, "written": False})


def knowledge_connector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    linked = brain.cross_domain_linker(payload)[1]
    return _done({"links": linked.get("links"), "invented": False, "fetched": False})


def scenario_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    risk = brain.risk_analyzer(payload)[1]
    benefit = brain.benefit_analyzer(payload)[1]
    return _done({"risk": risk.get("level") or risk.get("risk"), "benefit": benefit.get("benefit") or benefit.get("level"), "prediction_is_fact": False})


def goal_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ordered = brain.priority_engine(payload)[1]
    return _done({"chosen": ordered.get("chosen"), "applied": False})


def learning_strategist(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.learning_planner(payload)[1]
    return _done({"steps": plan.get("steps"), "learned": False})


def error_investigator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    found = brain.error_detector(payload)[1]
    recovery = brain.recovery_manager(payload)[1]
    return _done({"errors": found.get("errors") or found.get("count"), "plan": recovery.get("plan"), "retried": False})


def evidence_decision(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    evidence = brain.evidence_strength_evaluator(payload)[1]
    verdict = brain.final_validator(payload)[1]
    return _done({"strength": evidence.get("strength"), "accepted": verdict.get("accepted"), "checks_skipped": False})


def context_reconstruction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = brain.context_router(payload)[1]
    return _done({"context": kept.get("context"), "invented": False, "disk_touched": False})


def uncertainty_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    estimate = brain.confidence_estimator(payload)[1]
    return _done({"confidence": estimate.get("confidence"), "confidence_is_not_truth": True, "absolute_certainty": False})


def cross_domain_innovation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    linked = brain.cross_domain_linker(payload)[1]
    ideas = hypothesis_generator(payload)[1]
    return _done({"links": linked.get("links"), "hypotheses": ideas.get("hypotheses"), "invented": False})


def personal_knowledge(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"count": 0, "leaked": False, "disk_touched": False, "reason": "permission_required", "models_called": False, "kernel_called": False, "executed": False, "agents_launched": False}
    body = memory_genome(payload)[1]
    return _done({"count": body.get("count"), "user_separated": True, "leaked": False, "disk_touched": False})


def quality_intelligence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    evaluation = brain.self_evaluator(payload)[1]
    return _done({"verdict": evaluation.get("verdict"), "checks_skipped": False, "published": False})


def mission_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    recovery = brain.recovery_manager(payload)[1]
    resumed = payload.get("resume") is True and bool(str(payload.get("error") or ""))
    return _done({"plan": recovery.get("plan"), "resumed": resumed, "retried": False, "disk_touched": False})


def voice_interpreter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    heard = personal_work.wake_word(payload)[1]
    route = brain.intent_router(payload)[1]
    return _done({"detected": heard.get("detected"), "route": route.get("route"), "listening": False, "spoken": False})


def voice_intent(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = brain.intent_router(payload)[1]
    return _done({"route": route.get("route"), "second_brain": False})


def voice_multi_command(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    split = spoken_command_splitter(payload)[1]
    commands = split.get("commands") or split.get("order") or split.get("steps") or []
    return _done({"commands": commands, "listening": False})


def voice_context_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"context": {}, "other_apps_read": False, "reason": "permission_required", "models_called": False, "kernel_called": False, "executed": False, "agents_launched": False}
    kept = brain.context_router(payload)[1]
    return _done({"context": kept.get("context"), "other_apps_read": False})


def voice_correction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    kept = {item.lower() for item in _strings(payload.get("keep"))}
    glossary = payload.get("corrections") if isinstance(payload.get("corrections"), dict) else {}
    suggestions = [{"from": source, "to": target} for source, target in glossary.items() if isinstance(source, str) and isinstance(target, str) and source.lower() not in kept and source.lower() in text.lower()]
    applied = payload.get("confirmed") is True and bool(suggestions)
    corrected = text
    if applied:
        for item in suggestions:
            corrected = corrected.replace(item["from"], item["to"])
    return _done({"text": corrected, "suggestions": suggestions, "applied": applied, "listening": False})


def voice_action_planner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.mission_planner(payload)[1]
    return _done({"steps": plan.get("steps"), "spoken": False})


def voice_confirmation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.confirmation_decider(payload)
    body = dict(body)
    body["models_called"] = False
    body["kernel_called"] = False
    body["agents_launched"] = False
    body["spoken"] = False
    return status, body


def voice_interruption(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = voice_interrupt(payload)[1]
    return _done({"interrupted": body.get("interrupted") or payload.get("interrupt") is True, "continued": False, "listening": False})


def voice_feedback(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    script = voice_response(payload)[1]
    return _done({"script": script.get("script") or _text(payload), "spoken": False, "audio_written": False})


def voice_continuous_context(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = payload.get("user_id") if isinstance(payload.get("user_id"), str) else ""
    if payload.get("authorized") is not True or not user_id:
        return "BLOCKED", {"turns": [], "leaked": False, "reason": "permission_required", "models_called": False, "kernel_called": False, "executed": False, "agents_launched": False}
    text = _text(payload).strip()
    if text:
        _VOICE_TURNS.setdefault(user_id, []).append(text)
    return _done({"turns": list(_VOICE_TURNS.get(user_id, [])), "user_id": user_id, "leaked": False, "listening": False})


def funet_navigation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = brain.capability_router(payload)[1]
    return _done({"capability": route.get("capability"), "available": route.get("available"), "navigated": False})


def publication_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parts = _strings(payload.get("parts"))
    return _done({"draft": " ".join(parts), "published": False})


def creator_coach(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    steps = _strings(payload.get("steps")) or ["préparer", "vérifier"]
    return _done({"steps": steps, "applied": False})


def social_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    views = _strings(payload.get("views"))
    return _done({"count": len(views), "punished": False, "sent": False})


def audience_understanding(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    reactions = _strings(payload.get("reactions"))
    return _done({"reactions": reactions, "surveyed": False, "inferred": False})


def feed_controller(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = [item for item in payload.get("items") or [] if isinstance(item, dict) and isinstance(item.get("id"), str)]
    ordered = sorted(items, key=lambda item: float(item["score"]) if isinstance(item.get("score"), (int, float)) and not isinstance(item.get("score"), bool) else 0, reverse=True)
    return _done({"order": [item["id"] for item in ordered], "applied": False})


def live_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"host": payload.get("host") if isinstance(payload.get("host"), str) else "", "live_connection": False, "started": False})


def event_coordinator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    events = _strings(payload.get("events"))
    return _done({"events": events, "sent": False})


def personal_account(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"preferences": [], "learned": False, "reason": "permission_required", "models_called": False, "kernel_called": False, "executed": False, "agents_launched": False}
    preferences = payload.get("preferences") if isinstance(payload.get("preferences"), dict) else {}
    return _done({"preferences": [key for key in preferences if isinstance(key, str)], "learned": False})


def cross_feature_context(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = brain.context_router(payload)[1]
    return _done({"context": kept.get("context"), "leaked": False})


def voice_creative_studio(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.mission_planner(payload)[1]
    return _done({"steps": plan.get("steps"), "rendered": False, "audio_written": False})


def media_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    shots = _strings(payload.get("shots"))
    return _done({"shots": shots, "real_video": False, "rendered": False})


def conversation_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    draft = _text(payload)
    sent = payload.get("authorized") is True and payload.get("confirmed") is True and bool(draft)
    return _done({"draft": draft, "sent": sent and False, "authorized_reply": payload.get("authorized") is True})


def multilingual_social(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    translated = glossary.get(text) if isinstance(glossary.get(text), str) else text
    return _done({"text": translated, "translated": translated != text, "model_used": False, "sent": False})


def live_emotion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    mood = mood_estimation(payload)[1]
    return _done({"label": mood.get("label"), "diagnosis": False, "certainty": False, "sensor_read": False})


def community_organizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups = _strings(payload.get("groups"))
    return _done({"groups": groups, "created": False})


def creator_workflow(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = brain.autonomous_executor(payload)
    body = dict(body)
    body["models_called"] = False
    body["kernel_called"] = False
    body["agents_launched"] = False
    body["rendered"] = False
    return status, body


def content_rights(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    checked = copyright_sentinel(payload)[1]
    return _done({"matched": checked.get("matched"), "blocked": False, "removed": False})


def safety_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    gate = action_firewall(payload)[1]
    claim = fake_news_cross_referencer(payload)[1]
    return _done({"allowed": gate.get("allowed"), "supported": claim.get("supported"), "attacked": False, "punished": False})


def universal_voice_control(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    heard = personal_work.wake_word(payload)[1]
    route = brain.intent_router(payload)[1]
    plan = brain.mission_planner(payload)[1]
    status, confirm = personal_work.confirmation_decider(payload)
    return _done({
        "detected": heard.get("detected"),
        "route": route.get("route"),
        "steps": plan.get("steps"),
        "needs_confirmation": status != "COMPLETED" or confirm.get("needs_confirmation") is True,
        "listening": False,
        "spoken": False,
        "navigated": False,
    })


_HANDLERS: dict[str, Handler] = {
    "prop_adaptive_selector": adaptive_selector,
    "prop_weakness_compensation": weakness_compensation,
    "prop_multi_model_consensus": multi_model_consensus,
    "prop_deep_problem_solver": deep_problem_solver,
    "prop_research_planner": research_planner,
    "prop_discovery_assistant": discovery_assistant,
    "prop_proof_assistant": proof_assistant,
    "prop_code_architect": code_architect,
    "prop_knowledge_connector": knowledge_connector,
    "prop_scenario_analyzer": scenario_analyzer,
    "prop_goal_optimizer": goal_optimizer,
    "prop_learning_strategist": learning_strategist,
    "prop_error_investigator": error_investigator,
    "prop_evidence_decision": evidence_decision,
    "prop_context_reconstruction": context_reconstruction,
    "prop_uncertainty_manager": uncertainty_manager,
    "prop_cross_domain_innovation": cross_domain_innovation,
    "prop_personal_knowledge": personal_knowledge,
    "prop_quality_intelligence": quality_intelligence,
    "prop_mission_recovery": mission_recovery,
    "prop_voice_interpreter": voice_interpreter,
    "prop_voice_intent": voice_intent,
    "prop_voice_multi_command": voice_multi_command,
    "prop_voice_context_memory": voice_context_memory,
    "prop_voice_correction": voice_correction,
    "prop_voice_action_planner": voice_action_planner,
    "prop_voice_confirmation": voice_confirmation,
    "prop_voice_interruption": voice_interruption,
    "prop_voice_feedback": voice_feedback,
    "prop_voice_continuous_context": voice_continuous_context,
    "prop_funet_navigation": funet_navigation,
    "prop_publication_assistant": publication_assistant,
    "prop_creator_coach": creator_coach,
    "prop_social_assistant": social_assistant,
    "prop_audience_understanding": audience_understanding,
    "prop_feed_controller": feed_controller,
    "prop_live_assistant": live_assistant,
    "prop_event_coordinator": event_coordinator,
    "prop_personal_account": personal_account,
    "prop_cross_feature_context": cross_feature_context,
    "prop_voice_creative_studio": voice_creative_studio,
    "prop_media_director": media_director,
    "prop_conversation_assistant": conversation_assistant,
    "prop_multilingual_social": multilingual_social,
    "prop_live_emotion": live_emotion,
    "prop_community_organizer": community_organizer,
    "prop_creator_workflow": creator_workflow,
    "prop_content_rights": content_rights,
    "prop_safety_assistant": safety_assistant,
    "prop_universal_voice_control": universal_voice_control,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("prop_models", "Coordination des modèles", tuple(list(_HANDLERS)[0:10])),
    ("prop_missions", "Intelligence de mission", tuple(list(_HANDLERS)[10:20])),
    ("prop_voice", "Contrôle vocal FUNET", tuple(list(_HANDLERS)[20:30])),
    ("prop_experience", "Expérience FUNET", tuple(list(_HANDLERS)[30:40])),
    ("prop_creation", "Création et protection FUNET", tuple(list(_HANDLERS)[40:50])),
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
