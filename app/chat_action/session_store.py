"""Ephemeral Chat session memory — NOT a MemoryEngine.

Holds SESSION / SHARED conversational follow-up for the active chat only.
Long-term persistence goes exclusively through MemoryEngine via ChatMemorySummaryAgent
when the user explicitly asks to remember.
"""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any

from app.chat_action.privacy import ChatVisibility


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class ChatSessionFact:
    fact_id: str
    kind: str  # topic | decision | task | question | event | note
    text: str
    visibility: str = ChatVisibility.SESSION.value
    owner_id: str | None = None
    timestamp: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChatConversationBucket:
    conversation_id: str
    title: str | None = None
    participant_ids: list[str] = field(default_factory=list)
    facts: list[ChatSessionFact] = field(default_factory=list)
    timeline: list[dict[str, Any]] = field(default_factory=list)
    last_contact: str | None = None
    last_media_ref: str | None = None
    last_message_id: str | None = None
    started_at: str | None = None


class ChatSessionStore:
    """In-process session store keyed by conversation_id."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._buckets: dict[str, ChatConversationBucket] = {}
        self._user_focus: dict[str, str] = {}  # user_id → conversation_id

    def get_or_create(
        self,
        conversation_id: str,
        *,
        title: str | None = None,
        participants: list[str] | None = None,
    ) -> ChatConversationBucket:
        with self._lock:
            bucket = self._buckets.get(conversation_id)
            if bucket is None:
                bucket = ChatConversationBucket(
                    conversation_id=conversation_id,
                    title=title,
                    participant_ids=list(participants or []),
                    started_at=_now(),
                )
                self._buckets[conversation_id] = bucket
            else:
                if title and not bucket.title:
                    bucket.title = title
                if participants:
                    for p in participants:
                        if p not in bucket.participant_ids:
                            bucket.participant_ids.append(p)
            return bucket

    def set_user_focus(self, user_id: str, conversation_id: str) -> None:
        with self._lock:
            self._user_focus[user_id] = conversation_id

    def get_user_focus(self, user_id: str) -> str | None:
        with self._lock:
            return self._user_focus.get(user_id)

    def add_fact(
        self,
        conversation_id: str,
        *,
        kind: str,
        text: str,
        visibility: ChatVisibility | str = ChatVisibility.SESSION,
        owner_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ChatSessionFact:
        vis = (
            visibility.value
            if isinstance(visibility, ChatVisibility)
            else str(visibility)
        )
        fact = ChatSessionFact(
            fact_id=str(uuid.uuid4()),
            kind=kind,
            text=text,
            visibility=vis,
            owner_id=owner_id,
            timestamp=_now(),
            metadata=dict(metadata or {}),
        )
        with self._lock:
            bucket = self.get_or_create(conversation_id)
            bucket.facts.append(fact)
            bucket.timeline.append(
                {"kind": kind, "text": text, "at": fact.timestamp}
            )
        return fact

    def update_follow_up(
        self,
        conversation_id: str,
        *,
        contact: str | None = None,
        media_ref: str | None = None,
        message_id: str | None = None,
    ) -> None:
        with self._lock:
            bucket = self.get_or_create(conversation_id)
            if contact:
                bucket.last_contact = contact
            if media_ref:
                bucket.last_media_ref = media_ref
            if message_id:
                bucket.last_message_id = message_id

    def facts_for(self, conversation_id: str) -> list[dict[str, Any]]:
        with self._lock:
            bucket = self._buckets.get(conversation_id)
            if not bucket:
                return []
            return [f.to_dict() for f in bucket.facts]
