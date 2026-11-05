"""Adapt MemoryEngine to the cognitive MemoryPort.

recall returns the stored value. A missing record stays None.
"""

from __future__ import annotations

from typing import Any

from app.memory.memory_engine import MemoryEngine


class EngineMemoryPort:
    def __init__(self, memory_engine: MemoryEngine) -> None:
        self._engine = memory_engine

    def remember(self, user_id: str, key: str, value: Any) -> None:
        self._engine.remember(user_id, key, value)

    def recall(self, user_id: str, key: str) -> Any | None:
        record = self._engine.recall(user_id, key)
        if record is None:
            return None
        return record.value

    def all_memories(self, user_id: str) -> dict[str, Any]:
        return self._engine.get_all_memories(user_id)

    def forget_key(self, user_id: str, key: str) -> bool:
        return self._engine.forget_key(user_id, key)

    def forget_user(self, user_id: str) -> int:
        return self._engine.forget_user(user_id)
