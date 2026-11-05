"""Continuity for the existing cognitive cycle.

Conversation, long-term notes, preferences, and personality settings share the
memory port already given to the cycle. Temporary history is not stored as a
confirmed fact. Forgetting re-reads every layer before reporting success.
"""

from __future__ import annotations

import re
from typing import Any

from app.anti_latency.registry import purge_cached_text
from app.chat.conversation_history import ConversationHistory
from app.cognitive_super_core.contracts import MemoryStatus
from app.cognitive_super_core.memory_layer import MemoryEntry
from app.consciousness.habit_engine import HabitEngine
from app.group_search.registry import clear_search_notes
from app.long_term_memory.long_term_memory_engine import LongTermMemoryEngine
from app.personality.catalog import list_profiles, profile_by_name
from app.personality.registry import speak

_TRACE = "cognitive_super_core.forget_trace"
_PROFILE = "communication_profile"
_ADDRESS = "address"
_LANGUAGE = "language"


def attach(core: Any, memory: Any) -> None:
    core.conversation = ConversationHistory(port=memory)
    core.long_term = LongTermMemoryEngine(port=memory)
    core.habits = HabitEngine(port=memory)


def history_lines(core: Any, user_id: str, supplied: list[str]) -> list[str]:
    if supplied:
        return list(supplied)
    return [item.content for item in core.conversation.get_messages(user_id)]


def preference_lines(core: Any, user_id: str, supplied: list[str]) -> list[str]:
    if supplied:
        return list(supplied)
    return [
        entry.content
        for entry in _confirmed(core, user_id, "prefers")
    ]


def record_turn(core: Any, user_id: str, utterance: str) -> None:
    core.conversation.add_message(user_id, "user", utterance)


def communication(core: Any, user_id: str) -> dict[str, str]:
    profile = _latest(core, user_id, _PROFILE) or list_profiles()[0]["name"]
    address = _latest(core, user_id, _ADDRESS) or "vous"
    language = _latest(core, user_id, _LANGUAGE) or "fr"
    if address not in {"tu", "vous"}:
        address = "vous"
    if profile_by_name(profile) is None:
        profile = list_profiles()[0]["name"]
    return {"profile": profile, "address": address, "language": language}


def save_communication(
    genome: Any,
    user_id: str,
    *,
    profile: str = "",
    address: str = "",
    language: str = "",
) -> dict[str, Any]:
    from app.cognitive_super_core.memory_layer import ContradictionEngine

    return set_communication(
        _CommunicationTarget(genome, ContradictionEngine()),
        user_id,
        profile=profile,
        address=address,
        language=language,
    )


def set_communication(
    core: Any,
    user_id: str,
    *,
    profile: str = "",
    address: str = "",
    language: str = "",
) -> dict[str, Any]:
    stored: dict[str, str] = {}
    if profile:
        if profile_by_name(profile) is None:
            return {"accepted": False, "reason": "unknown_profile", "security_kept": True}
        stored[_PROFILE] = profile
    if address:
        if address not in {"tu", "vous"}:
            return {"accepted": False, "reason": "unknown_address", "security_kept": True}
        stored[_ADDRESS] = address
    if language:
        stored[_LANGUAGE] = language.strip()
    for predicate, value in stored.items():
        _replace(core, user_id, predicate, value)
    current = communication(core, user_id)
    current["accepted"] = True
    current["security_kept"] = True
    return current


def set_preference(core: Any, user_id: str, subject: str, value: str, *, explicit: bool = False) -> dict[str, Any]:
    report = core.contradictions.assess(
        core.genome,
        user_id,
        subject=subject,
        predicate="prefers",
        obj=value,
        explicit_replacement=explicit,
    )
    if report.status == MemoryStatus.CONFLICTING.value and not explicit:
        body = report.as_dict()
        body["changed"] = False
        body["stored"] = False
        return body
    if report.resolution == "contextual_replacement_requested" and report.existing_memory_id:
        previous = core.genome.get(user_id, report.existing_memory_id)
        if previous is not None:
            previous.status = MemoryStatus.OUTDATED.value
            core.genome.add(user_id, previous)
    if report.status != MemoryStatus.CONFIRMED.value:
        core.remember_text(
            user_id,
            f"{subject} prefers {value}",
            subject=subject,
            predicate="prefers",
            obj=value,
            source="user",
            status=MemoryStatus.CONFIRMED.value,
        )
    body = report.as_dict()
    body["changed"] = report.status != MemoryStatus.CONFIRMED.value or explicit
    body["stored"] = True
    return body


def correct_habit(core: Any, user_id: str, activity: str) -> dict[str, Any]:
    normalized = activity.strip().lower()
    core.habits.forget_activity(user_id, normalized)
    for entry in core.genome.list_entries(user_id):
        if entry.predicate == "habit_observed" and entry.obj.strip().lower() == normalized:
            entry.status = MemoryStatus.OUTDATED.value
            core.genome.add(user_id, entry)
    return {
        "activity": normalized,
        "corrected": True,
        "confirmed_preference": False,
        "status": MemoryStatus.OUTDATED.value,
    }


def observe_habit(core: Any, user_id: str, activity: str) -> dict[str, Any]:
    record = core.habits.record_activity(user_id, activity)
    core.remember_text(
        user_id,
        f"Habitude observée : {record.activity}",
        kind="temporal",
        subject=user_id,
        predicate="habit_observed",
        obj=record.activity,
        source="observation",
        importance=0.3,
        confidence=0.4,
        status=MemoryStatus.POSSIBLE.value,
    )
    return {
        "activity": record.activity,
        "count": record.frequency_count,
        "confirmed_preference": False,
        "status": MemoryStatus.POSSIBLE.value,
    }


def personalized_reply(core: Any, user_id: str, utterance: str, *, sensitive_execute: bool) -> dict[str, Any]:
    settings = communication(core, user_id)
    spoken = speak({
        "text": utterance,
        "profile": settings["profile"],
        "address": settings["address"],
        "language": settings["language"],
        "confirmed": sensitive_execute,
    })
    result = dict(spoken["result"])
    result["applied_in_cycle"] = True
    result["authorizes_action"] = False
    result["language"] = settings["language"]
    return {"status": spoken["status"], "result": result}


def model_pack(core: Any, user_id: str, *, share: bool, history: list[str]) -> dict[str, Any]:
    from app.cognitive_super_core.cognition import scrub_text

    private = [entry.content for entry in core.genome.list_entries(user_id) if entry.sensitive]
    preferences = preference_lines(core, user_id, [])
    # Shared Context never carries private memory bodies, even when share=True.
    shared_preferences = [scrub_text(item) for item in preferences] if share else []
    shared_history = [scrub_text(item) for item in history[-5:]] if share else []
    return {
        "models_called": False,
        "weights_updated": False,
        "external_send": False,
        "provider": "local",
        "open_source_only": True,
        "hybrid": "local_then_cloud_when_connected",
        "training_corpus": [],
        "private_memory_bodies": [],
        "private_included": False,
        "private_count": len(private),
        "preferences": shared_preferences,
        "temporary_context": shared_history,
        "shared_context": bool(share),
        "user_id": user_id if not share else "",
        "user_id_shared": False,
    }


def apply_cycle_forget(
    core: Any,
    user_id: str,
    utterance: str,
    *,
    sensitive_execute: bool,
) -> dict[str, Any] | None:
    parsed = _parse_forget(utterance)
    if parsed is None:
        return None
    if parsed["scope"] == "all":
        if not sensitive_execute:
            return {
                "explicit": True,
                "status": "confirmation_required",
                "deleted": False,
                "verified": False,
                "scope": "all",
                "target": "",
                "user_visible": "Effacer toute la mémoire demande une confirmation.",
            }
        report = forget(core, user_id, actor_id=user_id, authorized=True)
        report["explicit"] = True
        report["scope"] = "all"
        report["target"] = ""
        report["user_visible"] = (
            "Toute la mémoire de cet utilisateur a été supprimée."
            if report.get("deleted")
            else "La suppression complète n'a pas pu être vérifiée."
        )
        return report
    target = str(parsed["target"])
    if len(target) < 3:
        return {
            "explicit": True,
            "status": "clarification_required",
            "deleted": False,
            "verified": False,
            "scope": "one",
            "target": "",
            "user_visible": "Précisez le souvenir à effacer.",
        }
    matches = _matching_entries(core, user_id, target)
    if len(matches) > 1:
        return {
            "explicit": True,
            "status": "clarification_required",
            "deleted": False,
            "verified": False,
            "scope": "one",
            "target": target,
            "candidates": [entry.memory_id for entry in matches],
            "user_visible": "Plusieurs souvenirs correspondent. Précisez lequel.",
        }
    if len(matches) == 1:
        report = forget(
            core,
            user_id,
            actor_id=user_id,
            authorized=True,
            memory_id=matches[0].memory_id,
            content=target,
        )
    else:
        located = _target_outside_genome(core, user_id, target, utterance)
        if not located:
            _drop_request(core, user_id, utterance)
            return {
                "explicit": True,
                "status": "not_found",
                "deleted": False,
                "verified": False,
                "scope": "one",
                "target": target,
                "user_visible": "Je ne trouve pas ce souvenir.",
            }
        report = forget(
            core,
            user_id,
            actor_id=user_id,
            authorized=True,
            content=target,
        )
    report["explicit"] = True
    report["scope"] = "one"
    report["target"] = target
    if report.get("deleted"):
        report["user_visible"] = "L'information demandée a été supprimée."
    elif report.get("status") == "blocked":
        report["user_visible"] = "La suppression n'est pas autorisée."
    else:
        report["user_visible"] = "La suppression n'a pas pu être vérifiée."
    return report


def forget(
    core: Any,
    user_id: str,
    *,
    actor_id: str,
    authorized: bool,
    memory_id: str = "",
    content: str = "",
) -> dict[str, Any]:
    if not user_id or actor_id != user_id or not authorized:
        return {
            "status": "blocked",
            "deleted": False,
            "verified": False,
            "reason": "permission_required",
            "content_retained": True,
        }
    needles: list[str] = []
    if content:
        needles.append(content)
    if memory_id:
        entry = core.genome.get(user_id, memory_id)
        if entry is not None and entry.content and entry.content not in needles:
            needles.insert(0, entry.content)
        core.genome.forget_entry(user_id, memory_id)
    elif not content:
        core.genome.forget_user(user_id)
        core.conversation.forget_user(user_id)
        core.long_term.forget_user(user_id)
    for needle in needles:
        core.conversation.forget_content(user_id, needle)
        core.long_term.forget_content(user_id, needle)
    target = needles[0] if needles else ""
    notes = clear_search_notes(user_id, target if needles else "")
    cache = purge_cached_text(user_id, target if needles else "")
    if needles:
        if hasattr(core, "world"):
            for needle in needles:
                core.world.forget_content(user_id, needle)
        if hasattr(core, "habits"):
            for needle in needles:
                core.habits.forget_content(user_id, needle)
        for needle in needles:
            _scrub_content(core, user_id, needle)
    else:
        if hasattr(core, "world"):
            core.world.forget_user(user_id)
        if hasattr(core, "habits"):
            core.habits.forget_user(user_id)
        _wipe_user(core, user_id)
    layers = _reread(core, user_id, target, memory_id, notes, cache)
    if needles and not all(_absent(core, user_id, needle) for needle in needles):
        layers["file"] = {"verified": False}
    verified = all(item["verified"] for item in layers.values())
    present = [name for name, item in layers.items() if not item["verified"]]
    if verified:
        status = "deleted"
    elif present and any(item["verified"] for item in layers.values()):
        status = "partial"
    else:
        status = "impossible"
    if status == "deleted":
        core.genome._port.remember(user_id, _TRACE, {"events": 1, "content_retained": False})
    return {
        "status": status,
        "deleted": status == "deleted",
        "verified": verified,
        "layers": layers,
        "content_retained": not verified,
        "other_user_touched": False,
    }


def _confirmed(core: Any, user_id: str, predicate: str) -> list[MemoryEntry]:
    return [
        entry
        for entry in core.genome.list_entries(user_id)
        if entry.predicate == predicate and entry.status == MemoryStatus.CONFIRMED.value
    ]


def _latest(core: Any, user_id: str, predicate: str) -> str:
    entries = _confirmed(core, user_id, predicate)
    if not entries:
        return ""
    entries.sort(key=lambda entry: entry.timestamp)
    return entries[-1].obj


def _replace(core: Any, user_id: str, predicate: str, value: str) -> None:
    report = core.contradictions.assess(
        core.genome,
        user_id,
        subject="user",
        predicate=predicate,
        obj=value,
        explicit_replacement=True,
    )
    if report.existing_memory_id and report.status != MemoryStatus.CONFIRMED.value:
        previous = core.genome.get(user_id, report.existing_memory_id)
        if previous is not None:
            previous.status = MemoryStatus.OUTDATED.value
            core.genome.add(user_id, previous)
    if report.status == MemoryStatus.CONFIRMED.value:
        return
    core.remember_text(
        user_id,
        value,
        subject="user",
        predicate=predicate,
        obj=value,
        source="user",
        status=MemoryStatus.CONFIRMED.value,
        importance=0.8,
    )


def _reread(
    core: Any,
    user_id: str,
    content: str,
    memory_id: str,
    notes: dict[str, Any],
    cache: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    entries = core.genome.list_entries(user_id)
    genome_hit = any(entry.memory_id == memory_id or (content and entry.content == content) for entry in entries) if memory_id or content else bool(entries)
    if not memory_id and not content:
        genome_hit = bool(entries)
    stored = core.genome._port.all_memories(user_id)
    file_hit = content in str(stored) if content else any(
        not str(key).endswith("forget_trace") and key != _TRACE for key in stored
    )
    history = " ".join(item.content for item in core.conversation.get_messages(user_id))
    history_hit = bool(content and content in history) or (not content and bool(history))
    long_term = str(core.long_term.get_all_memories(user_id))
    long_hit = bool(content and content in long_term) or (not content and long_term not in {"{}", ""})
    return {
        "genome": {"verified": not genome_hit},
        "file": {"verified": not file_hit},
        "conversation": {"verified": not history_hit},
        "long_term": {"verified": not long_hit},
        "search_notes": {"verified": notes.get("verified") is True},
        "cache": {"verified": cache.get("verified") is True},
        "world": {"verified": not _world_hit(core, user_id, content)},
        "habits": {"verified": not _habit_hit(core, user_id, content)},
    }


_SKIPPED_PREDICATES = {"communication_profile", "address", "language"}
_ALL_FORGET = {
    "oublie tout",
    "oublie toute ma mémoire",
    "oublie toute ma memoire",
    "efface toute ma mémoire",
    "efface toute ma memoire",
    "efface tout",
    "oublie toutes mes données",
    "oublie toutes mes donnees",
}
_NEGATED_FORGET = (
    "n'oublie",
    "ne m'oublie",
    "sans oublier",
    "ne pas oublier",
    "n'efface",
    "ne supprime pas",
)
_DISCUSSION = ("comment ", "pourquoi ", "qu'est-ce", "c'est quoi", "explique", "parle-moi", "parle moi")
_FORGET_MARKERS = (
    "oublie que ",
    "oublie le ",
    "oublie la ",
    "oublie mon ",
    "oublie ma ",
    "oublie mes ",
    "oublie ",
    "oublier ",
    "oublies ",
    "oubliez ",
    "efface le souvenir ",
    "efface ce souvenir ",
    "efface de ta mémoire ",
    "efface de ta memoire ",
    "retire de ta mémoire ",
    "retire de ta memoire ",
    "supprime le souvenir ",
    "supprime ce souvenir ",
    "supprime de ta mémoire ",
    "supprime de ta memoire ",
)


def _parse_forget(utterance: str) -> dict[str, str] | None:
    lowered = utterance.casefold().replace("’", "'").strip()
    if any(token in lowered for token in _NEGATED_FORGET):
        return None
    if lowered.startswith(_DISCUSSION) and any(word in lowered for word in ("oubli", "mémoire", "memoire", "souvenir")):
        return None
    explicit = re.search(r"\boublie[rsz]?\b|\boublier\b|\boubliez\b", lowered) is not None
    explicit = explicit or any(marker.strip() in lowered for marker in _FORGET_MARKERS if not marker.startswith("oublie"))
    if not explicit:
        return None
    compact = lowered.strip(" .!?")
    if compact in _ALL_FORGET:
        return {"scope": "all", "target": ""}
    return {"scope": "one", "target": _extract_target(utterance)}


def _extract_target(utterance: str) -> str:
    lowered = utterance.casefold().replace("’", "'")
    for marker in _FORGET_MARKERS:
        index = lowered.find(marker)
        if index >= 0:
            return utterance[index + len(marker):].strip(" .?!\"'")
    return ""


def _matching_entries(core: Any, user_id: str, target: str) -> list[MemoryEntry]:
    needle = target.casefold()
    found: list[MemoryEntry] = []
    for entry in core.genome.list_entries(user_id):
        if entry.predicate in _SKIPPED_PREDICATES:
            continue
        if needle in f"{entry.content} {entry.obj}".casefold():
            found.append(entry)
    return found


def _target_outside_genome(core: Any, user_id: str, target: str, utterance: str) -> bool:
    prior = [
        item.content
        for item in core.conversation.get_messages(user_id)
        if item.content.strip() != utterance.strip()
    ]
    if any(target in item for item in prior):
        return True
    if target in str(core.long_term.get_all_memories(user_id)):
        return True
    return _world_hit(core, user_id, target) or _habit_hit(core, user_id, target)


def _drop_request(core: Any, user_id: str, utterance: str) -> None:
    core.conversation.forget_content(user_id, utterance)
    _scrub_content(core, user_id, utterance)


def _world_hit(core: Any, user_id: str, content: str) -> bool:
    if not hasattr(core, "world"):
        return False
    rows = core.world.snapshot(user_id)
    if not content:
        return bool(rows)
    return any(content in f"{item.subject} {item.predicate} {item.obj} {item.source}" for item in rows)


def _habit_hit(core: Any, user_id: str, content: str) -> bool:
    if not hasattr(core, "habits"):
        return False
    records = core.habits.get_habits(user_id)
    if not content:
        return bool(records)
    needle = content.casefold()
    return any(needle in record.activity or record.activity in needle for record in records)


def _scrub_content(core: Any, user_id: str, content: str) -> None:
    if not content:
        return
    port = core.genome._port
    for key, value in list(port.all_memories(user_id).items()):
        if str(key).endswith("forget_trace") or key == _TRACE:
            continue
        if content not in str(value) and content not in str(key):
            continue
        redacted = _redact(value, content)
        forget = getattr(port, "forget_key", None)
        if content in str(redacted):
            if callable(forget):
                forget(user_id, key)
            continue
        port.remember(user_id, key, redacted)


def _wipe_user(core: Any, user_id: str) -> None:
    port = core.genome._port
    forget = getattr(port, "forget_key", None)
    for key in list(port.all_memories(user_id)):
        if str(key).endswith("forget_trace") or key == _TRACE:
            continue
        if callable(forget):
            forget(user_id, key)


def _redact(value: Any, content: str) -> Any:
    if isinstance(value, str):
        return value.replace(content, "")
    if isinstance(value, list):
        return [_redact(item, content) for item in value]
    if isinstance(value, dict):
        rebuilt: dict[Any, Any] = {}
        for key, item in value.items():
            if isinstance(key, str) and content in key:
                new_key = key.replace(content, "")
                if not new_key:
                    continue
            else:
                new_key = key
            rebuilt[new_key] = _redact(item, content)
        return rebuilt
    return value


class _CommunicationTarget:
    def __init__(self, genome: Any, contradictions: Any) -> None:
        self.genome = genome
        self.contradictions = contradictions

    def remember_text(
        self,
        user_id: str,
        content: str,
        *,
        kind: str = "semantic",
        subject: str = "",
        predicate: str = "",
        obj: str = "",
        source: str = "user",
        importance: float = 0.7,
        confidence: float = 0.8,
        status: str = MemoryStatus.CONFIRMED.value,
    ) -> MemoryEntry:
        from app.cognitive_super_core.contracts import clamp_confidence, new_id, utc_now

        entry = MemoryEntry(
            memory_id=new_id("mem"),
            kind=kind,
            content=content,
            source=source,
            timestamp=utc_now(),
            importance=importance,
            context="",
            relations=[],
            confidence=clamp_confidence(confidence),
            provenance_id=new_id("prov"),
            status=status,
            subject=subject,
            predicate=predicate,
            obj=obj,
        )
        return self.genome.add(user_id, entry)


def _absent(core: Any, user_id: str, needle: str) -> bool:
    if not needle:
        return True
    stored = str(core.genome._port.all_memories(user_id))
    history = " ".join(item.content for item in core.conversation.get_messages(user_id))
    long_term = str(core.long_term.get_all_memories(user_id))
    return (
        needle not in stored
        and needle not in history
        and needle not in long_term
        and not _world_hit(core, user_id, needle)
        and not _habit_hit(core, user_id, needle)
    )
