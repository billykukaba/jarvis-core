"""Reminder Intelligence — useful, non-intrusive, preference-aware."""

from __future__ import annotations

from typing import Any


class ReminderIntelligence:
    def suggest(
        self,
        *,
        goals: list[dict[str, Any]],
        prefs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prefs = prefs or {}
        quiet = bool(prefs.get("goals.reminders.quiet"))
        reminders: list[str] = []
        for g in goals[:6]:
            if g.get("status") == "done":
                continue
            title = g.get("title") or "Objectif"
            progress = float(g.get("progress") or 0)
            if progress < 100:
                reminders.append(f"Penser à « {title} » ({progress:.0f}%).")

        if quiet:
            reminders = reminders[:1]
            msg = "Mode discret : un seul rappel prioritaire."
        else:
            reminders = reminders[:4]
            msg = "Rappels utiles — non intrusifs, sous votre contrôle."

        if not reminders:
            msg = "Aucun rappel pour le moment."

        return {
            "message": msg,
            "reminders": reminders,
            "suggestions": reminders[:3],
            "explain": [
                "Respecte goals.reminders.quiet si activé.",
                "Jamais de push forcé depuis le Core.",
            ],
        }
