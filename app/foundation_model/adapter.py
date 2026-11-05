"""OMNI-owned OLMo adapter. Runtime-agnostic; A9 gates apply outside."""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.cognition import scrub_text
from app.engines import audit_log
from app.foundation_model.backends.transformers_backend import TransformersBackend
from app.foundation_model.backends.unavailable import UnavailableBackend
from app.foundation_model.contracts import FoundationReply, parse_tool_requests
from app.foundation_model.hardware import load_decision
from app.foundation_model.inventory import TARGET_MODEL_ID, official_inventory
from app.sovereign_autonomy.security import authorize


class OlmoAdapter:
    def __init__(self, backend: Any | None = None) -> None:
        self.backend = backend or self._select_backend()

    def _select_backend(self) -> Any:
        transformers = TransformersBackend()
        if transformers.available() and load_decision()["allowed"]:
            return transformers
        return UnavailableBackend()

    def status(self) -> dict[str, Any]:
        decision = load_decision()
        backend_status = self.backend.status() if hasattr(self.backend, "status") else {}
        return {
            "adapter": "OlmoAdapter",
            "model_id": TARGET_MODEL_ID,
            "backend": getattr(self.backend, "name", "unknown"),
            "olmo_connected": False,
            "models_called": False,
            "azure_used": False,
            "inventory": official_inventory(),
            "hardware_gate": decision,
            "backend_status": backend_status,
            "second_orchestrator": False,
            "second_memory": False,
            "second_cycle": False,
        }

    def generate(
        self,
        user_id: str,
        utterance: str,
        *,
        history: list[str] | None = None,
        private_memories: list[str] | None = None,
        include_private: bool = False,
        tools: list[dict[str, Any]] | None = None,
        max_new_tokens: int = 128,
        grants: list[str] | None = None,
        confirm: bool = False,
    ) -> dict[str, Any]:
        decision = authorize(utterance, set(grants or []), confirm=confirm)
        if not decision["allowed"] and decision["reason"] == "prompt_injection_blocked":
            reply = FoundationReply(
                status="BLOCKED",
                reason="prompt_injection_blocked",
                model_id=TARGET_MODEL_ID,
                backend=getattr(self.backend, "name", ""),
            )
            audit_log.record("olmo_blocked", detail={"reason": reply.reason, "user_id": user_id})
            return reply.as_dict()
        if include_private or private_memories:
            reply = FoundationReply(
                status="BLOCKED",
                reason="private_memory_not_sent_to_foundation_model",
                model_id=TARGET_MODEL_ID,
                backend=getattr(self.backend, "name", ""),
                private_memory_sent=False,
            )
            return reply.as_dict()
        messages = [{"role": "system", "content": _system_prompt()}]
        for line in (history or [])[-5:]:
            messages.append({"role": "user", "content": scrub_text(str(line))})
        messages.append({"role": "user", "content": scrub_text(utterance)})
        raw = self.backend.generate(messages, max_new_tokens=max_new_tokens, tools=tools)
        if isinstance(raw, FoundationReply):
            body = raw.as_dict()
        else:
            body = FoundationReply(status="FAILED", reason="invalid_backend_payload").as_dict()
        body["tool_requests"] = [
            item.as_dict() if hasattr(item, "as_dict") else item
            for item in parse_tool_requests(body.get("tool_requests"))
        ]
        body["authorization"] = {
            "allowed_for_execution": False,
            "decision_reason": decision.get("reason") or "",
            "level": decision.get("level"),
        }
        body["olmo_connected"] = False
        body["models_called"] = bool(body.get("models_called"))
        body["azure_used"] = False
        audit_log.record(
            "olmo_generate",
            detail={"status": body["status"], "backend": body.get("backend"), "user_id": user_id},
        )
        return body


_ADAPTER: OlmoAdapter | None = None


def get_adapter() -> OlmoAdapter:
    global _ADAPTER
    if _ADAPTER is None:
        _ADAPTER = OlmoAdapter()
    return _ADAPTER


def reset_adapter() -> None:
    global _ADAPTER
    _ADAPTER = None


def _system_prompt() -> str:
    return (
        "You are the linguistic module of OMNI. You do not execute actions. "
        "You may propose tool requests; OMNI validates permissions and HITL."
    )
