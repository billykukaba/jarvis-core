"""Fusion Session Intelligence — ephemeral session state understanding."""

from __future__ import annotations

from typing import Any


class SessionIntelligence:
    def snapshot(
        self,
        *,
        session_id: str,
        mode: str,
        phase: str,
        participants: list[dict[str, Any]],
        duration_seconds: int,
        surface: str,
        highlights: list[str] | None = None,
    ) -> dict[str, Any]:
        names = [p.get("displayName") or p.get("name") or "?" for p in participants]
        return {
            "sessionId": session_id or "ephemeral",
            "surface": surface,
            "mode": mode,
            "phase": phase,
            "participantCount": len(participants),
            "participants": names[:20],
            "durationSeconds": max(0, int(duration_seconds or 0)),
            "highlights": list(highlights or [])[:10],
            "ephemeral": True,
        }
