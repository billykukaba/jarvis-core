"""Goal Assistant — NL routing over Goal & Collaboration Engine."""

from __future__ import annotations

import re
from typing import Any

from app.goal_collaboration.progress_engine import ProgressEngine
from app.goal_collaboration.reminder_intel import ReminderIntelligence
from app.goal_collaboration.smart_suggestions import SmartSuggestions
from app.goal_collaboration.task_planning import TaskPlanningEngine


class GoalAssistant:
    def __init__(self) -> None:
        self._plan = TaskPlanningEngine()
        self._progress = ProgressEngine()
        self._reminders = ReminderIntelligence()
        self._smart = SmartSuggestions()

    def answer(
        self,
        *,
        question: str,
        goals: list[dict[str, Any]],
        prefs: dict[str, Any] | None = None,
        active: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        q = (question or "").lower()
        if re.search(r"priv[eé]|secret|autre utilisateur|dm", q):
            return {
                "message": "Je ne partage pas les objectifs privés d'autres utilisateurs.",
                "warnings": ["Demande privée refusée"],
                "suggestions": [],
                "explain": ["Isolation stricte par permissions."],
            }
        if re.search(r"rappel|remind", q):
            return self._reminders.suggest(goals=goals, prefs=prefs)
        if re.search(r"progress|avanc|suivi", q):
            if active:
                return self._progress.track(active)
            if goals:
                return self._progress.track(goals[0])
        if re.search(r"plan|étape|organ", q):
            title = (active or {}).get("title") or (goals[0].get("title") if goals else "Objectif")
            return self._plan.plan(title=str(title), description="")
        if re.search(r"suggest|id[eé]e|am[eé]lior", q) or not q.strip():
            return self._smart.suggest(goals=goals, prefs=prefs)

        return {
            "message": (
                "Je peux aider à planifier, suivre la progression, rappeler "
                "ou suggérer — vous validez toujours."
            ),
            "suggestions": [
                "Planifier mon objectif",
                "Où en suis-je ?",
                "Quels rappels utiles ?",
            ],
            "explain": ["Assistant Goal — contrôle utilisateur."],
        }
