"""Chat automation adapter — reuses SchedulerEngine (no Chat scheduler).

Plans reminders from natural language; stores schedules via generic engine.
"""

from __future__ import annotations

import re
from typing import Any

from app.chat_action.schemas import ChatAgentResult, ChatEventKind


class ChatAutomationAgent:
    """Describe / schedule Chat reminders via SchedulerEngine."""

    def __init__(self, scheduler_engine: Any | None = None) -> None:
        self._scheduler = scheduler_engine

    def is_automation_utterance(self, text: str) -> bool:
        n = text.lower()
        triggers = (
            "rappelle-moi",
            "rappelle moi",
            "remind me",
            "chaque lundi",
            "quand ",
            "demain de",
        )
        return any(t in n for t in triggers)

    def schedule(self, *, user_id: str, text: str) -> ChatAgentResult:
        title = self._title_from(text)
        when = self._when_from(text)
        if self._scheduler is None:
            return ChatAgentResult(
                success=True,
                action="scheduleAutomation",
                message=f"Rappel Chat préparé (scheduler offline) : {title}",
                agent="chat_automation",
                events=[ChatEventKind.AUTOMATION_SCHEDULED.value],
                result={"title": title, "when": when, "persisted": False},
            )
        try:
            from app.modules.scheduler.schemas import Schedule

            schedule = Schedule(
                task_title=title,
                schedule=when,
                reminder=True,
            )
            self._scheduler.create_schedule(user_id, schedule)
            return ChatAgentResult(
                success=True,
                action="scheduleAutomation",
                message=f"Rappel planifié : {title}",
                agent="chat_automation",
                events=[ChatEventKind.AUTOMATION_SCHEDULED.value],
                result={"title": title, "when": when, "persisted": True},
            )
        except Exception as exc:  # noqa: BLE001
            return ChatAgentResult(
                success=False,
                action="scheduleAutomation",
                message=f"Échec planification : {exc}",
                agent="chat_automation",
                code="scheduler_error",
            )

    def _title_from(self, text: str) -> str:
        m = re.search(
            r"(?:rappelle[- ]moi(?:\s+demain)?(?:\s+de)?|remind me(?:\s+to)?)\s+(.+)$",
            text,
            re.I,
        )
        if m:
            return m.group(1).strip()[:80] or "Rappel Chat"
        return text.strip()[:80] or "Rappel Chat"

    def _when_from(self, text: str) -> str:
        n = text.lower()
        if "lundi" in n:
            return "weekly:monday"
        if "demain" in n:
            return "tomorrow"
        if "quand" in n:
            return "event:message_received"
        return "unspecified"
