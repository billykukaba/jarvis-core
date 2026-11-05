from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Any


@dataclass(frozen=True)
class LongTermMemoryRecord:
    user_id: str
    key: str
    value: Any


_INDEX = "long_term.index"


def _storage_key(key: str) -> str:
    return f"long_term.{key}"


class LongTermMemoryEngine:
    def __init__(self, port: Any | None = None) -> None:
        self._memories: dict[str, dict[str, Any]] = {}
        self._lock = RLock()
        self._port = port

    def attach_port(self, port: Any) -> None:
        with self._lock:
            self._port = port

    def store_memory(self, user_id: str, key: str, value: Any) -> LongTermMemoryRecord:
        normalized_key = key.strip()

        with self._lock:
            if self._port is None:
                user_memories = self._memories.setdefault(user_id, {})
                user_memories[normalized_key] = value
            else:
                self._port.remember(user_id, _storage_key(normalized_key), value)
                index = self._index(user_id)
                if normalized_key not in index:
                    index.append(normalized_key)
                    self._port.remember(user_id, _INDEX, index)

        return LongTermMemoryRecord(
            user_id=user_id,
            key=normalized_key,
            value=value,
        )

    def retrieve_memory(self, user_id: str, key: str) -> LongTermMemoryRecord | None:
        normalized_key = key.strip()

        with self._lock:
            if self._port is None:
                user_memories = self._memories.get(user_id, {})
                if normalized_key not in user_memories:
                    return None
                value = user_memories[normalized_key]
            else:
                value = self._port.recall(user_id, _storage_key(normalized_key))
                if value is None and normalized_key not in self._index(user_id):
                    return None

        return LongTermMemoryRecord(
            user_id=user_id,
            key=normalized_key,
            value=value,
        )

    def get_all_memories(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            if self._port is None:
                return dict(self._memories.get(user_id, {}))
            return {
                key: self._port.recall(user_id, _storage_key(key))
                for key in self._index(user_id)
            }

    def forget_content(self, user_id: str, content: str) -> bool:
        if not content:
            return True
        with self._lock:
            if self._port is None:
                user_memories = self._memories.get(user_id, {})
                doomed = [key for key, value in user_memories.items() if content in str(value)]
                for key in doomed:
                    user_memories.pop(key, None)
                return content not in str(user_memories)
            doomed = [key for key in self._index(user_id) if content in str(self._port.recall(user_id, _storage_key(key)))]
            forget = getattr(self._port, "forget_key", None)
            for key in doomed:
                if callable(forget):
                    forget(user_id, _storage_key(key))
            index = [key for key in self._index(user_id) if key not in doomed]
            self._port.remember(user_id, _INDEX, index)
            return content not in str(self.get_all_memories(user_id))

    def forget_user(self, user_id: str) -> int:
        with self._lock:
            if self._port is None:
                removed = len(self._memories.pop(user_id, {}))
                return removed
            keys = self._index(user_id)
            forget = getattr(self._port, "forget_key", None)
            for key in keys:
                if callable(forget):
                    forget(user_id, _storage_key(key))
            if callable(forget):
                forget(user_id, _INDEX)
            return len(keys)

    def _index(self, user_id: str) -> list[str]:
        raw = self._port.recall(user_id, _INDEX) if self._port is not None else []
        if isinstance(raw, list):
            return [str(item) for item in raw]
        return []

    def update_memory(
        self,
        user_id: str,
        key: str,
        value: Any,
    ) -> LongTermMemoryRecord | None:
        normalized_key = key.strip()

        with self._lock:
            if self._port is not None:
                if normalized_key not in self._index(user_id):
                    return None
                self._port.remember(user_id, _storage_key(normalized_key), value)
            else:
                user_memories = self._memories.get(user_id)
                if user_memories is None or normalized_key not in user_memories:
                    return None
                user_memories[normalized_key] = value

        return LongTermMemoryRecord(
            user_id=user_id,
            key=normalized_key,
            value=value,
        )

    def delete_memory(self, user_id: str, key: str) -> LongTermMemoryRecord | None:
        normalized_key = key.strip()

        with self._lock:
            if self._port is not None:
                if normalized_key not in self._index(user_id):
                    return None
                value = self._port.recall(user_id, _storage_key(normalized_key))
                forget = getattr(self._port, "forget_key", None)
                if callable(forget):
                    forget(user_id, _storage_key(normalized_key))
                index = [item for item in self._index(user_id) if item != normalized_key]
                self._port.remember(user_id, _INDEX, index)
            else:
                user_memories = self._memories.get(user_id)
                if user_memories is None or normalized_key not in user_memories:
                    return None
                value = user_memories.pop(normalized_key)

        return LongTermMemoryRecord(
            user_id=user_id,
            key=normalized_key,
            value=value,
        )
