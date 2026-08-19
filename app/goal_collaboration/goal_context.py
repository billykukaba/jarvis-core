"""Goal context — keep goal session context without re-asking."""

from __future__ import annotations

from typing import Any


class GoalContextEngine:
    def build(
        self,
        *,
        user_id: str,
        surface: str,
        prefs: dict[str, Any] | None = None,
        active_goal: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prefs = prefs or {}
        return {
            "userId": user_id,
            "surface": surface,
            "activeGoalId": (active_goal or {}).get("id"),
            "tone": prefs.get("goals.assist.tone") or "utile",
            "quietReminders": bool(prefs.get("goals.reminders.quiet")),
            "lastTitles": list(prefs.get("goals.recent_titles") or [])[:5],
        }
