"""Mission Execution Engine façade (Étape 30)."""

from __future__ import annotations

from typing import Any

from app.mission_execution.mission_core import MissionExecutionCore


class MissionExecutionEngine:
    def __init__(self, **kwargs: Any) -> None:
        self.core = MissionExecutionCore(**kwargs)

    def bind(self, **kwargs: Any) -> None:
        self.core.bind(**kwargs)

    def status(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.status(**kwargs)

    def create(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.create(**kwargs)

    def approve(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.approve(**kwargs)

    def start(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.start(**kwargs)

    def tick(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.tick(**kwargs)

    def pause(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.pause(**kwargs)

    def resume(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.resume(**kwargs)

    def cancel(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.cancel(**kwargs)

    def recover(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.recover(**kwargs)

    def progress(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.progress(**kwargs)

    def get(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.get(**kwargs)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        return self.core.assist(**kwargs)
