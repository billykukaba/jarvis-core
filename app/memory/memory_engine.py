from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any


class MemoryStorageError(Exception):
    """The memory file is present but cannot be read. It is left unchanged."""


@dataclass(frozen=True)
class MemoryRecord:
    user_id: str
    key: str
    value: Any


class MemoryEngine:
    def __init__(self, storage_path: Path | None = None) -> None:
        self._storage_path = storage_path or Path("data/memories.json")
        self._lock = Lock()
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_storage_file()

    def remember(self, user_id: str, key: str, value: Any) -> MemoryRecord:
        normalized_key = key.strip()

        with self._lock:
            memories = self._read_memories()
            user_memories = memories.setdefault(user_id, {})
            user_memories[normalized_key] = value
            self._write_memories(memories)

        return MemoryRecord(user_id=user_id, key=normalized_key, value=value)

    def recall(self, user_id: str, key: str) -> MemoryRecord | None:
        normalized_key = key.strip()

        with self._lock:
            memories = self._read_memories()
            user_memories = memories.get(user_id, {})

        if normalized_key not in user_memories:
            return None

        return MemoryRecord(
            user_id=user_id,
            key=normalized_key,
            value=user_memories[normalized_key],
        )

    def get_all_memories(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            memories = self._read_memories()
            return dict(memories.get(user_id, {}))

    def forget_key(self, user_id: str, key: str) -> bool:
        normalized_key = key.strip()
        with self._lock:
            memories = self._read_memories()
            user_memories = memories.get(user_id)
            if not isinstance(user_memories, dict) or normalized_key not in user_memories:
                return False
            del user_memories[normalized_key]
            if not user_memories:
                del memories[user_id]
            self._write_memories(memories)
        return True

    def forget_user(self, user_id: str) -> int:
        with self._lock:
            memories = self._read_memories()
            removed = len(memories.get(user_id, {})) if isinstance(memories.get(user_id), dict) else 0
            memories.pop(user_id, None)
            self._write_memories(memories)
        return removed

    def _ensure_storage_file(self) -> None:
        if not self._storage_path.exists():
            self._storage_path.write_text("{}", encoding="utf-8")

    def _read_memories(self) -> dict[str, dict[str, Any]]:
        try:
            text = self._storage_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise MemoryStorageError(f"invalid_memory_file:{self._storage_path.name}") from exc
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise MemoryStorageError(f"invalid_memory_file:{self._storage_path.name}") from exc
        if not isinstance(data, dict):
            raise MemoryStorageError(f"invalid_memory_file:{self._storage_path.name}")
        return data

    def _write_memories(self, memories: dict[str, dict[str, Any]]) -> None:
        payload = json.dumps(memories, indent=2)
        temporary_path = self._storage_path.with_suffix(".tmp")
        temporary_path.write_text(payload, encoding="utf-8")
        temporary_path.replace(self._storage_path)
