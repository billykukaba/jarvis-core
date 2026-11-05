"""Ten personal super-agents and their one hundred specialist slots.

Each slot does the local part of its job on values the caller supplies.
Slots that would click, move files, publish, execute code, inject, roll
back, or wipe stay blocked. None writes audio, a mesh, or a secret.
"""

from __future__ import annotations

import json
import re
from typing import Any, Callable

from app.agent_ecosystem.agents import GhostwriterAgent
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.cognition import scrub_text
from app.group_personal import pole, work
from app.personal_assistant.assistant import (
    notification_priority,
    split_commands,
    summarize_messages,
    suspicious_message,
)

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _blocked(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "BLOCKED", {"connected": False, **flags}

    return handle


def _commands(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"commands": split_commands(str(payload.get("text") or ""))}


def _interrupt(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "interrupted": bool(payload.get("interrupt")),
        "audio_stopped": False,
    }


def _draft(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    produced = GhostwriterAgent().handle(
        AgentTask(agent_id="omni_ghostwriter", objective=text or "Brouillon.", context={"mode": "suggestion"})
    )
    return "COMPLETED", {
        "draft": produced["result"]["draft"],
        "sent": False,
    }


def _schedule(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = [item for item in payload.get("items") or [] if isinstance(item, str)]
    return "COMPLETED", {"scheduled": items, "executed": False}


def _log(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"entry": str(payload.get("entry") or ""), "stored_external": False}


def _math(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    expression = str(payload.get("expression") or "").replace(" ", "")
    try:
        value = _arithmetic(expression)
    except (ValueError, ZeroDivisionError, IndexError):
        return "COMPLETED", {"solved": False, "value": None}
    return "COMPLETED", {"solved": True, "value": value}


def _parse(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    raw = payload.get("raw")
    if not isinstance(raw, str):
        return "COMPLETED", {"parsed": False}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return "COMPLETED", {"parsed": False}
    return "COMPLETED", {"parsed": True, "value": value}


def _count(key: str) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        items = [item for item in payload.get(key) or [] if isinstance(item, str) and item.strip()]
        return "COMPLETED", {"items": items, "count": len(items), "inferred": False}

    return handle


def _privacy(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"text": scrub_text(str(payload.get("text") or "")), "encrypted": False}


def _trigger(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    expected = str(payload.get("expected") or "")
    current = str(payload.get("current") or "")
    return "COMPLETED", {"triggered": bool(expected) and expected == current, "watched": False}


def _summary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    messages = payload.get("messages") if isinstance(payload.get("messages"), list) else []
    body = summarize_messages([str(item) for item in messages])
    body["sent"] = False
    return "COMPLETED", body


def _escalate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    priority = notification_priority(str(payload.get("title") or ""), str(payload.get("message") or ""))
    return "COMPLETED", {"priority": priority, "escalated": priority == "high", "sent": False}


def _mute(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"mute_until": payload.get("until"), "os_changed": False}


def _bundle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {"high": [], "normal": [], "low": []}
    for item in payload.get("items") or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "")
        priority = notification_priority(title, str(item.get("message") or ""))
        groups[priority].append(title)
    return "COMPLETED", {"groups": groups, "delivered": False}


def _phishing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = suspicious_message(str(payload.get("text") or ""))
    report["sent"] = False
    return "COMPLETED", report


def _language(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    if any(token in text for token in ("bonjour", "prépare", "prepare")):
        code = "fr"
    elif "hello" in text:
        code = "en"
    else:
        code = "und"
    return "COMPLETED", {"language": code, "model_loaded": False}


def _glossary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    for source, target in glossary.items():
        if isinstance(source, str) and isinstance(target, str):
            text = text.replace(source, target)
    return "COMPLETED", {"text": text, "translated": False}


_HANDLERS: dict[str, Handler] = {
    "intent_extractor": work.intent_extractor,
    "multi_command_splitter": _commands,
    "interrupt_handler": _interrupt,
    "emotion_syncer": work.emotion_syncer,
    "style_swapper": work.style_swapper,
    "draft_formulator": _draft,
    "action_scheduler": _schedule,
    "preference_follower": work.preference_follower,
    "task_chainer": work.task_chainer,
    "error_recovery": work.error_recovery,
    "confirmation_decider": work.confirmation_decider,
    "action_log_writer": _log,
    "math_solver": _math,
    "data_parser": _parse,
    "matrix_cruncher": work.matrix_cruncher,
    "numeric_formatter": work.numeric_formatter,
    "habit_tracker": _count("events"),
    "interest_mapping": _count("interests"),
    "social_circle_indexer": _count("names"),
    "vocabulary_adapter": _count("words"),
    "life_milestone_logger": _count("milestones"),
    "privacy_filter": _privacy,
    "context_trigger": _trigger,
    "syntax_validator": work.syntax_validator,
    "notification_grader": work.notification_grader,
    "summary_generator": _summary,
    "urgency_escalator": _escalate,
    "mute_scheduler": _mute,
    "intelligent_bundler": _bundle,
    "read_status_sync": work.read_status_sync,
    "phishing_blocker": _phishing,
    "language_identifier": _language,
    "vocab_customizer": _glossary,
    "subtitle_injector": work.subtitle_injector,
    "ui_automator": _blocked({"clicked": False, "reason": "no_interface_control"}),
    "file_exchanger": _blocked({"transferred": False}),
    "bulk_publisher": _blocked({"published": False}),
    "search_history_weaver": work.search_history_weaver,
    "sandbox_executer": _blocked({"executed": False}),
    "dynamic_injector": _blocked({"injected": False}),
    "rollback_controller": _blocked({"rollback_performed": False}),
    "instant_wipe_controller": _blocked({"wiped": False, "files_deleted": False}),
    "voice_wake_word": work.wake_word,
    "acoustic_cleaner": work.acoustic_cleaner,
    "phonetic_decoder": work.phonetic_decoder,
    "prosody_analyzer": work.prosody_analyzer,
    "speech_to_text_streamer": work.speech_to_text,
    "contextual_filler": work.contextual_filler,
    "voice_latency_minimizer": work.voice_latency,
    "mesh_deformation": work.mesh_deformation,
    "micro_expression_generator": work.micro_expression,
    "dynamic_lighting_painter": work.dynamic_lighting,
    "physics_cloth_hair": work.physics_step,
    "gesture_binder": work.gesture_binder,
    "texture_streamer": work.texture_streamer,
    "eye_tracking_simulator": work.eye_tracker,
    "avatar_frame_rate_locker": work.frame_rate_locker,
    "algorithmic_optimizer": work.algorithmic_optimizer,
    "graph_plotter": work.graph_plotter,
    "performance_benchmarker": work.performance_benchmarker,
    "memory_allocator": work.memory_allocator,
    "parallel_threader": work.parallel_threader,
    "predictive_analytics": work.predictive_analytics,
    "mood_detector": work.mood_detector,
    "profile_synchronizer": work.profile_synchronizer,
    "logic_prototyper": work.logic_prototyper,
    "bug_hunter": work.bug_hunter,
    "code_formatter": work.code_formatter,
    "api_binder": work.api_binder,
    "dependency_resolver": work.dependency_resolver,
    "refactoring_engine": work.refactoring_engine,
    "activity_sensor": work.activity_sensor,
    "audio_reader": work.audio_reader,
    "visual_displayer": work.visual_displayer,
    "feedback_learner": work.feedback_learner,
    "biometric_guard": work.biometric_guard,
    "packet_inspector": work.packet_inspector,
    "memory_shield": work.memory_shield,
    "malware_scanner": work.malware_scanner,
    "anomalous_behavior_detector": work.anomalous_behavior,
    "quantum_encrypter": work.quantum_encrypter,
    "access_token_renewer": work.access_token_renewer,
    "device_fingerprinter": work.device_fingerprinter,
    "idiom_translator": work.idiom_translator,
    "audio_stream_aligner": work.audio_stream_aligner,
    "text_overlay_painter": work.text_overlay_painter,
    "slang_decoder": work.slang_decoder,
    "dialect_matcher": work.dialect_matcher,
    "offline_model_loader": work.offline_model_loader,
    "latency_compandor": work.latency_compandor,
    "acoustic_sampler": work.acoustic_sampler,
    "pitch_matcher": work.pitch_matcher,
    "breathing_simulator": work.breathing_simulator,
    "tonal_shifter": work.tonal_shifter,
    "speed_controller": work.speed_controller,
    "artefact_cleaner": work.artefact_cleaner,
    "phoneme_library_builder": work.phoneme_library,
    "multi_language_vectorizer": work.multi_language_vectorizer,
    "voice_storage_encrypter": work.voice_storage_encrypter,
    "streaming_wave_formatter": work.streaming_wave_formatter,
}
_HANDLERS.update(pole.HANDLERS)

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "omniscient_vocal",
        "Omniscient Vocal",
        (
            "wake_word_detector",
            "command_recognizer",
            "contextual_speech",
            "multi_command_splitter",
            "interrupt_handler",
            "voice_response",
            "voice_context_adapter",
            "voice_latency_reducer",
            "continuous_voice_exchange",
            "voice_coordinator",
        ),
    ),
    (
        "avatar_3d_emotions",
        "Avatar 3D et émotions",
        (
            "avatar_appearance",
            "facial_expression",
            "lip_sync",
            "eye_movement",
            "natural_gesture",
            "emotion_expression",
            "body_movement",
            "appearance_adapter",
            "voice_animation_coordinator",
            "avatar_render",
        ),
    ),
    (
        "autonomous_action",
        "Action autonome et Ghost Writer",
        (
            "goal_reader",
            "step_decomposer",
            "action_preparer",
            "execution_order",
            "progress_tracker",
            "error_detector",
            "correction_preparer",
            "pending_task_manager",
            "authorization_requester",
            "result_verifier",
        ),
    ),
    (
        "metric_calculator",
        "Hyper-calculateur métrique",
        (
            "math_solver",
            "unit_converter",
            "value_comparator",
            "ratio_analyzer",
            "geometry_calculator",
            "statistics_processor",
            "quantity_estimator",
            "result_consistency",
            "calculation_optimizer",
            "result_presenter",
        ),
    ),
    (
        "personal_shadow",
        "Contexte personnel",
        (
            "preference_reader",
            "habit_identifier",
            "interest_reader",
            "vocabulary_adapter",
            "activity_context",
            "routine_spotter",
            "recommendation_adapter",
            "authorized_context_keeper",
            "user_memory_separator",
            "private_memory_guard",
        ),
    ),
    (
        "code_assistant",
        "Auto-codage",
        (
            "code_generator",
            "code_analyzer",
            "syntax_validator",
            "correction_proposer",
            "code_refactorer",
            "test_preparer",
            "test_result_analyzer",
            "dependency_helper",
            "component_integrator",
            "change_verifier",
        ),
    ),
    (
        "cognitive_alerts",
        "Alerte et lecture cognitive",
        (
            "priority_detector",
            "urgency_spotter",
            "important_summarizer",
            "distraction_filter",
            "context_change_spotter",
            "notification_organizer",
            "deadline_identifier",
            "alert_adapter",
            "risk_highlighter",
            "next_priority",
        ),
    ),
    (
        "quantum_cyber",
        "Cyber-sécurité",
        (
            "identity_verifier",
            "permission_controller",
            "exchange_protector",
            "suspicious_access_detector",
            "manipulation_spotter",
            "sensitive_action_controller",
            "private_information_guard",
            "component_security_checker",
            "security_auditor",
            "crypto_protection_preparer",
        ),
    ),
    (
        "universal_translation",
        "Traduction universelle",
        (
            "language_identifier",
            "text_translator",
            "conversation_translator",
            "idiom_adapter",
            "slang_reader",
            "context_translation",
            "voice_message_translator",
            "translated_subtitles",
            "live_translation",
            "translation_consistency",
        ),
    ),
    (
        "voice_synthesizer",
        "Synthétiseur vocal",
        (
            "text_to_voice",
            "pitch_adapter",
            "speech_rhythm",
            "intonation_controller",
            "emotional_nuance",
            "voice_language",
            "authorized_voice_identity",
            "synthesis_fluency",
            "voice_permission_check",
            "voice_output_coordinator",
        ),
    ),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [
        {"super_id": super_id, "name": name, "agents": list(agents)}
        for super_id, name, agents in _SUPERS
    ]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(agents)
    return []


def run_agent(super_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    known = set(list_agents(super_id))
    if agent_id not in known:
        return {
            "super_id": super_id,
            "agent_id": agent_id,
            "status": "FAILED",
            "result": {"reason": "unknown_agent"},
            "external_execution": False,
        }
    status, result = _HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)


def _arithmetic(expression: str) -> float:
    if not expression or not re.fullmatch(r"[0-9+\-*/().]+", expression):
        raise ValueError("unsupported_expression")
    position = 0

    def parse_expression() -> float:
        nonlocal position
        value = parse_term()
        while position < len(expression) and expression[position] in "+-":
            operator = expression[position]
            position += 1
            right = parse_term()
            value = value + right if operator == "+" else value - right
        return value

    def parse_term() -> float:
        nonlocal position
        value = parse_factor()
        while position < len(expression) and expression[position] in "*/":
            operator = expression[position]
            position += 1
            right = parse_factor()
            if operator == "/" and right == 0:
                raise ZeroDivisionError
            value = value * right if operator == "*" else value / right
        return value

    def parse_factor() -> float:
        nonlocal position
        if expression[position] == "(":
            position += 1
            value = parse_expression()
            if position >= len(expression) or expression[position] != ")":
                raise ValueError("unsupported_expression")
            position += 1
            return value
        start = position
        while position < len(expression) and (expression[position].isdigit() or expression[position] == "."):
            position += 1
        if start == position:
            raise ValueError("unsupported_expression")
        return float(expression[start:position])

    value = parse_expression()
    if position != len(expression):
        raise ValueError("unsupported_expression")
    return value
