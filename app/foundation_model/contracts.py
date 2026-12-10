"""Structured contracts between OMNI and the foundation model adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolRequest:
    name: str
    arguments: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "arguments": dict(self.arguments),
            "direct_execution": False,
            "executed": False,
            "authorized": False,
        }


@dataclass
class FoundationReply:
    text: str = ""
    tool_requests: list[ToolRequest] = field(default_factory=list)
    status: str = "NOT_CONNECTED"
    reason: str = ""
    model_id: str = ""
    backend: str = "unavailable"
    olmo_connected: bool = False
    models_called: bool = False
    azure_used: bool = False
    private_memory_sent: bool = False
    executed_external: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "tool_requests": [item.as_dict() for item in self.tool_requests],
            "status": self.status,
            "reason": self.reason,
            "model_id": self.model_id,
            "backend": self.backend,
            "olmo_connected": False,
            "models_called": self.models_called,
            "azure_used": False,
            "private_memory_sent": self.private_memory_sent,
            "executed_external": False,
            "authorizes_action": False,
        }


def parse_tool_requests(raw: Any) -> list[ToolRequest]:
    """Backward-compatible helper: returns only catalog-valid proposals (not authorized/executed)."""
    from app.foundation_model.tool_parse import parse_tool_proposal

    if not isinstance(raw, list):
        return []
    out: list[ToolRequest] = []
    for item in raw:
        result = parse_tool_proposal(item)
        if result.parsed and result.proposal is not None:
            out.append(result.proposal)
    return out
