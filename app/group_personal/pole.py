"""Roles of personal pole I. Local work only. No audio, mesh, or cipher is produced."""

from __future__ import annotations

import ast
import re
from typing import Any, Callable

from app.cognitive_super_core.cognition import scrub_text
from app.group_personal import work
from app.personal_assistant.assistant import (
    notification_priority,
    split_commands,
    summarize_messages,
    suspicious_message,
)

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_SENSITIVE = ("publie", "envoie", "paie", "supprime")
_UNAVAILABLE = {"search", "voice", "vision", "avatar", "azure"}


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", body


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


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


def voice_response(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    script = _text(payload).strip()
    return _done({"script": script, "spoken": False, "audio_written": False})


def voice_context_adapter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "")
    accepted = tone in {"calme", "direct", "amical"}
    return _done({"tone": tone if accepted else "", "accepted": accepted, "audio_written": False})


def continuous_voice_exchange(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    turns = _strings(payload.get("turns"))
    return _done({"turns": len(turns), "loop_running": False, "audio_written": False})


def voice_coordinator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ready = bool(_text(payload).strip())
    return _done({"ready": ready, "second_brain": False, "audio_written": False})


def facial_expression(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    expression = str(payload.get("expression") or "")
    accepted = expression in {"neutral", "sourire", "serieux"}
    return _done({"expression": expression if accepted else "", "accepted": accepted, "generated": False})


def avatar_appearance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    label = str(payload.get("label") or "")
    return _done({"label": label, "prepared": bool(label), "mesh_generated": False})


def body_movement(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    pose = str(payload.get("pose") or "")
    accepted = pose in {"idle", "nod", "wave"}
    return _done({"pose": pose if accepted else "", "accepted": accepted, "simulated": False})


def voice_animation_coordinator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ready = bool(_text(payload).strip()) and bool(str(payload.get("expression") or ""))
    return _done({"ready": ready, "rendered": False, "audio_written": False})


def avatar_render(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return work.frame_rate_locker(payload)


def goal_reader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    commands = split_commands(_text(payload))
    return _done({"goal": commands[0] if commands else "", "authorized_action": False})


def action_preparer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    actions = _strings(payload.get("actions"))
    return _done({"actions": actions, "executed": False})


def progress_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = [item for item in payload.get("tasks") or [] if isinstance(item, dict)]
    done = [item for item in tasks if item.get("done") is True]
    return _done({"done": len(done), "total": len(tasks), "executed": False})


def error_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    error = str(payload.get("error") or "")
    return _done({"error": error, "found": bool(error), "executed": False})


def pending_task_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    pending = [item.get("name") for item in payload.get("tasks") or [] if isinstance(item, dict) and item.get("done") is not True and isinstance(item.get("name"), str)]
    return _done({"pending": pending, "executed": False})


def result_verifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"reached": payload.get("expected") == payload.get("actual") and payload.get("expected") is not None, "executed": False})


def value_comparator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = payload.get("left")
    right = payload.get("right")
    if not _number(left) or not _number(right):
        return _done({"compared": False})
    relation = "equal" if float(left) == float(right) else "greater" if float(left) > float(right) else "less"
    return _done({"relation": relation, "compared": True})


def ratio_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    part = payload.get("part")
    whole = payload.get("whole")
    if not _number(part) or not _number(whole) or float(whole) == 0:
        return _done({"ratio": None})
    return _done({"ratio": float(part) / float(whole)})


def geometry_calculator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    width = payload.get("width")
    height = payload.get("height")
    if not _number(width) or not _number(height):
        return _done({"diagonal": None})
    return _done({"diagonal": (float(width) ** 2 + float(height) ** 2) ** 0.5})


def statistics_processor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    numbers = [float(item) for item in payload.get("numbers") or [] if _number(item)]
    if not numbers:
        return _done({"mean": None})
    return _done({"mean": sum(numbers) / len(numbers), "count": len(numbers)})


def quantity_estimator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rate = payload.get("rate")
    count = payload.get("count")
    if not _number(rate) or not _number(count):
        return _done({"estimate": None})
    return _done({"estimate": float(rate) * float(count)})


def result_consistency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    numbers = [float(item) for item in payload.get("numbers") or [] if _number(item)]
    total = payload.get("total")
    if not numbers or not _number(total):
        return _done({"consistent": False})
    return _done({"consistent": abs(sum(numbers) - float(total)) < 1e-6})


def result_presenter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    label = str(payload.get("label") or "résultat")
    value = payload.get("value")
    if not _number(value):
        return _done({"text": "", "presented": False})
    return _done({"text": f"{label}: {value}", "presented": True})


def habit_identifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[str, int] = {}
    for item in _strings(payload.get("events")):
        counts[item] = counts.get(item, 0) + 1
    habits = [item for item, count in counts.items() if count >= 1]
    return _done({"habits": habits, "inferred": False})


def interest_reader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    interests = _strings(payload.get("interests"))
    return _done({"interests": interests, "count": len(interests), "inferred": False})


def vocabulary_adapter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    for source, target in glossary.items():
        if isinstance(source, str) and source and isinstance(target, str):
            text = text.replace(source, target)
    return _done({"text": text, "adapted": text != _text(payload), "inferred": False})


def preference_reader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    preferences = payload.get("preferences") if isinstance(payload.get("preferences"), dict) else {}
    return _done({"keys": [key for key in preferences if isinstance(key, str)], "learned": False})


def routine_spotter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[str, int] = {}
    for item in _strings(payload.get("events")):
        counts[item] = counts.get(item, 0) + 1
    repeated = [item for item, count in counts.items() if count >= 2]
    return _done({"repeated": repeated, "inferred": False})


def recommendation_adapter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    interests = set(_strings(payload.get("interests")))
    chosen = [item for item in _strings(payload.get("options")) if item in interests]
    return _done({"chosen": chosen, "inferred": False})


def authorized_context_keeper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    allowed = set(_strings(payload.get("authorized")))
    context = payload.get("context") if isinstance(payload.get("context"), dict) else {}
    kept = {key: value for key, value in context.items() if key in allowed}
    return _done({"context": kept, "disk_touched": False})


def user_memory_separator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {}
    for item in payload.get("memories") or []:
        if isinstance(item, dict) and isinstance(item.get("user_id"), str) and isinstance(item.get("content"), str):
            groups.setdefault(item["user_id"], []).append(item["content"])
    return _done({"groups": groups, "mixed": False})


def private_memory_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = str(payload.get("user_id") or "")
    kept = []
    for item in payload.get("memories") or []:
        if not isinstance(item, dict) or item.get("user_id") != user_id:
            continue
        content = item.get("content")
        if isinstance(content, str):
            kept.append(scrub_text(content))
    return _done({"memories": kept, "leaked": False, "encrypted": False})


def code_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    description = _text(payload).replace("\n", " ").strip()[:120]
    if not description:
        return _done({"source": "", "generated": False, "executed": False, "written": False})
    source = f"def task():\n    # {description}\n    return None\n"
    return _done({"source": source, "generated": True, "executed": False, "written": False})


def code_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = payload.get("source")
    if not isinstance(source, str) or len(source) > 4000:
        return "BLOCKED", {"executed": False}
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return _done({"functions": 0, "valid": False, "executed": False})
    functions = sum(isinstance(node, ast.FunctionDef) for node in ast.walk(tree))
    return _done({"functions": functions, "valid": True, "executed": False})


def correction_proposer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = payload.get("source")
    if not isinstance(source, str):
        return _done({"suggestion": "", "applied": False, "executed": False})
    try:
        ast.parse(source)
    except SyntaxError as exc:
        return _done({"suggestion": exc.msg, "applied": False, "executed": False})
    return _done({"suggestion": "", "applied": False, "executed": False})


def test_preparer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("name") or "")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        return _done({"source": "", "prepared": False, "executed": False})
    return _done({"source": f"def test_{name}():\n    assert True\n", "prepared": True, "executed": False})


def test_result_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    results = _strings(payload.get("results"))
    return _done({"passed": results.count("passed"), "failed": results.count("failed"), "executed": False})


def change_verifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    failed = payload.get("failed")
    accepted = isinstance(failed, int) and not isinstance(failed, bool) and failed == 0
    return _done({"accepted": accepted, "deployed": False})


def urgency_spotter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    priority = notification_priority(str(payload.get("title") or ""), str(payload.get("message") or ""))
    return _done({"priority": priority, "urgent": priority == "high", "sent": False})


def important_summarizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    messages = payload.get("messages") if isinstance(payload.get("messages"), list) else []
    body = summarize_messages([str(item) for item in messages])
    body["sent"] = False
    return "COMPLETED", body


def notification_organizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {"high": [], "normal": [], "low": []}
    for item in payload.get("items") or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "")
        groups[notification_priority(title, str(item.get("message") or ""))].append(title)
    return _done({"groups": groups, "delivered": False})


def distraction_filter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = []
    for item in payload.get("items") or []:
        if not isinstance(item, dict):
            continue
        priority = notification_priority(str(item.get("title") or ""), str(item.get("message") or ""))
        if priority != "low":
            kept.append(str(item.get("title") or ""))
    return _done({"kept": kept, "delivered": False})


def context_change_spotter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    previous = str(payload.get("previous") or "")
    current = str(payload.get("current") or "")
    return _done({"changed": bool(previous) and bool(current) and previous != current, "watched": False})


def deadline_identifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    dates = sorted(_strings(payload.get("dates")))
    return _done({"dates": dates, "stored_external": False})


def alert_adapter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    busy = str(payload.get("status") or "") == "busy"
    return _done({"short": busy, "os_changed": False})


def risk_highlighter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"risk": _sensitive(_text(payload)), "executed": False})


def next_priority(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    best = ""
    score = -1
    for item in payload.get("items") or []:
        if not isinstance(item, dict) or not isinstance(item.get("title"), str) or not _number(item.get("score")):
            continue
        if float(item["score"]) > score:
            score = float(item["score"])
            best = item["title"]
    return _done({"title": best, "sent": False})


def identity_verifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ok = payload.get("identity_ok")
    return _done({"verified": ok is True, "samples_taken": False, "biometric": False})


def permission_controller(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    permissions = payload.get("permissions") if isinstance(payload.get("permissions"), list) else []
    sensitive = bool(payload.get("sensitive")) or _sensitive(_text(payload))
    allowed = (not sensitive) or ("SENSITIVE_EXECUTE" in permissions)
    return _done({"allowed": allowed, "authorized_action": False, "executed": False})


def exchange_protector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"text": scrub_text(_text(payload)), "remote_send": False, "encrypted": False})


def suspicious_access_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    attempts = payload.get("attempts")
    flagged = isinstance(attempts, int) and not isinstance(attempts, bool) and attempts >= 5
    return _done({"flagged": flagged, "captured": False})


def manipulation_spotter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = suspicious_message(_text(payload))
    report["sent"] = False
    return "COMPLETED", report


def sensitive_action_controller(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if _sensitive(_text(payload)) and not payload.get("confirmed"):
        return "BLOCKED", {"executed": False, "reason": "confirmation_required"}
    return _done({"executed": False, "confirmed": bool(payload.get("confirmed"))})


def component_security_checker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("component") or "")
    return _done({"accepted": bool(name) and name not in _UNAVAILABLE, "unavailable": name in _UNAVAILABLE})


def security_auditor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    event = str(payload.get("event") or "")
    return _done({"event": event, "recorded": bool(event), "stored_external": False})


def text_translator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return work.idiom_translator(payload) if _text(payload).lower() in {"it's raining cats and dogs", "il pleut des cordes"} else _glossary(payload, "translated")


def conversation_translator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    lines = []
    for line in _strings(payload.get("lines")):
        for source, target in glossary.items():
            if isinstance(source, str) and isinstance(target, str):
                line = line.replace(source, target)
        lines.append(line)
    return _done({"lines": lines, "model_used": False})


def context_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = _strings(payload.get("keep"))
    text = _text(payload)
    return _done({"kept": [term for term in kept if term and term in text], "model_used": False})


def voice_message_translator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    transcript = payload.get("transcript")
    if not isinstance(transcript, str) or not transcript.strip():
        return _done({"transcript_produced": False, "audio_written": False})
    return _done({"text": transcript.strip(), "transcript_produced": True, "audio_written": False, "model_used": False})


def translation_consistency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = set(_text(payload).lower().split())
    translation = set(str(payload.get("translation") or "").lower().split())
    shared = sorted(source.intersection(translation))
    return _done({"shared": shared, "model_used": False})


def _glossary(payload: dict[str, Any], flag: str) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    changed = False
    for source, target in glossary.items():
        if isinstance(source, str) and source and isinstance(target, str) and source in text:
            text = text.replace(source, target)
            changed = True
    return _done({"text": text, flag: changed, "model_used": False})


def emotional_nuance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "")
    accepted = tone in {"joyeux", "calme", "serieux"}
    return _done({"tone": tone if accepted else "", "accepted": accepted, "audio_written": False})


def voice_language(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    language = str(payload.get("language") or "")
    return _done({"language": language if language in {"fr", "en"} else "", "accepted": language in {"fr", "en"}, "audio_written": False})


def authorized_voice_identity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    voice_id = str(payload.get("voice_id") or "")
    allowed = payload.get("authorized") is True and bool(voice_id)
    return _done({"voice_id": voice_id if allowed else "", "allowed": allowed, "samples_retained": False, "audio_written": False})


def voice_permission_check(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"clone": False, "samples_retained": False, "audio_written": False}
    return _done({"clone": False, "allowed": True, "samples_retained": False, "audio_written": False})


def voice_output_coordinator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"ready": bool(_text(payload).strip()), "audio_written": False, "sent": False})


HANDLERS: dict[str, Handler] = {
    "wake_word_detector": work.wake_word,
    "command_recognizer": work.intent_extractor,
    "contextual_speech": work.contextual_filler,
    "voice_response": voice_response,
    "voice_context_adapter": voice_context_adapter,
    "continuous_voice_exchange": continuous_voice_exchange,
    "voice_coordinator": voice_coordinator,
    "avatar_appearance": avatar_appearance,
    "facial_expression": facial_expression,
    "lip_sync": work.audio_stream_aligner,
    "voice_latency_reducer": work.voice_latency,
    "eye_movement": work.eye_tracker,
    "natural_gesture": work.gesture_binder,
    "emotion_expression": work.emotion_syncer,
    "body_movement": body_movement,
    "appearance_adapter": work.style_swapper,
    "voice_animation_coordinator": voice_animation_coordinator,
    "avatar_render": avatar_render,
    "goal_reader": goal_reader,
    "step_decomposer": work.logic_prototyper,
    "action_preparer": action_preparer,
    "execution_order": work.task_chainer,
    "progress_tracker": progress_tracker,
    "error_detector": error_detector,
    "correction_preparer": work.error_recovery,
    "pending_task_manager": pending_task_manager,
    "authorization_requester": work.confirmation_decider,
    "result_verifier": result_verifier,
    "unit_converter": work.numeric_formatter,
    "value_comparator": value_comparator,
    "ratio_analyzer": ratio_analyzer,
    "geometry_calculator": geometry_calculator,
    "statistics_processor": statistics_processor,
    "quantity_estimator": quantity_estimator,
    "result_consistency": result_consistency,
    "calculation_optimizer": work.algorithmic_optimizer,
    "result_presenter": result_presenter,
    "preference_reader": preference_reader,
    "habit_identifier": habit_identifier,
    "interest_reader": interest_reader,
    "vocabulary_adapter": vocabulary_adapter,
    "activity_context": work.activity_sensor,
    "routine_spotter": routine_spotter,
    "recommendation_adapter": recommendation_adapter,
    "authorized_context_keeper": authorized_context_keeper,
    "user_memory_separator": user_memory_separator,
    "private_memory_guard": private_memory_guard,
    "code_generator": code_generator,
    "code_analyzer": code_analyzer,
    "syntax_validator": work.syntax_validator,
    "correction_proposer": correction_proposer,
    "code_refactorer": work.refactoring_engine,
    "test_preparer": test_preparer,
    "test_result_analyzer": test_result_analyzer,
    "dependency_helper": work.dependency_resolver,
    "component_integrator": work.api_binder,
    "change_verifier": change_verifier,
    "priority_detector": work.notification_grader,
    "urgency_spotter": urgency_spotter,
    "important_summarizer": important_summarizer,
    "notification_organizer": notification_organizer,
    "distraction_filter": distraction_filter,
    "context_change_spotter": context_change_spotter,
    "deadline_identifier": deadline_identifier,
    "alert_adapter": alert_adapter,
    "risk_highlighter": risk_highlighter,
    "next_priority": next_priority,
    "identity_verifier": identity_verifier,
    "permission_controller": permission_controller,
    "exchange_protector": exchange_protector,
    "suspicious_access_detector": suspicious_access_detector,
    "manipulation_spotter": manipulation_spotter,
    "sensitive_action_controller": sensitive_action_controller,
    "private_information_guard": work.memory_shield,
    "component_security_checker": component_security_checker,
    "security_auditor": security_auditor,
    "crypto_protection_preparer": work.quantum_encrypter,
    "text_translator": text_translator,
    "conversation_translator": conversation_translator,
    "idiom_adapter": work.idiom_translator,
    "slang_reader": work.slang_decoder,
    "context_translation": context_translation,
    "voice_message_translator": voice_message_translator,
    "translated_subtitles": work.subtitle_injector,
    "live_translation": work.latency_compandor,
    "translation_consistency": translation_consistency,
    "text_to_voice": voice_response,
    "pitch_adapter": work.pitch_matcher,
    "speech_rhythm": work.speed_controller,
    "intonation_controller": work.tonal_shifter,
    "emotional_nuance": emotional_nuance,
    "voice_language": voice_language,
    "authorized_voice_identity": authorized_voice_identity,
    "synthesis_fluency": work.breathing_simulator,
    "voice_permission_check": voice_permission_check,
    "voice_output_coordinator": voice_output_coordinator,
}
