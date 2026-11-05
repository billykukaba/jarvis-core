"""Ephemeral Fusion session memory — NOT a MemoryEngine.

Holds SESSION / SHARED facts for the active Fusion only.
Long-term persistence goes exclusively through MemoryEngine via FusionMemoryAgent.
"""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any

from app.fusion_action.privacy import FusionVisibility, filter_visible


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class SessionFact:
    fact_id: str
    kind: str  # decision | task | question | event | subject | note
    text: str
    visibility: str = FusionVisibility.SESSION.value
    owner_id: str | None = None
    assignee: str | None = None
    due: str | None = None
    status: str = "open"
    timestamp: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        # Flatten ambiguous flag for recap consumers
        if "ambiguous_assignee" in (self.metadata or {}):
            d["ambiguous_assignee"] = self.metadata["ambiguous_assignee"]
        return d


@dataclass
class FusionSessionMemoryBucket:
    fusion_id: str
    title: str | None = None
    host_id: str | None = None
    participant_ids: list[str] = field(default_factory=list)
    facts: list[SessionFact] = field(default_factory=list)
    timeline: list[dict[str, Any]] = field(default_factory=list)
    started_at: str | None = None
    ended_at: str | None = None


class FusionSessionStore:
    """In-process session store keyed by fusion_id."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._buckets: dict[str, FusionSessionMemoryBucket] = {}

    def get_or_create(
        self, fusion_id: str, *, host_id: str | None = None, title: str | None = None
    ) -> FusionSessionMemoryBucket:
        with self._lock:
            bucket = self._buckets.get(fusion_id)
            if bucket is None:
                bucket = FusionSessionMemoryBucket(
                    fusion_id=fusion_id,
                    host_id=host_id,
                    title=title,
                    started_at=_now(),
                )
                self._buckets[fusion_id] = bucket
            else:
                if host_id and not bucket.host_id:
                    bucket.host_id = host_id
                if title and not bucket.title:
                    bucket.title = title
            return bucket

    def add_fact(
        self,
        fusion_id: str,
        *,
        kind: str,
        text: str,
        visibility: FusionVisibility | str = FusionVisibility.SESSION,
        owner_id: str | None = None,
        assignee: str | None = None,
        due: str | None = None,
        timestamp: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> SessionFact:
        vis = (
            visibility.value
            if isinstance(visibility, FusionVisibility)
            else str(visibility)
        )
        fact = SessionFact(
            fact_id=f"fact_{uuid.uuid4().hex[:10]}",
            kind=kind,
            text=text,
            visibility=vis,
            owner_id=owner_id,
            assignee=assignee,
            due=due,
            timestamp=timestamp or _now(),
            metadata=metadata or {},
        )
        with self._lock:
            bucket = self.get_or_create(fusion_id)
            bucket.facts.append(fact)
            bucket.timeline.append(
                {
                    "at": fact.timestamp,
                    "kind": kind,
                    "text": text,
                    "visibility": vis,
                }
            )
        return fact

    def list_facts(
        self,
        fusion_id: str,
        *,
        requester_id: str,
        role: str,
        kind: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._lock:
            bucket = self._buckets.get(fusion_id)
            if bucket is None:
                return []
            items = [f.to_dict() for f in bucket.facts]
            if kind:
                items = [i for i in items if i.get("kind") == kind]
            is_participant = requester_id in bucket.participant_ids or (
                bucket.host_id == requester_id
            )
            # Host always treated as participant of own fusion
            if not is_participant and requester_id:
                # Still filter — non-participants get nothing shared
                is_participant = False
            return filter_visible(
                items,
                requester_id=requester_id,
                is_session_participant=is_participant or role in {"host", "co_host", "cohost"},
                role=role,
            )

    def register_participant(self, fusion_id: str, participant_id: str) -> None:
        with self._lock:
            bucket = self.get_or_create(fusion_id)
            if participant_id not in bucket.participant_ids:
                bucket.participant_ids.append(participant_id)

    def end_session(self, fusion_id: str) -> None:
        with self._lock:
            bucket = self._buckets.get(fusion_id)
            if bucket:
                bucket.ended_at = _now()

    def clear_session(self, fusion_id: str) -> bool:
        with self._lock:
            return self._buckets.pop(fusion_id, None) is not None

    def timeline(
        self,
        fusion_id: str,
        *,
        requester_id: str,
        role: str,
    ) -> list[dict[str, Any]]:
        facts = self.list_facts(fusion_id, requester_id=requester_id, role=role)
        return [
            {"at": f.get("timestamp"), "kind": f.get("kind"), "text": f.get("text")}
            for f in facts
            if f.get("timestamp")
        ]

    def bucket_dict(self, fusion_id: str) -> dict[str, Any] | None:
        with self._lock:
            b = self._buckets.get(fusion_id)
            return asdict(b) if b else None
