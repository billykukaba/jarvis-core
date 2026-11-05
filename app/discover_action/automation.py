"""Discover automation adapter — reuses SchedulerEngine (no Discover scheduler)."""

from __future__ import annotations

import re
from typing import Any

from app.discover_action.schemas import DiscoverAgentResult, DiscoverEventKind


class DiscoverAutomationAgent:
    """Describe / schedule Discover alerts via SchedulerEngine."""

    def __init__(self, scheduler_engine: Any | None = None) -> None:
        self._scheduler = scheduler_engine

    def is_automation_utterance(self, text: str) -> bool:
        n = text.lower()
        triggers = (
            "préviens-moi",
            "previens-moi",
            "préviens moi",
            "previens moi",
            "dis-moi lorsqu",
            "dis moi lorsqu",
            "alerte",
            "quand un nouveau",
            "notify me",
            "alert me",
        )
        return any(t in n for t in triggers)

    def schedule(
        self,
        *,
        user_id: str,
        text: str,
        trend_id: str | None = None,
        category: str | None = None,
    ) -> DiscoverAgentResult:
        title = self._title_from(text, trend_id=trend_id, category=category)
        when = self._when_from(text)
        scope = {
            "surface": "discover",
            "trend_id": trend_id,
            "category": category,
            "trigger": "new_content_or_ranking",
        }
        if self._scheduler is None:
            return DiscoverAgentResult(
                success=True,
                action="scheduleAutomation",
                message=(
                    f"Automation Découvrir préparée (scheduler offline) : {title}. "
                    "Persistance réelle = À BRANCHER sur SchedulerEngine live."
                ),
                agent="discover_automation",
                events=[DiscoverEventKind.AUTOMATION_SCHEDULED.value],
                result={
                    "title": title,
                    "when": when,
                    "scope": scope,
                    "persisted": False,
                    "state": "SIMULATED",
                },
            )
        try:
            from app.modules.scheduler.schemas import Schedule

            schedule = Schedule(
                task_title=title,
                schedule=when,
                reminder=True,
            )
            self._scheduler.create_schedule(user_id, schedule)
            return DiscoverAgentResult(
                success=True,
                action="scheduleAutomation",
                message=f"Alerte Découvrir planifiée : {title}",
                agent="discover_automation",
                events=[DiscoverEventKind.AUTOMATION_SCHEDULED.value],
                result={
                    "title": title,
                    "when": when,
                    "scope": scope,
                    "persisted": True,
                    "state": "ACTIVE",
                },
            )
        except Exception as exc:  # noqa: BLE001
            return DiscoverAgentResult(
                success=False,
                action="scheduleAutomation",
                message=f"Échec planification Découvrir : {exc}",
                agent="discover_automation",
                code="scheduler_error",
            )

    def _title_from(
        self,
        text: str,
        *,
        trend_id: str | None,
        category: str | None,
    ) -> str:
        if trend_id:
            return f"Alerte tendance {trend_id}"[:80]
        if category:
            return f"Alerte catégorie {category}"[:80]
        m = re.search(
            r"(?:préviens[- ]moi|previens[- ]moi|notify me|alert me)\s+(.+)$",
            text,
            re.I,
        )
        if m:
            return m.group(1).strip()[:80] or "Alerte Découvrir"
        return text.strip()[:80] or "Alerte Découvrir"

    def _when_from(self, text: str) -> str:
        n = text.lower()
        if "chaque" in n or "quotidien" in n:
            return "daily"
        if "semaine" in n:
            return "weekly"
        return "on_event"
