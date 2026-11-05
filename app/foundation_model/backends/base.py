"""Inference backend protocol for OLMo."""

from __future__ import annotations

from typing import Any, Protocol

from app.foundation_model.contracts import FoundationReply


class InferenceBackend(Protocol):
    name: str

    def available(self) -> bool: ...

    def status(self) -> dict[str, Any]: ...

    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        max_new_tokens: int = 128,
        tools: list[dict[str, Any]] | None = None,
    ) -> FoundationReply: ...
