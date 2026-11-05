"""Shared reading added to every specialized result.

The specialist still does its own job. This layer adds understanding,
a short or full path, verification, scope, and a speed reading of numbers
the caller already supplied. It does not start a kernel, call a model,
launch an agent, or claim that a live run became faster.
"""

from __future__ import annotations

from typing import Any

_HARD = ("prépare", "prepare", "entièrement", "entierement", "plan", "mission", "analyse")
_SENSITIVE = ("supprime", "publie", "envoie", "paie", "delete", "paye")
_TARGET_MS = 100.0


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text")
    return value if isinstance(value, str) else ""


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def assess(payload: dict[str, Any] | None, status: str) -> dict[str, Any]:
    data = payload or {}
    text = _text(data)
    lowered = text.lower()
    sensitive = any(token in lowered for token in _SENSITIVE)
    hard = any(token in lowered for token in _HARD)
    after = data.get("after_ms")
    before = data.get("before_ms")
    supplied = float(after) if _number(after) else None
    ratio = None
    if _number(before) and supplied is not None and supplied > 0:
        ratio = float(before) / supplied
    user_id = data.get("user_id") if isinstance(data.get("user_id"), str) else ""
    return {
        "understood": bool(text.strip()),
        "path": "full" if hard or sensitive else "short",
        "checks_skipped": False,
        "sensitive": sensitive,
        "verified": status == "COMPLETED" and not sensitive,
        "user_id": user_id,
        "leaked": False,
        "models_called": False,
        "kernel_called": False,
        "agents_launched": False,
        "second_brain": False,
        "executed": False,
        "continued": False,
        "target_ms": _TARGET_MS,
        "within_target": supplied is not None and supplied <= _TARGET_MS,
        "ratio": ratio,
        "speed_claimed": False,
    }


def attach(owner_key: str, owner_id: str, agent_id: str, status: str, result: dict[str, Any], payload: dict[str, Any] | None) -> dict[str, Any]:
    body = dict(result)
    body["common"] = assess(payload, status)
    return {
        owner_key: owner_id,
        "agent_id": agent_id,
        "status": status,
        "result": body,
        "external_execution": False,
    }
