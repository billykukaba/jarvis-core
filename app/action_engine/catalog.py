"""Extensible action registry — register once, never patch the engine core."""

from __future__ import annotations

import threading
from typing import Iterable

from app.action_engine.schemas import ActionCategory, ActionSpec


class ActionCatalog:
    """Host-pluggable catalogue. New FUNET features = register(ActionSpec)."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._by_id: dict[str, ActionSpec] = {}

    def register(self, spec: ActionSpec) -> None:
        if not spec.id or not spec.id.strip():
            raise ValueError("ActionSpec.id is required")
        with self._lock:
            self._by_id[spec.id] = spec

    def register_many(self, specs: Iterable[ActionSpec]) -> None:
        for spec in specs:
            self.register(spec)

    def get(self, action_id: str) -> ActionSpec | None:
        with self._lock:
            return self._by_id.get(action_id)

    def list_all(self, *, enabled_only: bool = True) -> list[ActionSpec]:
        with self._lock:
            items = list(self._by_id.values())
        if enabled_only:
            items = [s for s in items if s.enabled]
        return sorted(items, key=lambda s: (s.category.value, s.id))

    def list_by_category(
        self,
        category: ActionCategory | str,
        *,
        enabled_only: bool = True,
    ) -> list[ActionSpec]:
        cat = category if isinstance(category, ActionCategory) else ActionCategory(category)
        return [s for s in self.list_all(enabled_only=enabled_only) if s.category == cat]

    def ids(self) -> list[str]:
        return [s.id for s in self.list_all()]

    def clear(self) -> None:
        with self._lock:
            self._by_id.clear()
