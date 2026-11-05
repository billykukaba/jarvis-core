"""Default backend: honest disconnection."""

from __future__ import annotations

from typing import Any

from app.foundation_model.contracts import FoundationReply
from app.foundation_model.inventory import TARGET_MODEL_ID


class UnavailableBackend:
    name = "unavailable"

    def available(self) -> bool:
        return False

    def status(self) -> dict[str, Any]:
        return {
            "backend": self.name,
            "available": False,
            "model_id": TARGET_MODEL_ID,
            "olmo_connected": False,
            "models_called": False,
            "azure_used": False,
        }

    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        max_new_tokens: int = 128,
        tools: list[dict[str, Any]] | None = None,
    ) -> FoundationReply:
        del messages, max_new_tokens, tools
        return FoundationReply(
            status="NOT_CONNECTED",
            reason="foundation_model_backend_unavailable",
            model_id=TARGET_MODEL_ID,
            backend=self.name,
            olmo_connected=False,
            models_called=False,
        )
