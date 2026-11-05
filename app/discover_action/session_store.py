"""Ephemeral Discover session store — NOT a MemoryEngine."""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class DiscoverSessionFact:
    fact_id: str
    kind: str
    text: str
    visibility: str = "SESSION"
    owner_id: str | None = None
    timestamp: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class DiscoverSessionStore:
    def __init__(self) -> None:
        self._lock = RLock()
        self._facts: dict[str, list[DiscoverSessionFact]] = {}
        self._focus: dict[str, dict[str, Any]] = {}
        self._prefs: dict[str, dict[str, Any]] = {}

    def set_focus(self, user_id: str, **kwargs: Any) -> None:
        with self._lock:
            cur = self._focus.setdefault(user_id, {})
            cur.update({k: v for k, v in kwargs.items() if v is not None})

    def get_focus(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            return dict(self._focus.get(user_id) or {})

    def get_preferences(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            return dict(self._prefs.get(user_id) or {})

    def update_preferences(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            prefs = self._prefs.setdefault(user_id, {})
            prefs.update(updates)
            return dict(prefs)

    def add_fact(
        self,
        user_id: str,
        *,
        kind: str,
        text: str,
        visibility: str = "SESSION",
        metadata: dict[str, Any] | None = None,
    ) -> DiscoverSessionFact:
        fact = DiscoverSessionFact(
            fact_id=str(uuid.uuid4()),
            kind=kind,
            text=text,
            visibility=visibility,
            owner_id=user_id,
            timestamp=_now(),
            metadata=dict(metadata or {}),
        )
        with self._lock:
            self._facts.setdefault(user_id, []).append(fact)
        return fact
