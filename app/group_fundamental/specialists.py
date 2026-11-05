"""Nine extra specialties for each fundamental and human super-agent.

Each specialty calls one engine that already exists. It does not store a
memory, record a decision, start the kernel, or call a model.
"""

from __future__ import annotations

from typing import Any, Callable

from app.anti_latency import registry as latency
from app.group_brain import registry as brain
from app.group_funet import pole as funet_pole
from app.group_funet import work as funet_work
from app.group_infrastructure.registry import action_firewall
from app.group_personal import pole as personal_pole
from app.group_personal import work as personal_work
from app.group_personal_ia import registry as pia
from app.study_poles.registry import run_agent as run_pole

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _keep(fn: Handler) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        status, body = fn(payload or {})
        merged = {key: value for key, value in body.items() if key != "common"}
        merged["executed"] = False
        merged["models_called"] = False
        merged["kernel_called"] = False
        return status, merged

    return handle


def _pole(pole_id: str, agent_id: str) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        found = run_pole(pole_id, agent_id, payload or {})
        body = {key: value for key, value in dict(found["result"]).items() if key != "common"}
        body["executed"] = False
        body["models_called"] = False
        body["kernel_called"] = False
        return str(found["status"]), body

    return handle


def _count(kind: str) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        if kind == "kernel":
            from app.agent_ecosystem.orchestrator import AgentOrchestrator

            slots = len(AgentOrchestrator().catalog())
            supers = 1
        elif kind == "speed":
            from app.anti_latency.registry import list_super_agents as older
            from app.group_speed.registry import list_super_agents as added

            rows = list(older()) + list(added())
            supers = len(rows)
            slots = sum(len(row["agents"]) for row in rows)
        elif kind == "fundamental":
            from app.group_fundamental.registry import list_super_agents as current

            rows = current()
            supers = len(rows)
            slots = sum(len(row["agents"]) for row in rows)
        elif kind == "validation":
            from app.group_validation.registry import list_super_agents as current

            rows = current()
            supers = len(rows)
            slots = sum(len(row["agents"]) for row in rows)
        elif kind == "study":
            from app.study_poles.registry import list_poles

            rows = list_poles()
            supers = len(rows)
            slots = sum(len(row["agents"]) for row in rows)
        else:
            from app.group_brain.registry import list_super_agents as current

            rows = current()
            supers = len(rows)
            slots = sum(len(row["agents"]) for row in rows)
        return "COMPLETED", {
            "supers": supers,
            "slots": slots,
            "agents_launched": False,
            "second_brain": False,
            "executed": False,
            "models_called": False,
            "kernel_called": False,
            "speed_claimed": False,
        }

    return handle


def _disjoint(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    from app.agent_ecosystem.orchestrator import AgentOrchestrator
    from app.group_fundamental.registry import list_super_agents as current

    kernel = {row["agent_id"] for row in AgentOrchestrator().catalog()}
    own = {agent for row in current() for agent in row["agents"]}
    return "COMPLETED", {
        "disjoint": kernel.isdisjoint(own),
        "agents_launched": False,
        "second_brain": False,
        "executed": False,
        "models_called": False,
        "kernel_called": False,
    }


def _present(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    from app.group_calls.registry import list_super_agents as calls
    from app.group_funet.registry import list_super_agents as funet
    from app.group_personal.registry import list_super_agents as personal

    return "COMPLETED", {
        "personal": len(personal()) > 0,
        "funet": len(funet()) > 0,
        "calls": len(calls()) > 0,
        "agents_launched": False,
        "second_brain": False,
        "executed": False,
        "models_called": False,
        "kernel_called": False,
    }


def _plan_only(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = payload.get("text") if isinstance(payload.get("text"), str) else ""
    steps = ["comprendre", "verifier"]
    if any(token in text.lower() for token in ("plan", "mission", "analyse")):
        steps = ["comprendre", "réfléchir", "choisir", "verifier"]
    return "COMPLETED", {
        "steps": steps,
        "continued": False,
        "agents_launched": False,
        "executed": False,
        "models_called": False,
        "kernel_called": False,
        "second_brain": False,
    }


_BINDINGS: dict[str, tuple[tuple[str, Handler], ...]] = {
    "fund_reflection": (
        ("fund_reflection_evidence", _keep(brain.evidence_strength_evaluator)),
        ("fund_reflection_stop", _keep(brain.stopping_criterion_manager)),
        ("fund_reflection_assumption", _keep(brain.hidden_assumption_detector)),
        ("fund_reflection_steps", _keep(brain.reasoning_critic)),
        ("fund_reflection_answer", _keep(brain.answer_critic)),
        ("fund_reflection_review", _keep(brain.reflection_loop)),
        ("fund_reflection_budget", _keep(latency._budget_cap)),
        ("fund_reflection_confidence", _keep(brain.final_confidence_calibrator)),
        ("fund_reflection_contradiction", _keep(brain.contradiction_resolver)),
    ),
    "fund_think": (
        ("fund_think_causal", _keep(brain.causal_reasoner)),
        ("fund_think_symbolic", _keep(brain.symbolic_reasoner)),
        ("fund_think_probability", _keep(brain.probabilistic_reasoner)),
        ("fund_think_time", _keep(brain.temporal_reasoner)),
        ("fund_think_space", _keep(brain.spatial_reasoner)),
        ("fund_think_social", _keep(brain.social_reasoner)),
        ("fund_think_counterfactual", _keep(brain.counterfactual_reasoner)),
        ("fund_think_alternatives", _keep(brain.alternative_solution_explorer)),
        ("fund_think_depth", _keep(brain.adaptive_thinking_controller)),
    ),
    "fund_recall": (
        ("fund_recall_observe", _keep(brain.observation_loop)),
        ("fund_recall_intent", _keep(brain.intent_predictor)),
        ("fund_recall_need", _keep(brain.need_predictor)),
        ("fund_recall_context", _keep(brain.context_predictor)),
        ("fund_recall_action", _keep(brain.action_predictor)),
        ("fund_recall_behavior", _keep(brain.behavior_predictor)),
        ("fund_recall_trend", _keep(brain.trend_predictor)),
        ("fund_recall_failure", _keep(brain.failure_predictor)),
        ("fund_recall_opportunity", _keep(brain.opportunity_predictor)),
    ),
    "fund_know": (
        ("fund_know_sources", _keep(brain.knowledge_source_evaluator)),
        ("fund_know_provenance", _keep(pia.memory_provenance)),
        ("fund_know_keep", _keep(brain.knowledge_consolidator)),
        ("fund_know_conflict", _keep(brain.knowledge_conflict_resolver)),
        ("fund_know_update", _keep(brain.knowledge_update_detector)),
        ("fund_know_literature", _keep(brain.scientific_literature_analyzer)),
        ("fund_know_links", _keep(brain.cross_domain_linker)),
        ("fund_know_separate", _keep(brain.fact_hypothesis_separator)),
        ("fund_know_hypothesis", _keep(brain.discovery_hypothesis_generator)),
    ),
    "fund_emotion": (
        ("fund_emotion_text", _keep(pia.text_emotion)),
        ("fund_emotion_context", _keep(pia.context_emotion)),
        ("fund_emotion_regulation", _keep(pia.emotional_regulation)),
        ("fund_emotion_uncertainty", _keep(pia.emotional_uncertainty_estimator)),
        ("fund_emotion_load", _keep(pia.cognitive_state)),
        ("fund_emotion_voice", _keep(pia.voice_emotion)),
        ("fund_emotion_face", _keep(personal_pole.facial_expression)),
        ("fund_emotion_response", _keep(pia.emotional_response)),
        ("fund_emotion_state", _keep(pia.emotional_state)),
    ),
    "fund_generate": (
        ("fund_generate_plan", _keep(brain.mission_planner)),
        ("fund_generate_reformulate", _keep(funet_pole.reformulator)),
        ("fund_generate_compose", _keep(brain.response_composer)),
        ("fund_generate_tests", _keep(personal_pole.test_result_analyzer)),
        ("fund_generate_refactor", _keep(personal_work.refactoring_engine)),
        ("fund_generate_dependencies", _keep(personal_work.dependency_resolver)),
        ("fund_generate_api", _keep(personal_work.api_binder)),
        ("fund_generate_style", _keep(funet_pole.style_adapter)),
        ("fund_generate_next", _keep(funet_work.next_word_predictor)),
    ),
    "fund_understand": (
        ("fund_understand_context", _keep(brain.context_router)),
        ("fund_understand_capability", _keep(brain.capability_router)),
        ("fund_understand_tool", _keep(brain.tool_router)),
        ("fund_understand_agent", _keep(brain.agent_router)),
        ("fund_understand_contract", _keep(brain.task_contract)),
        ("fund_understand_place", _keep(brain.environment_model)),
        ("fund_understand_event", _keep(brain.event_model)),
        ("fund_understand_commands", _keep(pia.spoken_command_splitter)),
        ("fund_understand_plan", _plan_only),
    ),
    "fund_manage": (
        ("fund_manage_plan", _keep(brain.mission_planner)),
        ("fund_manage_order", _keep(latency._dependency_sorter)),
        ("fund_manage_timeout", _keep(latency._timeout_marker)),
        ("fund_manage_retry", _keep(latency._retry_cap)),
        ("fund_manage_archive", _keep(brain.mission_archive)),
        ("fund_manage_checkpoint", _keep(brain.checkpoint_manager)),
        ("fund_manage_escalation", _keep(brain.escalation_manager)),
        ("fund_manage_done", _keep(brain.completion_verifier)),
        ("fund_manage_recovery", _keep(brain.recovery_manager)),
    ),
    "fund_express": (
        ("fund_express_punctuation", _keep(funet_work.punctuation_auto_placer)),
        ("fund_express_style", _keep(funet_pole.style_adapter)),
        ("fund_express_parts", _keep(brain.response_composer)),
        ("fund_express_reformulate", _keep(funet_pole.reformulator)),
        ("fund_express_answer", _keep(brain.answer_critic)),
        ("fund_express_voice", _keep(personal_pole.voice_response)),
        ("fund_express_tone", _keep(pia.tone_adaptation_engine)),
        ("fund_express_spelling", _keep(pia.spelling)),
        ("fund_express_clarity", _keep(pia.grammar)),
    ),
    "fund_respect": (
        ("fund_respect_confirm", _keep(personal_work.confirmation_decider)),
        ("fund_respect_charter", _keep(personal_work.preference_follower)),
        ("fund_respect_firewall", _keep(action_firewall)),
        ("fund_respect_context", _keep(brain.context_router)),
        ("fund_respect_route", _keep(latency._route_guard)),
        ("fund_respect_sensitive", _keep(latency._sensitive_skip)),
        ("fund_respect_partition", _keep(latency._user_partition)),
        ("fund_respect_preference", _keep(brain.preference_learner)),
        ("fund_respect_hold", _keep(brain.answer_critic)),
    ),
    "fund_loyalty": (
        ("fund_loyalty_profile", _keep(pia.personality_profile_selector)),
        ("fund_loyalty_guard", _keep(pia.personality_consistency_guard)),
        ("fund_loyalty_profile_sheet", _keep(pia.personality_profile)),
        ("fund_loyalty_preference", _keep(brain.preference_learner)),
        ("fund_loyalty_strategy", _keep(brain.strategy_learner)),
        ("fund_loyalty_skill", _keep(brain.skill_learner)),
        ("fund_loyalty_tone", _keep(pia.tone_adaptation_engine)),
        ("fund_loyalty_charter", _keep(personal_work.preference_follower)),
        ("fund_loyalty_style", _keep(funet_pole.style_adapter)),
    ),
    "fund_memory": (
        ("fund_memory_forget", _keep(pia.memory_forgetting)),
        ("fund_memory_provenance", _keep(pia.memory_provenance)),
        ("fund_memory_expire", _keep(pia.memory_expiration_manager)),
        ("fund_memory_correct", _keep(pia.memory_correction_manager)),
        ("fund_memory_conflict", _keep(pia.memory_conflict_analyzer)),
        ("fund_memory_utility", _keep(pia.memory_utility_evaluator)),
        ("fund_memory_integrity", _keep(pia.memory_integrity_auditor)),
        ("fund_memory_partition", _keep(latency._user_partition)),
        ("fund_memory_sensitive", _keep(latency._sensitive_skip)),
    ),
    "fund_responsibility": (
        ("fund_responsibility_explain", _keep(brain.decision_explainer)),
        ("fund_responsibility_done", _keep(brain.completion_verifier)),
        ("fund_responsibility_cost", _keep(brain.cost_analyzer)),
        ("fund_responsibility_benefit", _keep(brain.benefit_analyzer)),
        ("fund_responsibility_utility", _keep(brain.utility_optimizer)),
        ("fund_responsibility_risk", _keep(brain.risk_analyzer)),
        ("fund_responsibility_constraint", _keep(brain.constraint_solver)),
        ("fund_responsibility_priority", _keep(brain.priority_engine)),
        ("fund_responsibility_tradeoff", _keep(brain.tradeoff_engine)),
    ),
    "fund_legality": (
        ("fund_legality_clauses", _pole("legal_compliance", "legal_document_analysis")),
        ("fund_legality_risks", _pole("legal_compliance", "legal_risk")),
        ("fund_legality_trace", _pole("legal_compliance", "legal_trace")),
        ("fund_legality_protocol", _pole("scientific_instruments", "protocol_gate")),
        ("fund_legality_firewall", _keep(action_firewall)),
        ("fund_legality_confirm", _keep(personal_work.confirmation_decider)),
        ("fund_legality_route", _keep(latency._route_guard)),
        ("fund_legality_sensitive", _keep(latency._sensitive_refuse)),
        ("fund_legality_charter", _keep(personal_work.preference_follower)),
    ),
    "fund_conscience": (
        ("fund_conscience_eval", _keep(brain.self_evaluator)),
        ("fund_conscience_observe", _keep(brain.observation_loop)),
        ("fund_conscience_stop", _keep(brain.stopping_criterion_manager)),
        ("fund_conscience_confidence", _keep(brain.confidence_estimator)),
        ("fund_conscience_bias", _keep(brain.bias_detector)),
        ("fund_conscience_error", _keep(brain.error_detector)),
        ("fund_conscience_assumption", _keep(brain.hidden_assumption_detector)),
        ("fund_conscience_depth", _keep(latency._depth_selector)),
        ("fund_conscience_answer", _keep(brain.answer_critic)),
    ),
    "fund_connaissance": (
        ("fund_connaissance_sources", _keep(brain.knowledge_source_evaluator)),
        ("fund_connaissance_keep", _keep(brain.knowledge_consolidator)),
        ("fund_connaissance_separate", _keep(brain.fact_hypothesis_separator)),
        ("fund_connaissance_links", _keep(brain.cross_domain_linker)),
        ("fund_connaissance_conflict", _keep(brain.knowledge_conflict_resolver)),
        ("fund_connaissance_update", _keep(brain.knowledge_update_detector)),
        ("fund_connaissance_literature", _keep(brain.scientific_literature_analyzer)),
        ("fund_connaissance_provenance", _keep(pia.memory_provenance)),
        ("fund_connaissance_hypothesis", _keep(brain.discovery_hypothesis_generator)),
    ),
    "fund_sagesse": (
        ("fund_sagesse_stop", _keep(brain.stopping_criterion_manager)),
        ("fund_sagesse_cost", _keep(brain.cost_analyzer)),
        ("fund_sagesse_benefit", _keep(brain.benefit_analyzer)),
        ("fund_sagesse_utility", _keep(brain.utility_optimizer)),
        ("fund_sagesse_risk", _keep(brain.risk_analyzer)),
        ("fund_sagesse_constraint", _keep(brain.constraint_solver)),
        ("fund_sagesse_priority", _keep(brain.priority_engine)),
        ("fund_sagesse_explain", _keep(brain.decision_explainer)),
        ("fund_sagesse_confidence", _keep(brain.final_confidence_calibrator)),
    ),
    "fund_intelligence": (
        ("fund_intelligence_kernel", _count("kernel")),
        ("fund_intelligence_speed", _count("speed")),
        ("fund_intelligence_self", _count("fundamental")),
        ("fund_intelligence_validation", _count("validation")),
        ("fund_intelligence_study", _count("study")),
        ("fund_intelligence_brain", _count("brain")),
        ("fund_intelligence_disjoint", _disjoint),
        ("fund_intelligence_present", _present),
        ("fund_intelligence_plan", _plan_only),
    ),
    "fund_vocal": (
        ("fund_vocal_stt", _keep(personal_work.speech_to_text)),
        ("fund_vocal_script", _keep(personal_pole.voice_response)),
        ("fund_vocal_interrupt", _keep(pia.voice_interrupt)),
        ("fund_vocal_split", _keep(pia.spoken_command_splitter)),
        ("fund_vocal_context", _keep(personal_pole.voice_context_adapter)),
        ("fund_vocal_latency", _keep(pia.voice_latency_optimizer)),
        ("fund_vocal_clean", _keep(pia.acoustic_cleaner)),
        ("fund_vocal_phonetic", _keep(pia.phonetic_decoder)),
        ("fund_vocal_vad", _keep(pia.vad)),
    ),
    "fund_ecrit": (
        ("fund_ecrit_punctuation", _keep(pia.punctuation)),
        ("fund_ecrit_spelling", _keep(pia.spelling)),
        ("fund_ecrit_rewrite", _keep(pia.rewrite)),
        ("fund_ecrit_style", _keep(funet_pole.style_adapter)),
        ("fund_ecrit_compose", _keep(brain.response_composer)),
        ("fund_ecrit_reformulate", _keep(funet_pole.reformulator)),
        ("fund_ecrit_answer", _keep(brain.answer_critic)),
        ("fund_ecrit_tone", _keep(pia.tone_adaptation_engine)),
        ("fund_ecrit_ghost", _keep(pia.ghost_writing)),
    ),
    "fund_humour": (
        ("fund_humour_text", _keep(pia.text_emotion)),
        ("fund_humour_tone", _keep(pia.emotional_regulation)),
        ("fund_humour_response", _keep(pia.emotional_response)),
        ("fund_humour_uncertainty", _keep(pia.emotional_uncertainty_estimator)),
        ("fund_humour_state", _keep(pia.emotional_state)),
        ("fund_humour_context", _keep(pia.context_emotion)),
        ("fund_humour_voice", _keep(pia.emotion_voice)),
        ("fund_humour_face", _keep(personal_pole.facial_expression)),
        ("fund_humour_load", _keep(pia.cognitive_state)),
    ),
    "fund_confiance": (
        ("fund_confiance_estimate", _keep(brain.confidence_estimator)),
        ("fund_confiance_final", _keep(brain.final_confidence_calibrator)),
        ("fund_confiance_consent", _keep(pia.consent_controller)),
        ("fund_confiance_memory", _keep(pia.memory_confidence_tracker)),
        ("fund_confiance_answer", _keep(brain.answer_critic)),
        ("fund_confiance_evidence", _keep(brain.evidence_strength_evaluator)),
        ("fund_confiance_bias", _keep(brain.bias_detector)),
        ("fund_confiance_stop", _keep(brain.stopping_criterion_manager)),
        ("fund_confiance_route", _keep(latency._route_guard)),
    ),
    "fund_reconnaissance": (
        ("fund_reconnaissance_place", _keep(brain.environment_model)),
        ("fund_reconnaissance_event", _keep(brain.event_model)),
        ("fund_reconnaissance_time", _keep(brain.temporal_model)),
        ("fund_reconnaissance_cause", _keep(brain.causal_model)),
        ("fund_reconnaissance_social", _keep(brain.social_model)),
        ("fund_reconnaissance_device", _keep(brain.device_model)),
        ("fund_reconnaissance_application", _keep(brain.application_model)),
        ("fund_reconnaissance_skill", _keep(brain.skill_learner)),
        ("fund_reconnaissance_capability", _keep(brain.capability_discovery)),
    ),
}

TEAMS: dict[str, tuple[str, ...]] = {super_id: tuple(agent_id for agent_id, _handler in rows) for super_id, rows in _BINDINGS.items()}
EXTRA_HANDLERS: dict[str, Handler] = {agent_id: handler for rows in _BINDINGS.values() for agent_id, handler in rows}
