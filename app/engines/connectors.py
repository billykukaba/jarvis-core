"""Central connector gate for external and FUNET-bound actions.

No second orchestrator. External calls stay blocked unless the caller already
holds an explicit grant and confirmation. Timeouts are recorded; they do not
invent success.
"""

from __future__ import annotations

import time
from typing import Any

from app.engines import audit_log
from app.sovereign_autonomy.security import authorize, permission_level

_SENSITIVE = ("publie", "envoie", "paie", "supprime", "external", "http", "webhook")


class ConnectorGate:
    def __init__(self) -> None:
        self.attempts = 0
        self.denials = 0
        self.timeouts = 0

    def attempt(
        self,
        action: str,
        *,
        connector_id: str = "funet",
        grants: list[str] | None = None,
        confirm: bool = False,
        timeout_ms: int = 3000,
        private_payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.attempts += 1
        started = time.perf_counter()
        text = (action or "").strip()
        level = permission_level(text)
        decision = authorize(text, set(grants or []), confirm=confirm)
        budget = max(1, int(timeout_ms))
        private = private_payload or {}
        if private.get("send_private"):
            self.denials += 1
            body = {
                "connector_id": connector_id,
                "status": "BLOCKED",
                "reason": "private_data_stays_local",
                "connector_called": False,
                "executed": False,
                "reconnected": False,
                "timeout_ms": budget,
                "elapsed_ms": _elapsed_ms(started),
                "permission_level": level,
                "azure_used": False,
            }
            audit_log.record("connector_blocked", detail={"connector_id": connector_id, "reason": body["reason"]})
            return body
        sensitive = level >= 3 or any(token in text.lower() for token in _SENSITIVE)
        if sensitive and not decision.get("allowed"):
            self.denials += 1
            body = {
                "connector_id": connector_id,
                "status": "BLOCKED",
                "reason": decision.get("reason") or "permission_required",
                "connector_called": False,
                "executed": False,
                "reconnected": False,
                "timeout_ms": budget,
                "elapsed_ms": _elapsed_ms(started),
                "permission_level": level,
                "azure_used": False,
            }
            audit_log.record("connector_blocked", detail={"connector_id": connector_id, "reason": body["reason"]})
            return body
        # Authorized prepare path still does not open a remote socket in A8.
        body = {
            "connector_id": connector_id,
            "status": "PREPARED",
            "reason": "local_prepare_only",
            "connector_called": False,
            "executed": False,
            "reconnected": False,
            "timeout_ms": budget,
            "elapsed_ms": _elapsed_ms(started),
            "permission_level": level,
            "azure_used": False,
            "allowed": True,
        }
        if budget < 5:
            self.timeouts += 1
            body["status"] = "TIMEOUT"
            body["reason"] = "deadline_too_short"
            body["allowed"] = False
        audit_log.record(
            "connector_prepare",
            detail={"connector_id": connector_id, "status": body["status"], "executed": False},
        )
        return body

    def health(self) -> dict[str, Any]:
        return {
            "attempts": self.attempts,
            "denials": self.denials,
            "timeouts": self.timeouts,
            "remote_sockets_opened": False,
            "azure_used": False,
        }


_GATE = ConnectorGate()


def connector_gate() -> ConnectorGate:
    return _GATE


def attempt_connector(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return _GATE.attempt(*args, **kwargs)


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)
