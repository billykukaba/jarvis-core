"""Orchestrates Firebase events → Jarvis announcements → optional workflows."""

from __future__ import annotations

import logging

from app.firebase_events.schemas import FunetEvent, FunetEventType
from app.jarvis_alerts.jarvis_alert_service import JarvisAlertService
from app.jarvis_alerts.message_workflow import message_workflow
from app.jarvis_alerts.schemas import JarvisAlertPreferences, JarvisAnnouncement

logger = logging.getLogger(__name__)


class NotificationOrchestrator:
    """Routes incoming FUNET events to alert and workflow handlers."""

    def __init__(self, alert_service: JarvisAlertService | None = None) -> None:
        self._alerts = alert_service or JarvisAlertService()
        self._preferences: dict[str, JarvisAlertPreferences] = {}
        self._last_announcements: dict[str, JarvisAnnouncement] = {}

    def get_preferences(self, user_id: str) -> JarvisAlertPreferences:
        return self._preferences.setdefault(user_id, JarvisAlertPreferences())

    def update_preferences(
        self,
        user_id: str,
        preferences: JarvisAlertPreferences,
    ) -> JarvisAlertPreferences:
        self._preferences[user_id] = preferences
        return preferences

    def get_last_announcement(self, user_id: str) -> JarvisAnnouncement | None:
        return self._last_announcements.get(user_id)

    async def handle_event(
        self,
        event: FunetEvent,
    ) -> JarvisAnnouncement | None:
        preferences = self.get_preferences(event.user_id)
        if not self._alerts.should_announce(event, preferences):
            logger.info(
                "Event suppressed user=%s type=%s",
                event.user_id,
                event.event_type.value,
            )
            return None

        announcement = self._alerts.build_announcement(event)
        if announcement is None:
            return None

        if event.event_type == FunetEventType.NEW_MESSAGE and event.message_id:
            message_workflow.bind_message(
                event.user_id,
                message_id=event.message_id,
                sender_name=event.sender_name or "Contact",
            )

        self._last_announcements[event.user_id] = announcement
        return announcement


notification_orchestrator = NotificationOrchestrator()
