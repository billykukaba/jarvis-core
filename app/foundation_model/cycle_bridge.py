"""Bridge OLMo adapter replies into the existing cognitive cycle as a signal."""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.orchestration import CycleInput
from app.foundation_model.adapter import get_adapter


def assist_with_foundation(
    core: Any,
    user_id: str,
    utterance: str,
    *,
    history: list[str] | None = None,
    sensitive_execute: bool = False,
    grants: list[str] | None = None,
) -> dict[str, Any]:
    adapter = get_adapter()
    foundation = adapter.generate(
        user_id,
        utterance,
        history=history,
        grants=grants,
        confirm=sensitive_execute,
    )
    signal = {
        "status": foundation.get("status"),
        "reason": foundation.get("reason") or "",
        "text": foundation.get("text") or "",
        "tool_requests": list(foundation.get("tool_requests") or []),
        "olmo_connected": False,
        "models_called": bool(foundation.get("models_called")),
        "azure_used": False,
        "authorizes_action": False,
        "backend": foundation.get("backend") or "",
        "model_id": foundation.get("model_id") or "",
    }
    cycle = core.run_sync(
        CycleInput(
            utterance=utterance,
            user_id=user_id,
            history=list(history or []),
            signals={"foundation_model": signal},
            sensitive_execute=sensitive_execute,
        )
    )
    return {
        "status": cycle.get("status"),
        "capability_id": cycle.get("capability_id"),
        "user_visible": cycle.get("user_visible") or "",
        "authorized_action": bool(cycle.get("authorized_action")),
        "foundation_model": cycle.get("foundation_model") or signal,
        "olmo_connected": False,
        "models_called": False,
        "azure_used": False,
        "invented": False,
    }
