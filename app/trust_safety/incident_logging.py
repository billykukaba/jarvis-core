"""Incident Logging — privacy-preserving diagnostic log (no private bodies)."""

from __future__ import annotations

import time
from typing import Any


class IncidentLogging:
    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []

    def log(
        self,
        *,
        user_id: str,
        event_type: str,
        risk_level: str,
        finding_ids: list[str],
        surface: str,
    ) -> dict[str, Any]:
        entry = {
            "ts": time.time(),
            "userId": user_id,
            "eventType": event_type,
            "riskLevel": risk_level,
            "findingIds": finding_ids[:12],
            "surface": surface,
            # Explicitly no message body / media bytes
        }
        self._events.append(entry)
        self._events = self._events[-200:]
        return {
            "message": "Incident journalisé (métadonnées uniquement).",
            "payloadHints": {
                "logged": True,
                "bodiesLogged": False,
                "incidentId": f"inc_{int(entry['ts'])}",
            },
            "explain": ["Journal d'audit sans contenu privé."],
        }

    def recent_for(self, user_id: str, limit: int = 10) -> list[dict[str, Any]]:
        return [e for e in reversed(self._events) if e.get("userId") == user_id][:limit]
