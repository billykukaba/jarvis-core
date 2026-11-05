"""Memory genome, provenance, contradiction, time, and retention.

Storage is delegated to the existing MemoryEngine. This module does not
open a second memory database.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from threading import RLock
from typing import Any, Protocol

from app.cognitive_super_core.contracts import (
    MemoryStatus,
    clamp_confidence,
    new_id,
    utc_now,
)

INDEX_KEY = "cognitive_super_core.genome_index"
ENTRY_PREFIX = "cognitive_super_core.genome."
MISSION_PREFIX = "cognitive_super_core.mission."

MEMORY_KINDS = (
    "working",
    "short_term",
    "episodic",
    "semantic",
    "autobiographical",
    "procedural",
    "social",
    "mission",
    "project",
    "temporal",
)


class MemoryPort(Protocol):
    def remember(self, user_id: str, key: str, value: Any) -> None: ...

    def recall(self, user_id: str, key: str) -> Any | None: ...

    def all_memories(self, user_id: str) -> dict[str, Any]: ...

    def forget_key(self, user_id: str, key: str) -> bool: ...


@dataclass
class MemoryEntry:
    memory_id: str
    kind: str
    content: str
    source: str
    timestamp: str
    importance: float
    context: str
    relations: list[str]
    confidence: float
    provenance_id: str
    status: str
    subject: str = ""
    predicate: str = ""
    obj: str = ""
    expires_at: str = ""
    last_used_at: str = ""
    sensitive: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "memory_id": self.memory_id,
            "kind": self.kind,
            "content": self.content,
            "source": self.source,
            "timestamp": self.timestamp,
            "importance": self.importance,
            "context": self.context,
            "relations": list(self.relations),
            "confidence": self.confidence,
            "provenance_id": self.provenance_id,
            "status": self.status,
            "subject": self.subject,
            "predicate": self.predicate,
            "object": self.obj,
            "expires_at": self.expires_at,
            "last_used_at": self.last_used_at,
            "sensitive": self.sensitive,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MemoryEntry":
        return cls(
            memory_id=str(data["memory_id"]),
            kind=str(data.get("kind") or "semantic"),
            content=str(data.get("content") or ""),
            source=str(data.get("source") or "unknown"),
            timestamp=str(data.get("timestamp") or ""),
            importance=float(data.get("importance") or 0.0),
            context=str(data.get("context") or ""),
            relations=list(data.get("relations") or []),
            confidence=float(data.get("confidence") or 0.0),
            provenance_id=str(data.get("provenance_id") or ""),
            status=str(data.get("status") or MemoryStatus.UNKNOWN.value),
            subject=str(data.get("subject") or ""),
            predicate=str(data.get("predicate") or ""),
            obj=str(data.get("object") or ""),
            expires_at=str(data.get("expires_at") or ""),
            last_used_at=str(data.get("last_used_at") or ""),
            sensitive=bool(data.get("sensitive")),
        )


@dataclass
class ProvenanceChain:
    provenance_id: str
    memory_id: str
    source: str
    extracted_at: str
    transformation: str
    memorized_at: str
    used_by: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "provenance_id": self.provenance_id,
            "memory_id": self.memory_id,
            "chain": [
                "SOURCE",
                "EXTRACTION",
                "TRANSFORMATION",
                "MEMORISATION",
                "UTILISATION",
            ],
            "source": self.source,
            "extracted_at": self.extracted_at,
            "transformation": self.transformation,
            "memorized_at": self.memorized_at,
            "used_by": list(self.used_by),
        }


class MemoryGenome:
    """Unifying index over MemoryEngine records."""

    def __init__(self, port: MemoryPort) -> None:
        self._port = port
        self._lock = RLock()

    def add(self, user_id: str, entry: MemoryEntry) -> MemoryEntry:
        with self._lock:
            if entry.kind not in MEMORY_KINDS:
                entry.kind = "semantic"
            entry.confidence = clamp_confidence(entry.confidence)
            self._port.remember(
                user_id,
                ENTRY_PREFIX + entry.memory_id,
                entry.as_dict(),
            )
            index = self._index(user_id)
            if entry.memory_id not in index:
                index.append(entry.memory_id)
                self._port.remember(user_id, INDEX_KEY, index)
            return entry

    def get(self, user_id: str, memory_id: str) -> MemoryEntry | None:
        with self._lock:
            return self._get(user_id, memory_id)

    def _get(self, user_id: str, memory_id: str) -> MemoryEntry | None:
        raw = self._port.recall(user_id, ENTRY_PREFIX + memory_id)
        if not isinstance(raw, dict):
            return None
        return MemoryEntry.from_dict(raw)

    def list_entries(self, user_id: str) -> list[MemoryEntry]:
        with self._lock:
            return self._list(user_id)

    def _list(self, user_id: str) -> list[MemoryEntry]:
        entries: list[MemoryEntry] = []
        for memory_id in self._index(user_id):
            entry = self._get(user_id, memory_id)
            if entry is not None:
                entries.append(entry)
        return entries

    def forget_entry(self, user_id: str, memory_id: str) -> bool:
        with self._lock:
            index = [item for item in self._index(user_id) if item != memory_id]
            self._port.remember(user_id, INDEX_KEY, index)
            return self._drop(user_id, ENTRY_PREFIX + memory_id)

    def forget_user(self, user_id: str) -> int:
        with self._lock:
            removed = 0
            for key in list(self._port.all_memories(user_id)):
                if key == INDEX_KEY or key.startswith(ENTRY_PREFIX) or key.startswith(MISSION_PREFIX):
                    if self._drop(user_id, key):
                        removed += 1
            return removed

    def relevant(self, user_id: str, text: str, limit: int = 5) -> list[MemoryEntry]:
        with self._lock:
            return self._relevant(user_id, text, limit)

    def _relevant(self, user_id: str, text: str, limit: int) -> list[MemoryEntry]:
        tokens = _tokens(text)
        ranked: list[tuple[float, MemoryEntry]] = []
        for entry in self._list(user_id):
            if entry.sensitive:
                continue
            overlap = len(tokens & _tokens(entry.content + " " + entry.subject))
            if overlap <= 0 and entry.predicate != "prefers":
                continue
            score = overlap + entry.importance
            ranked.append((score, entry))
        ranked.sort(key=lambda item: item[0], reverse=True)
        chosen = [entry for _, entry in ranked[:limit]]
        for entry in chosen:
            entry.last_used_at = utc_now()
            self._port.remember(
                user_id,
                ENTRY_PREFIX + entry.memory_id,
                entry.as_dict(),
            )
        return chosen

    def find_by_claim(
        self,
        user_id: str,
        subject: str,
        predicate: str,
    ) -> list[MemoryEntry]:
        subject_key = subject.strip().lower()
        predicate_key = predicate.strip().lower()
        with self._lock:
            return [
                entry
                for entry in self._list(user_id)
                if entry.subject.strip().lower() == subject_key
                and entry.predicate.strip().lower() == predicate_key
            ]

    def _drop(self, user_id: str, key: str) -> bool:
        forget = getattr(self._port, "forget_key", None)
        if not callable(forget):
            return False
        return bool(forget(user_id, key))

    def save_mission(self, user_id: str, mission_id: str, payload: dict[str, Any]) -> None:
        with self._lock:
            self._port.remember(user_id, MISSION_PREFIX + mission_id, payload)

    def load_mission(self, user_id: str, mission_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self._load_mission(user_id, mission_id)

    def _load_mission(self, user_id: str, mission_id: str) -> dict[str, Any] | None:
        raw = self._port.recall(user_id, MISSION_PREFIX + mission_id)
        if isinstance(raw, dict):
            return raw
        return None

    def _index(self, user_id: str) -> list[str]:
        raw = self._port.recall(user_id, INDEX_KEY)
        if isinstance(raw, list):
            return [str(item) for item in raw]
        return []


class ProvenanceGraph:
    def explain(self, entry: MemoryEntry, used_by: list[str] | None = None) -> ProvenanceChain:
        return ProvenanceChain(
            provenance_id=entry.provenance_id or new_id("prov"),
            memory_id=entry.memory_id,
            source=entry.source,
            extracted_at=entry.timestamp,
            transformation="structured_memory_genome",
            memorized_at=entry.timestamp,
            used_by=list(used_by or []),
        )


@dataclass
class ContradictionReport:
    status: str
    existing_memory_id: str
    resolution: str
    explanation: str
    overwritten: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "existing_memory_id": self.existing_memory_id,
            "resolution": self.resolution,
            "explanation": self.explanation,
            "overwritten": self.overwritten,
        }


class ContradictionEngine:
    """Detect conflicts. Never silently replaces a stored memory."""

    def assess(
        self,
        genome: MemoryGenome,
        user_id: str,
        *,
        subject: str,
        predicate: str,
        obj: str,
        explicit_replacement: bool = False,
    ) -> ContradictionReport:
        existing = genome.find_by_claim(user_id, subject, predicate)
        if not existing:
            return ContradictionReport(
                status=MemoryStatus.POSSIBLE.value,
                existing_memory_id="",
                resolution="record_as_possible",
                explanation="Aucune mémoire antérieure sur ce sujet.",
            )
        current = existing[-1]
        if current.obj.strip().lower() == obj.strip().lower():
            return ContradictionReport(
                status=MemoryStatus.CONFIRMED.value,
                existing_memory_id=current.memory_id,
                resolution="compatible",
                explanation="La nouvelle information confirme la mémoire existante.",
            )
        if explicit_replacement:
            return ContradictionReport(
                status=MemoryStatus.OUTDATED.value,
                existing_memory_id=current.memory_id,
                resolution="contextual_replacement_requested",
                explanation=(
                    "Un remplacement explicite est demandé. "
                    "L'ancienne mémoire est marquée obsolète, pas effacée."
                ),
            )
        return ContradictionReport(
            status=MemoryStatus.CONFLICTING.value,
            existing_memory_id=current.memory_id,
            resolution="needs_clarification",
            explanation=(
                f"Mémoire existante « {current.obj} » et nouvelle information "
                f"« {obj} » diffèrent. Aucun écrasement."
            ),
        )


class TimeMachine:
    def reconstruct(
        self,
        genome: MemoryGenome,
        user_id: str,
        *,
        as_of: str = "",
        subject: str = "",
    ) -> dict[str, Any]:
        entries = genome.list_entries(user_id)
        if subject:
            key = subject.strip().lower()
            entries = [entry for entry in entries if key in entry.subject.lower() or key in entry.content.lower()]
        if as_of:
            entries = [entry for entry in entries if entry.timestamp and entry.timestamp <= as_of]
        entries.sort(key=lambda entry: entry.timestamp)
        if not entries:
            return {
                "found": False,
                "as_of": as_of,
                "items": [],
                "note": "Aucun historique enregistré pour cette demande.",
            }
        return {
            "found": True,
            "as_of": as_of,
            "items": [entry.as_dict() for entry in entries],
            "note": "Reconstruction limitée aux souvenirs réellement enregistrés.",
        }

    def compare_preferences(
        self,
        genome: MemoryGenome,
        user_id: str,
        *,
        early: str,
        later: str,
    ) -> dict[str, Any]:
        prefs = [
            entry
            for entry in genome.list_entries(user_id)
            if entry.predicate == "prefers"
        ]
        before = [entry.as_dict() for entry in prefs if entry.timestamp and entry.timestamp <= early]
        after = [entry.as_dict() for entry in prefs if entry.timestamp and early < entry.timestamp <= later]
        before_values = [item["object"] for item in before]
        after_values = [item["object"] for item in after]
        return {
            "early": before,
            "later": after,
            "changed": before_values != after_values and bool(before or after),
            "invented": False,
        }


class ForgettingPolicy:
    """Classifies retention. Does not delete critical memories."""

    def classify(self, entry: MemoryEntry) -> str:
        if entry.importance >= 0.8 or entry.sensitive or entry.kind == "procedural":
            return "keep"
        if entry.expires_at:
            return "archive"
        if entry.importance < 0.2 and entry.status == MemoryStatus.OUTDATED.value:
            return "review"
        return "keep"


def _tokens(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-zA-ZÀ-ÿ0-9_]{3,}", text.lower())}
