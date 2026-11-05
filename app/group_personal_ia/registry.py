"""Pôle II. Ten personal super-intelligences, each with ten roles.

Roles call the personal catalog, the shared memory genome, or the ghostwriter.
Memory writes go through the central memory port. Nothing here opens a
second memory file, listens to a microphone, renders a face, estimates a
vital sign from a camera, or sends a notification.
"""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.agents import GhostwriterAgent
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.contracts import MemoryStatus, new_id
from app.cognitive_super_core.memory_layer import (
    MEMORY_KINDS,
    ContradictionEngine,
    ForgettingPolicy,
    MemoryEntry,
    MemoryGenome,
    ProvenanceGraph,
    TimeMachine,
)
from app.group_funet import work as funet_work
from app.group_personal.registry import run_agent as run_personal
from app.group_personal import work as personal_work

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_STYLES = {"sobre", "chaleureux", "direct"}
_FATIGUE = {"long_session", "pause"}
_STRESS = ("presse", "pressé", "stress")


def _genome() -> MemoryGenome:
    from app.cognitive_super_core.memory_hub import central_genome

    return central_genome()


_CONTRADICTIONS = ContradictionEngine()
_TIME = TimeMachine()
_FORGETTING = ForgettingPolicy()
_PROVENANCE = ProvenanceGraph()
_VOICES: dict[str, str] = {}


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", body


def _personal(super_id: str, agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = run_personal(super_id, agent_id, payload)
    return result["status"], dict(result["result"])


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _entry(payload: dict[str, Any], kind: str) -> MemoryEntry:
    importance = float(payload["importance"]) if _number(payload.get("importance")) else 0.5
    return MemoryEntry(
        memory_id=str(payload.get("memory_id") or new_id("mem")),
        kind=kind,
        content=str(payload.get("content") or ""),
        source=str(payload.get("source") or "caller"),
        timestamp=str(payload.get("timestamp") or ""),
        importance=importance,
        context=str(payload.get("context") or ""),
        relations=[],
        confidence=float(payload["confidence"]) if _number(payload.get("confidence")) else 0.5,
        provenance_id=new_id("prov"),
        status=str(payload.get("status") or MemoryStatus.POSSIBLE.value),
        subject=str(payload.get("subject") or ""),
        predicate=str(payload.get("predicate") or ""),
        obj=str(payload.get("object") or ""),
        expires_at=str(payload.get("expires_at") or ""),
        sensitive=bool(payload.get("sensitive")),
    )


def _store(payload: dict[str, Any], kind: str) -> tuple[str, dict[str, Any]]:
    user_id = str(payload.get("user_id") or "")
    content = str(payload.get("content") or "")
    if not user_id or not content:
        return _done({"stored": False, "kind": kind, "disk_touched": False, "user_separated": True})
    entry = _entry(payload, kind)
    _genome().add(user_id, entry)
    return _done({
        "stored": True,
        "memory_id": entry.memory_id,
        "kind": kind,
        "user_id": user_id,
        "disk_touched": False,
        "user_separated": True,
    })


def habit_intelligence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("personal_shadow", "habit_identifier", payload)


def interest_intelligence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("personal_shadow", "interest_reader", payload)


def social_circle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    allowed = set(_strings(payload.get("authorized")))
    kept = []
    for item in payload.get("relations") or []:
        if isinstance(item, dict) and isinstance(item.get("kind"), str) and item["kind"] in allowed:
            kept.append({"kind": item["kind"]})
    return _done({"relations": kept, "count": len(kept), "inferred": False, "is_the_person": False})


def vocabulary_profile(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("personal_shadow", "vocabulary_adapter", payload)


def personality_profile(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    style = str(payload.get("style") or "")
    accepted = style in _STYLES
    return _done({"style": style if accepted else "", "accepted": accepted, "inferred": False, "is_the_person": False})


def lifestyle_context(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("personal_shadow", "authorized_context_keeper", payload)


def preference_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.preference_follower(payload)


def routine_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = _personal("personal_shadow", "routine_spotter", payload)
    body["planned"] = _strings(payload.get("routines"))
    body["executed"] = False
    return status, body


def personal_pattern_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("personal_shadow", "routine_spotter", payload)


def digital_twin(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, preferences = _personal("personal_shadow", "preference_reader", payload)
    _status, habits = _personal("personal_shadow", "habit_identifier", payload)
    return _done({
        "keys": preferences.get("keys", []),
        "habits": habits.get("habits", []),
        "is_the_person": False,
        "disk_touched": False,
        "learned": False,
    })


def episodic_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _store(payload, "episodic")


def semantic_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _store(payload, "semantic")


def procedural_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _store(payload, "procedural")


def autobiographical_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _store(payload, "autobiographical")


def working_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _store(payload, "working")


def memory_genome(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = str(payload.get("user_id") or "")
    entries = _genome().list_entries(user_id) if user_id else []
    return _done({
        "kinds": list(MEMORY_KINDS),
        "count": len(entries),
        "disk_touched": False,
        "user_separated": True,
    })


def memory_time_machine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = str(payload.get("user_id") or "")
    for item in payload.get("entries") or []:
        if isinstance(item, dict):
            _store({**item, "user_id": user_id}, str(item.get("kind") or "episodic"))
    report = _TIME.reconstruct(_genome(), user_id, as_of=str(payload.get("as_of") or ""))
    stamps = [item.get("timestamp") for item in report["items"]]
    return _done({"found": report["found"], "order": stamps, "disk_touched": False, "invented": False})


def memory_contradiction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = str(payload.get("user_id") or "")
    subject = str(payload.get("subject") or "")
    predicate = str(payload.get("predicate") or "")
    if user_id and subject and predicate and payload.get("previous"):
        _store({
            "user_id": user_id,
            "content": str(payload.get("previous")),
            "subject": subject,
            "predicate": predicate,
            "object": str(payload.get("previous")),
        }, "semantic")
    report = _CONTRADICTIONS.assess(
        _genome(),
        user_id,
        subject=subject,
        predicate=predicate,
        obj=str(payload.get("current") or ""),
    )
    body = report.as_dict()
    body["memory_status"] = body.pop("status")
    body["disk_touched"] = False
    return _done(body)


def memory_forgetting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    decision = _FORGETTING.classify(_entry(payload, str(payload.get("kind") or "semantic")))
    return _done({"decision": decision, "deleted": False, "disk_touched": False})


def memory_provenance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    entry = _entry(payload, str(payload.get("kind") or "semantic"))
    chain = _PROVENANCE.explain(entry)
    return _done({"source": chain.source, "memory_id": entry.memory_id, "disk_touched": False})


def _permitted(payload: dict[str, Any]) -> bool:
    return payload.get("authorized") is True


def _refused(reason: str) -> tuple[str, dict[str, Any]]:
    return "BLOCKED", {"reason": reason, "accessed": False, "disk_touched": False, "leaked": False}


def memory_relevance_selector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _permitted(payload):
        return _refused("permission_required")
    user_id = str(payload.get("user_id") or "")
    for item in payload.get("memories") or []:
        if isinstance(item, dict):
            _store({**item, "user_id": user_id}, str(item.get("kind") or "semantic"))
    selected = [entry.content for entry in _genome().relevant(user_id, str(payload.get("task") or ""))]
    return _done({"selected": selected, "disk_touched": False, "leaked": False})


def memory_confidence_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _permitted(payload):
        return _refused("permission_required")
    status, body = _store(payload, str(payload.get("kind") or "semantic"))
    if body.get("stored") is not True:
        return status, body
    saved = _genome().get(str(payload.get("user_id") or ""), str(body["memory_id"]))
    body["confidence"] = None if saved is None else saved.confidence
    body["confidence_is_not_truth"] = True
    return status, body


def memory_expiration_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = memory_forgetting(payload)
    body["expires"] = bool(str(payload.get("expires_at") or "")) and body.get("decision") == "archive"
    return status, body


def memory_correction_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _permitted(payload):
        return "BLOCKED", {"corrected": False, "overwritten": False, "deleted": False, "disk_touched": False, "reason": "permission_required"}
    source = str(payload.get("source") or "").strip()
    if not source:
        return "BLOCKED", {"corrected": False, "overwritten": False, "deleted": False, "disk_touched": False, "reason": "provenance_required"}
    user_id = str(payload.get("user_id") or "")
    subject = str(payload.get("subject") or "")
    predicate = str(payload.get("predicate") or "")
    if user_id and subject and predicate and payload.get("previous"):
        _store({
            "user_id": user_id,
            "content": str(payload.get("previous")),
            "subject": subject,
            "predicate": predicate,
            "object": str(payload.get("previous")),
            "source": source,
        }, "semantic")
    report = _CONTRADICTIONS.assess(
        _genome(),
        user_id,
        subject=subject,
        predicate=predicate,
        obj=str(payload.get("current") or ""),
        explicit_replacement=True,
    )
    if report.existing_memory_id:
        previous = _genome().get(user_id, report.existing_memory_id)
        if previous is not None:
            previous.status = report.status
            _genome().add(user_id, previous)
    if payload.get("current"):
        _store({
            "user_id": user_id,
            "content": str(payload.get("current")),
            "subject": subject,
            "predicate": predicate,
            "object": str(payload.get("current")),
            "source": source,
        }, "semantic")
    body = report.as_dict()
    body["memory_status"] = body.pop("status")
    body["source"] = source
    body["corrected"] = report.resolution == "contextual_replacement_requested"
    body["deleted"] = False
    body["disk_touched"] = False
    return _done(body)


def memory_conflict_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.cognitive_super_core.memory_layer import MemoryGenome

    class _ScratchPort:
        def __init__(self) -> None:
            self.data: dict[str, dict[str, Any]] = {}

        def remember(self, user_id: str, key: str, value: Any) -> None:
            self.data.setdefault(user_id, {})[key] = value

        def recall(self, user_id: str, key: str) -> Any | None:
            return self.data.get(user_id, {}).get(key)

        def all_memories(self, user_id: str) -> dict[str, Any]:
            return dict(self.data.get(user_id, {}))

        def forget_key(self, user_id: str, key: str) -> bool:
            return self.data.get(user_id, {}).pop(key, None) is not None

    scratch = MemoryGenome(_ScratchPort())
    user_id = "memory-conflict"
    conflicts = []
    for item in payload.get("memories") or []:
        if not isinstance(item, dict):
            continue
        subject = str(item.get("subject") or "")
        predicate = str(item.get("predicate") or "")
        current = str(item.get("object") or "")
        if not subject or not predicate:
            continue
        report = _CONTRADICTIONS.assess(scratch, user_id, subject=subject, predicate=predicate, obj=current)
        if report.as_dict()["status"] == "CONFLICTING":
            conflicts.append({"subject": subject, "predicate": predicate, "resolution": report.resolution})
        scratch.add(user_id, _entry({**item, "content": current, "object": current}, "semantic"))
    return _done({"conflicts": conflicts, "detected": bool(conflicts), "overwritten": False, "disk_touched": False})


def task_continuity_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _permitted(payload):
        return "BLOCKED", {"prepared": False, "resumed": False, "executed": False, "disk_touched": False, "reason": "permission_required"}
    user_id = str(payload.get("user_id") or "")
    mission_id = str(payload.get("mission_id") or "")
    state = payload.get("state") if isinstance(payload.get("state"), dict) else None
    if user_id and mission_id and state is not None:
        _genome().save_mission(user_id, mission_id, state)
    loaded = _genome().load_mission(user_id, mission_id) if user_id and mission_id else None
    return _done({"state": loaded or {}, "prepared": loaded is not None, "resumed": False, "executed": False, "disk_touched": False})


def user_memory_permission_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_personal.pole import private_memory_guard

    if not _permitted(payload):
        return _refused("permission_required")
    status, body = private_memory_guard(payload)
    body["permitted"] = True
    body["accessed"] = True
    return status, body


def cross_session_context_builder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_personal.pole import authorized_context_keeper

    if not _permitted(payload):
        return _refused("permission_required")
    allowed_sessions = set(_strings(payload.get("authorized_sessions")))
    built = []
    for item in payload.get("sessions") or []:
        if not isinstance(item, dict) or item.get("session_id") not in allowed_sessions:
            continue
        _status, kept = authorized_context_keeper({"authorized": payload.get("keys"), "context": item.get("context")})
        built.append({"session_id": item["session_id"], "context": kept["context"]})
    return _done({"sessions": built, "disk_touched": False, "leaked": False})


def memory_utility_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _permitted(payload):
        return _refused("permission_required")
    user_id = str(payload.get("user_id") or "")
    for item in payload.get("memories") or []:
        if isinstance(item, dict):
            _store({**item, "user_id": user_id}, "semantic")
    chosen = _genome().relevant(user_id, str(payload.get("task") or ""))
    return _done({
        "utilities": [{"content": entry.content, "utility": entry.importance} for entry in chosen],
        "measured": bool(chosen),
        "learned": False,
        "disk_touched": False,
    })


def memory_integrity_auditor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _permitted(payload):
        return _refused("permission_required")
    missing = []
    users = set()
    for item in payload.get("memories") or []:
        if not isinstance(item, dict):
            continue
        if isinstance(item.get("user_id"), str):
            users.add(item["user_id"])
        for field in ("user_id", "content", "source"):
            if not isinstance(item.get(field), str) or not item.get(field):
                missing.append(field)
    return _done({
        "intact": not missing and len(users) <= 1,
        "missing": missing,
        "disk_touched": False,
        "leaked": False,
    })


def emotion_recognition(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.emotion_syncer(payload)


def mood_estimation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.mood_detector(payload)
    body["certainty"] = False
    body["diagnosis"] = False
    return status, body


def voice_emotion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.prosody_analyzer(payload)
    body["certainty"] = False
    return status, body


def facial_emotion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"camera_used": False, "frames_rendered": False, "diagnosis": False}
    status, body = personal_work.micro_expression(payload)
    body["camera_used"] = False
    body["diagnosis"] = False
    return status, body


def text_emotion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return mood_estimation(payload)


def context_emotion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, mood = mood_estimation(payload)
    calm = mood.get("label") == "negative" or str(payload.get("context") or "") == "busy"
    return _done({"label": mood.get("label", ""), "tone": "calme" if calm else "neutre", "certainty": False, "diagnosis": False})


def empathy_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, mood = mood_estimation(payload)
    prefix = "Je comprends. " if mood.get("label") == "negative" else ""
    return _done({"text": prefix + str(payload.get("text") or ""), "model_used": False, "diagnosis": False})


def humor_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    quip = str(payload.get("quip") or "")
    allowed = str(payload.get("tone") or "") == "joyeux" and bool(quip)
    return _done({"text": quip if allowed else "", "generated": False, "model_used": False})


def emotional_response(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, face = emotion_recognition(payload)
    _status, mood = mood_estimation(payload)
    return _done({"expression": face.get("expression", ""), "label": mood.get("label", ""), "generated": False, "diagnosis": False})


_SITUATIONS = {"travail": "sobre", "accueil": "chaleureux", "alerte": "direct"}
_COMMUNICATION = {"tone", "length", "channel", "suggestions", "automation"}
_ACCESS = {"court": "brief", "gros_texte": "large", "contraste": "high_contrast", "lent": "slow"}


def contextual_emotion_interpreter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, mood = context_emotion(payload)
    playful = str(payload.get("context") or "") in {"blague", "jeu"}
    reading = "ambigu" if playful and mood.get("label") == "negative" else mood.get("label", "")
    return _done({"label": mood.get("label", ""), "reading": reading, "tone": mood.get("tone", ""), "certainty": False, "diagnosis": False})


def emotional_uncertainty_estimator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, mood = mood_estimation(payload)
    cues = _strings(payload.get("cues"))
    if not cues and str(payload.get("text") or "").strip():
        cues = [str(payload.get("text"))]
    uncertainty = 0.3 if len(cues) >= 2 else 0.6
    return _done({"label": mood.get("label", ""), "uncertainty": uncertainty, "certain": False, "diagnosis": False})


def user_communication_preference_learner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    allowed = set(_strings(payload.get("authorized"))) & _COMMUNICATION
    preferences = payload.get("preferences") if isinstance(payload.get("preferences"), dict) else {}
    kept = {key: preferences[key] for key in allowed if key in preferences}
    return _done({"preferences": kept, "learned": False, "applied": False, "disk_touched": False})


def personality_profile_selector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    chosen = _SITUATIONS.get(str(payload.get("situation") or ""), str(payload.get("style") or ""))
    return personality_profile({"style": chosen})


def personality_consistency_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    profile = personality_profile({"style": payload.get("profile")})[1]
    current = personality_profile({"style": payload.get("current")})[1]
    return _done({
        "profile": profile.get("style", ""),
        "current": current.get("style", ""),
        "consistent": bool(profile.get("style")) and profile.get("style") == current.get("style"),
        "changed": False,
        "is_the_person": False,
    })


def tone_adaptation_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = tone(payload)
    original = str(payload.get("text") or "")
    body["fact_kept"] = bool(original) and original in str(body.get("text") or "")
    return status, body


def empathetic_response_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, mood = mood_estimation(payload)
    reply = str(payload.get("reply") or "")
    respectful = bool(reply.strip()) and not any(token in reply.lower() for token in ("idiot", "imbecile", "haine"))
    adapted = "comprends" in reply.lower() if mood.get("label") == "negative" else bool(reply.strip())
    return _done({"respectful": respectful, "adapted": adapted, "accepted": respectful and adapted, "diagnosis": False, "sent": False})


def user_overload_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    cognitive = cognitive_state(payload)[1]
    fatigue = fatigue_state(payload)[1]
    stress = stress_state(payload)[1]
    overload = cognitive.get("available") is False or fatigue.get("noted") is True or stress.get("noted") is True
    return _state({"overload": overload, "medical_advice": False, "sensor_read": False})


def accessibility_communication_adapter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    presentation = _ACCESS.get(str(payload.get("need") or ""), "")
    shown = text.strip() if presentation == "brief" else text
    return _done({"text": shown, "presentation": presentation, "fact_kept": bool(text) and text.strip() in shown, "applied": False})


def user_control_preference_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    preferences = payload.get("preferences") if isinstance(payload.get("preferences"), dict) else {}
    status, body = preference_engine(payload)
    allowed = body.get("allowed") is True
    body["suggestions_offered"] = allowed and preferences.get("suggestions") is not False
    body["automated"] = False
    body["executed"] = False
    return status, body


def emotional_regulation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "")
    _status, mood = mood_estimation(payload)
    calm = tone in {"colere", "stress"} or mood.get("label") == "negative"
    return _done({"tone": "calme" if calm else tone or "neutre", "audio_written": False, "diagnosis": False})


def _state(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body["certainty"] = False
    body["diagnosis"] = False
    return _done(body)


def cognitive_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    load = payload.get("load")
    available = _number(load) and float(load) < 0.7
    return _state({"available": available, "sensor_read": False})


def emotional_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, mood = mood_estimation(payload)
    return _state({"label": mood.get("label", ""), "sensor_read": False})


def attention_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    score = payload.get("score")
    return _state({"attentive": _number(score) and float(score) >= 0.5, "sensor_read": False})


def fatigue_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    noted = bool(set(_strings(payload.get("markers"))) & _FATIGUE)
    return _state({"noted": noted, "medical_advice": False, "sensor_read": False})


def stress_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    return _state({"noted": any(token in text for token in _STRESS), "medical_advice": False, "sensor_read": False})


def engagement_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    score = payload.get("score")
    return _state({"engaged": _number(score) and float(score) >= 0.5, "sensor_read": False})


def social_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.activity_sensor(payload)
    body["certainty"] = False
    body["diagnosis"] = False
    return status, body


def voice_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return voice_emotion(payload)


def visual_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"camera_used": False, "diagnosis": False, "certainty": False}
    status, body = personal_work.dynamic_lighting(payload)
    body["camera_used"] = False
    body["diagnosis"] = False
    body["certainty"] = False
    return status, body


def unified_human_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    parts = payload.get("parts") if isinstance(payload.get("parts"), dict) else {}
    kept = {key: value for key, value in parts.items() if isinstance(key, str)}
    return _state({"parts": kept, "count": len(kept), "is_inner_state": False, "sensor_read": False})


def _consent(payload: dict[str, Any]) -> bool:
    return payload.get("authorized") is True


def _vital_block() -> tuple[str, dict[str, Any]]:
    return "BLOCKED", {"measured": False, "diagnosis": False, "medical_advice": False, "camera_used": False}


def rppg(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    frames = payload.get("frames") if isinstance(payload.get("frames"), list) else []
    return _done({"frames": len(frames), "estimated": False, "measured": False, "camera_used": False, "diagnosis": False})


def heart_rate_estimator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    bpm = payload.get("bpm")
    accepted = _number(bpm) and 30 <= float(bpm) <= 220
    return _done({"bpm": float(bpm) if accepted else None, "accepted": accepted, "estimated": False, "measured": False, "diagnosis": False, "medical_advice": False})


def respiration_estimator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    rate = payload.get("rate")
    accepted = _number(rate) and 4 <= float(rate) <= 40
    return _done({"rate": float(rate) if accepted else None, "accepted": accepted, "estimated": False, "measured": False, "diagnosis": False, "medical_advice": False})


def signal_quality(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    quality = payload.get("quality")
    usable = _number(quality) and float(quality) >= 0.5
    return _done({"usable": usable, "measured": False, "diagnosis": False})


def motion_compensation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    motion = payload.get("motion")
    usable = _number(motion) and float(motion) <= 0.5
    return _done({"usable": usable, "compensated": False, "measured": False, "diagnosis": False})


def face_region_tracking(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    region = payload.get("region") if isinstance(payload.get("region"), list) else []
    return _done({"region": region, "tracked": False, "camera_used": False, "diagnosis": False})


def temporal_signal_fusion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    values = [float(item) for item in payload.get("values") or [] if _number(item)]
    mean = sum(values) / len(values) if values else None
    return _done({"mean": mean, "measured": False, "diagnosis": False, "medical_advice": False})


def wellness_trend(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    values = [float(item) for item in payload.get("values") or [] if _number(item)]
    direction = ""
    if len(values) >= 2:
        direction = "up" if values[-1] > values[0] else "down" if values[-1] < values[0] else "flat"
    return _done({"direction": direction, "medical_advice": False, "measured": False, "diagnosis": False})


def confidence_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _vital_block()
    quality = payload.get("quality")
    confidence = float(quality) if _number(quality) and 0 <= float(quality) <= 1 else None
    return _done({"confidence": confidence, "confidence_is_not_truth": True, "diagnosis": False})


def consent_controller(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"recorded": False, "disk_touched": False, "analysis_started": False}
    return _done({"recorded": True, "disk_touched": False, "analysis_started": False})


def wake_word(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.wake_word(payload)


def vad(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = [float(item) for item in payload.get("samples") or [] if _number(item)]
    return _done({"speech": any(abs(item) > 0 for item in samples), "listening": False, "audio_written": False})


def stt(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.speech_to_text(payload)


def phonetic_decoder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.phonetic_decoder(payload)


def acoustic_cleaner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.acoustic_cleaner(payload)


def intent_extraction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.intent_extractor(payload)


def spoken_command_splitter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("omniscient_vocal", "multi_command_splitter", payload)


def voice_interrupt(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("omniscient_vocal", "interrupt_handler", payload)


def streaming_audio(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.streaming_wave_formatter(payload)


def voice_latency_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.voice_latency(payload)


def voice_enrollment(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = _personal("voice_synthesizer", "authorized_voice_identity", payload)
    voice_id = str(body.get("voice_id") or "")
    user_id = str(payload.get("user_id") or "")
    if body.get("allowed") and voice_id and user_id:
        _VOICES[user_id] = voice_id
    body["samples_retained"] = False
    body["audio_written"] = False
    return status, body


def speaker_recognition(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = str(payload.get("user_id") or "")
    voice_id = str(payload.get("voice_id") or "")
    return _done({
        "matched": bool(voice_id) and _VOICES.get(user_id) == voice_id,
        "biometric": False,
        "samples_retained": False,
        "audio_read": False,
    })


def voice_clone(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("voice_synthesizer", "voice_permission_check", payload)


def pitch_control(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.pitch_matcher(payload)


def prosody(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.speed_controller(payload)


def breathing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.breathing_simulator(payload)


def emotion_voice(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("voice_synthesizer", "emotional_nuance", payload)


def multilingual_voice(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("voice_synthesizer", "voice_language", payload)


def voice_security(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.voice_storage_encrypter(payload)


def voice_provenance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({
        "source": str(payload.get("source") or "caller"),
        "authorized": payload.get("authorized") is True,
        "audio_written": False,
        "samples_retained": False,
    })


def language_detection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("universal_translation", "language_identifier", payload)


def translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("universal_translation", "text_translator", payload)


def idiom_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.idiom_translator(payload)


def slang_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.slang_decoder(payload)


def dialect_adaptation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.dialect_matcher(payload)


def voice_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("universal_translation", "voice_message_translator", payload)


def subtitle_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.subtitle_injector(payload)


def screen_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.text_overlay_painter(payload)
    body["screen_read"] = False
    return status, body


def offline_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.offline_model_loader(payload)


def live_translation_coordinator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.latency_compandor(payload)
    body["live_started"] = False
    return status, body


def notification_priority(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("cognitive_alerts", "notification_organizer", payload)


def notification_context(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("cognitive_alerts", "alert_adapter", payload)


def notification_summary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("cognitive_alerts", "important_summarizer", payload)


def notification_bundling(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {}
    for item in payload.get("items") or []:
        if not isinstance(item, dict):
            continue
        topic = str(item.get("topic") or "general")
        groups.setdefault(topic, []).append(str(item.get("title") or ""))
    return _done({"groups": groups, "delivered": False})


def notification_urgency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("cognitive_alerts", "urgency_spotter", payload)


def activity_awareness(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.activity_sensor(payload)
    body["defer"] = body.get("state") == "busy"
    body["sent"] = False
    return status, body


def focus_filtering(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal("cognitive_alerts", "distraction_filter", payload)


def voice_reading(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"spoken": False, "audio_written": False}
    status, body = personal_work.audio_reader(payload)
    body["spoken"] = False
    return status, body


def cross_device_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.read_status_sync(payload)


def notification_learning(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.feedback_learner(payload)


def grammar(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return funet_work.grammar_structurer(payload)


def spelling(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.slang_decoder(payload)


def punctuation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return funet_work.punctuation_auto_placer(payload)


def rewrite(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return grammar(payload)


def style(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, body = funet_work.tone_variants(payload)
    chosen = body["variants"].get(str(payload.get("style") or ""), "")
    return _done({"text": chosen, "model_used": False, "rewritten": False})


def tone(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, body = funet_work.tone_variants(payload)
    chosen = body["variants"].get(str(payload.get("tone") or ""), "")
    return _done({"text": chosen, "model_used": False, "audio_written": False})


def writing_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return translation(payload)


def continue_writing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    base = str(payload.get("text") or "").strip()
    ending = str(payload.get("ending") or "").strip()
    if not ending:
        return _done({"text": base, "continued": False, "invented": False, "model_used": False})
    return _done({"text": f"{base} {ending}".strip(), "continued": True, "invented": False, "model_used": False})


def personal_vocabulary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return vocabulary_profile(payload)


def writing_typing_monitor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"observed": False, "other_apps_read": False, "applied": False, "keyboard_connected": False, "reason": "permission_required"}
    text = str(payload.get("text") or "")
    surface = str(payload.get("surface") or "")
    known = surface in {"phone", "desktop", "funet"}
    return _done({
        "observed": True,
        "partial": text,
        "surface": surface if known else "",
        "keyboard_connected": False,
        "other_apps_read": False,
        "applied": False,
        "model_used": False,
    })


def writing_typing_errors(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    kept = {item.lower() for item in _strings(payload.get("keep"))}
    flagged: list[str] = []
    if "  " in text:
        flagged.append("espace")
    for word in text.split():
        token = word.strip(".,!?;:")
        if not token or token.lower() in kept:
            continue
        letters = token.lower()
        repeated = any(letters[index] == letters[index + 1] == letters[index + 2] and letters[index].isalpha() for index in range(max(0, len(letters) - 2)))
        if repeated:
            flagged.append(token)
    return _done({"flagged": flagged, "applied": False, "respected": True, "model_used": False})


def writing_context_correction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    kept = {item.lower() for item in _strings(payload.get("keep"))}
    glossary = payload.get("corrections") if isinstance(payload.get("corrections"), dict) else {}
    suggestions = []
    for source, target in glossary.items():
        if isinstance(source, str) and isinstance(target, str) and source.lower() in text.lower() and source.lower() not in kept:
            suggestions.append({"from": source, "to": target})
    applied = payload.get("confirmed") is True and bool(suggestions)
    corrected = text
    if applied:
        for item in suggestions:
            corrected = corrected.replace(item["from"], item["to"])
    return _done({
        "text": corrected,
        "suggestions": suggestions,
        "applied": applied,
        "respected": not applied or all(item["from"].lower() not in kept for item in suggestions),
        "model_used": False,
    })


def writing_sentence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    informal = str(payload.get("style") or "") == "informel"
    return _done({
        "text": text,
        "suggestion": "" if informal or not text.strip() else text.strip().capitalize(),
        "changed": False,
        "respected": True,
        "applied": False,
        "model_used": False,
    })


def writing_keyboard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"accepted": False, "other_apps_read": False, "applied": False, "reason": "permission_required"}
    surface = str(payload.get("surface") or "")
    family = {"phone": "phone", "android": "phone", "ios": "phone", "desktop": "desktop", "windows": "desktop", "funet": "funet"}.get(surface, "")
    if not family:
        return "BLOCKED", {"accepted": False, "other_apps_read": False, "applied": False, "reason": "unsupported_surface"}
    return _done({"accepted": True, "surface": family, "other_apps_read": False, "applied": False, "keyboard_connected": False, "model_used": False})


def writing_latency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    seen: set[str] = set()
    kept: list[str] = []
    for item in _strings(payload.get("partials")):
        if item not in seen:
            seen.add(item)
            kept.append(item)
    before = payload.get("before_ms")
    after = payload.get("after_ms")
    ratio = None
    if isinstance(before, (int, float)) and not isinstance(before, bool) and isinstance(after, (int, float)) and not isinstance(after, bool) and float(after) > 0:
        ratio = float(before) / float(after)
    return _done({
        "partials": kept,
        "repeated": len(_strings(payload.get("partials"))) - len(kept),
        "ratio": ratio,
        "speed_claimed": False,
        "measured": False,
        "applied": False,
        "model_used": False,
    })


def ghost_writing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    produced = GhostwriterAgent().handle(
        AgentTask(agent_id="omni_ghostwriter", objective=text or "Brouillon.", context={"mode": "suggestion"})
    )
    draft = produced["result"]
    return _done({"draft": draft["draft"], "sent": draft["sent"], "writing_copilot": draft["writing_copilot"]})


HANDLERS: dict[str, Handler] = {
    "habit_intelligence": habit_intelligence,
    "interest_intelligence": interest_intelligence,
    "social_circle": social_circle,
    "vocabulary_profile": vocabulary_profile,
    "personality_profile": personality_profile,
    "lifestyle_context": lifestyle_context,
    "preference_engine": preference_engine,
    "routine_engine": routine_engine,
    "personal_pattern_detector": personal_pattern_detector,
    "digital_twin": digital_twin,
    "user_communication_preference_learner": user_communication_preference_learner,
    "personality_profile_selector": personality_profile_selector,
    "personality_consistency_guard": personality_consistency_guard,
    "user_control_preference_manager": user_control_preference_manager,
    "episodic_memory": episodic_memory,
    "semantic_memory": semantic_memory,
    "procedural_memory": procedural_memory,
    "autobiographical_memory": autobiographical_memory,
    "working_memory": working_memory,
    "memory_genome": memory_genome,
    "memory_time_machine": memory_time_machine,
    "memory_contradiction": memory_contradiction,
    "memory_forgetting": memory_forgetting,
    "memory_provenance": memory_provenance,
    "memory_relevance_selector": memory_relevance_selector,
    "memory_confidence_tracker": memory_confidence_tracker,
    "memory_expiration_manager": memory_expiration_manager,
    "memory_correction_manager": memory_correction_manager,
    "memory_conflict_analyzer": memory_conflict_analyzer,
    "task_continuity_manager": task_continuity_manager,
    "user_memory_permission_guard": user_memory_permission_guard,
    "cross_session_context_builder": cross_session_context_builder,
    "memory_utility_evaluator": memory_utility_evaluator,
    "memory_integrity_auditor": memory_integrity_auditor,
    "emotion_recognition": emotion_recognition,
    "mood_estimation": mood_estimation,
    "voice_emotion": voice_emotion,
    "facial_emotion": facial_emotion,
    "text_emotion": text_emotion,
    "context_emotion": context_emotion,
    "empathy_engine": empathy_engine,
    "humor_engine": humor_engine,
    "emotional_response": emotional_response,
    "emotional_regulation": emotional_regulation,
    "contextual_emotion_interpreter": contextual_emotion_interpreter,
    "emotional_uncertainty_estimator": emotional_uncertainty_estimator,
    "empathetic_response_evaluator": empathetic_response_evaluator,
    "cognitive_state": cognitive_state,
    "emotional_state": emotional_state,
    "attention_state": attention_state,
    "fatigue_state": fatigue_state,
    "stress_state": stress_state,
    "engagement_state": engagement_state,
    "social_state": social_state,
    "voice_state": voice_state,
    "visual_state": visual_state,
    "unified_human_state": unified_human_state,
    "user_overload_detector": user_overload_detector,
    "rppg": rppg,
    "heart_rate_estimator": heart_rate_estimator,
    "respiration_estimator": respiration_estimator,
    "signal_quality": signal_quality,
    "motion_compensation": motion_compensation,
    "face_region_tracking": face_region_tracking,
    "temporal_signal_fusion": temporal_signal_fusion,
    "wellness_trend": wellness_trend,
    "confidence_engine": confidence_engine,
    "consent_controller": consent_controller,
    "wake_word": wake_word,
    "vad": vad,
    "stt": stt,
    "phonetic_decoder": phonetic_decoder,
    "acoustic_cleaner": acoustic_cleaner,
    "intent_extraction": intent_extraction,
    "spoken_command_splitter": spoken_command_splitter,
    "voice_interrupt": voice_interrupt,
    "streaming_audio": streaming_audio,
    "voice_latency_optimizer": voice_latency_optimizer,
    "voice_enrollment": voice_enrollment,
    "speaker_recognition": speaker_recognition,
    "voice_clone": voice_clone,
    "pitch_control": pitch_control,
    "prosody": prosody,
    "breathing": breathing,
    "emotion_voice": emotion_voice,
    "multilingual_voice": multilingual_voice,
    "voice_security": voice_security,
    "voice_provenance": voice_provenance,
    "language_detection": language_detection,
    "translation": translation,
    "idiom_translation": idiom_translation,
    "slang_translation": slang_translation,
    "dialect_adaptation": dialect_adaptation,
    "voice_translation": voice_translation,
    "subtitle_translation": subtitle_translation,
    "screen_translation": screen_translation,
    "offline_translation": offline_translation,
    "live_translation_coordinator": live_translation_coordinator,
    "notification_priority": notification_priority,
    "notification_context": notification_context,
    "notification_summary": notification_summary,
    "notification_bundling": notification_bundling,
    "notification_urgency": notification_urgency,
    "activity_awareness": activity_awareness,
    "focus_filtering": focus_filtering,
    "voice_reading": voice_reading,
    "cross_device_sync": cross_device_sync,
    "notification_learning": notification_learning,
    "grammar": grammar,
    "spelling": spelling,
    "punctuation": punctuation,
    "rewrite": rewrite,
    "style": style,
    "tone": tone,
    "writing_translation": writing_translation,
    "continue_writing": continue_writing,
    "personal_vocabulary": personal_vocabulary,
    "ghost_writing": ghost_writing,
    "tone_adaptation_engine": tone_adaptation_engine,
    "accessibility_communication_adapter": accessibility_communication_adapter,
    "writing_typing_monitor": writing_typing_monitor,
    "writing_typing_errors": writing_typing_errors,
    "writing_context_correction": writing_context_correction,
    "writing_sentence": writing_sentence,
    "writing_keyboard": writing_keyboard,
    "writing_latency": writing_latency,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("pia_shadow", "OMNI Personal Shadow", (
        "habit_intelligence", "interest_intelligence", "social_circle", "vocabulary_profile",
        "personality_profile", "lifestyle_context", "preference_engine", "routine_engine",
        "personal_pattern_detector", "digital_twin",
        "user_communication_preference_learner", "personality_profile_selector",
        "personality_consistency_guard", "user_control_preference_manager",
    )),
    ("pia_memory", "OMNI Memory", (
        "episodic_memory", "semantic_memory", "procedural_memory", "autobiographical_memory",
        "working_memory", "memory_genome", "memory_time_machine", "memory_contradiction",
        "memory_forgetting", "memory_provenance", "memory_relevance_selector",
        "memory_confidence_tracker", "memory_expiration_manager", "memory_correction_manager",
        "memory_conflict_analyzer", "task_continuity_manager", "user_memory_permission_guard",
        "cross_session_context_builder", "memory_utility_evaluator", "memory_integrity_auditor",
    )),
    ("pia_emotion", "OMNI Emotion", (
        "emotion_recognition", "mood_estimation", "voice_emotion", "facial_emotion", "text_emotion",
        "context_emotion", "empathy_engine", "humor_engine", "emotional_response", "emotional_regulation",
        "contextual_emotion_interpreter", "emotional_uncertainty_estimator", "empathetic_response_evaluator",
    )),
    ("pia_human", "OMNI Human State", (
        "cognitive_state", "emotional_state", "attention_state", "fatigue_state", "stress_state",
        "engagement_state", "social_state", "voice_state", "visual_state", "unified_human_state",
        "user_overload_detector",
    )),
    ("pia_vital", "OMNI Vital Signals", (
        "rppg", "heart_rate_estimator", "respiration_estimator", "signal_quality", "motion_compensation",
        "face_region_tracking", "temporal_signal_fusion", "wellness_trend", "confidence_engine", "consent_controller",
    )),
    ("pia_voice", "OMNI Voice Core", (
        "wake_word", "vad", "stt", "phonetic_decoder", "acoustic_cleaner", "intent_extraction",
        "spoken_command_splitter", "voice_interrupt", "streaming_audio", "voice_latency_optimizer",
    )),
    ("pia_voice_identity", "OMNI Voice Identity", (
        "voice_enrollment", "speaker_recognition", "voice_clone", "pitch_control", "prosody",
        "breathing", "emotion_voice", "multilingual_voice", "voice_security", "voice_provenance",
    )),
    ("pia_translator", "OMNI Translator", (
        "language_detection", "translation", "idiom_translation", "slang_translation", "dialect_adaptation",
        "voice_translation", "subtitle_translation", "screen_translation", "offline_translation", "live_translation_coordinator",
    )),
    ("pia_notifications", "OMNI Notification Intelligence", (
        "notification_priority", "notification_context", "notification_summary", "notification_bundling",
        "notification_urgency", "activity_awareness", "focus_filtering", "voice_reading",
        "cross_device_sync", "notification_learning",
    )),
    ("pia_writing", "OMNI Writing", (
        "grammar", "spelling", "punctuation", "rewrite", "style", "tone",
        "writing_translation", "continue_writing", "personal_vocabulary", "ghost_writing",
        "tone_adaptation_engine", "accessibility_communication_adapter",
        "writing_typing_monitor", "writing_typing_errors", "writing_context_correction",
        "writing_sentence", "writing_keyboard", "writing_latency",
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
