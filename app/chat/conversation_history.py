from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from typing import Any

_CONVERSATION_KEY = "cognitive_super_core.conversation"


@dataclass(frozen=True)
class ConversationMessage:
    role: str
    content: str
    created_at: datetime


class ConversationHistory:
    def __init__(self, limit: int = 50, port: Any | None = None) -> None:
        self._messages: dict[str, list[ConversationMessage]] = {}
        self._limit = limit
        self._lock = Lock()
        self._port = port

    def attach_port(self, port: Any) -> None:
        with self._lock:
            self._port = port

    def add_message(self, user_id: str, role: str, content: str) -> ConversationMessage:
        message = ConversationMessage(
            role=role,
            content=content,
            created_at=datetime.now(timezone.utc),
        )

        with self._lock:
            messages = self._load(user_id)
            messages.append(message)
            self._save(user_id, messages[-self._limit :])

        return message

    def get_messages(self, user_id: str) -> list[ConversationMessage]:
        with self._lock:
            return list(self._load(user_id))

    def forget_content(self, user_id: str, content: str) -> bool:
        if not content:
            return True
        with self._lock:
            kept = [item for item in self._load(user_id) if content not in item.content]
            self._save(user_id, kept)
            return content not in " ".join(item.content for item in self._load(user_id))

    def forget_user(self, user_id: str) -> int:
        with self._lock:
            removed = len(self._load(user_id))
            forget = getattr(self._port, "forget_key", None)
            if callable(forget):
                forget(user_id, _CONVERSATION_KEY)
            elif self._port is not None:
                self._port.remember(user_id, _CONVERSATION_KEY, [])
            else:
                self._messages.pop(user_id, None)
            return removed

    def _load(self, user_id: str) -> list[ConversationMessage]:
        if self._port is None:
            return list(self._messages.get(user_id, []))
        raw = self._port.recall(user_id, _CONVERSATION_KEY)
        messages: list[ConversationMessage] = []
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict) and isinstance(item.get("content"), str):
                    messages.append(
                        ConversationMessage(
                            role=str(item.get("role") or "user"),
                            content=item["content"],
                            created_at=_stamp(str(item.get("created_at") or "")),
                        )
                    )
        return messages

    def _save(self, user_id: str, messages: list[ConversationMessage]) -> None:
        if self._port is None:
            self._messages[user_id] = list(messages)
            return
        self._port.remember(
            user_id,
            _CONVERSATION_KEY,
            [
                {
                    "role": item.role,
                    "content": item.content,
                    "created_at": item.created_at.isoformat(),
                }
                for item in messages
            ],
        )


def _stamp(value: str) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return datetime.now(timezone.utc)
