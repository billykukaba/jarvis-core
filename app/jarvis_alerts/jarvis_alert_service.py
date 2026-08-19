"""Jarvis alert announcements — never exposes private message content automatically."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, time

from app.firebase_events.schemas import FunetEvent, FunetEventType
from app.jarvis_alerts.schemas import JarvisAlertPreferences, JarvisAnnouncement

logger = logging.getLogger(__name__)


class JarvisAlertService:
    """Formats voice announcements for important FUNET events."""

    def should_announce(
        self,
        event: FunetEvent,
        preferences: JarvisAlertPreferences,
        now: datetime | None = None,
    ) -> bool:
        if not preferences.voice_announcements_enabled:
            return False
        if preferences.silent_mode or preferences.do_not_disturb:
            return False
        if event.event_type not in preferences.enabled_alert_types:
            return False
        if not event.is_auto_announcement_eligible:
            return False
        if self._in_quiet_hours(preferences, now or datetime.now(UTC)):
            return False
        return True

    def build_announcement(self, event: FunetEvent) -> JarvisAnnouncement | None:
        text = self._announcement_text(event)
        if text is None:
            return None
        logger.info(
            "Jarvis alert prepared type=%s user=%s (no private content logged)",
            event.event_type.value,
            event.user_id,
        )
        return JarvisAnnouncement(
            text=text,
            event_type=event.event_type,
            should_speak=True,
            includes_private_content=False,
        )

    @staticmethod
    def _announcement_text(event: FunetEvent) -> str | None:
        sender = event.sender_name or "Quelqu'un"
        match event.event_type:
            case FunetEventType.NEW_MESSAGE:
                return f"{sender} t'a envoyé un nouveau message."
            case FunetEventType.FUSION_INVITATION:
                return f"Tu as une invitation Fusion de {sender}."
            case FunetEventType.LIVE_JOIN_REQUEST:
                return f"{sender} demande à participer à ton live."
            case FunetEventType.INCOMING_CALL:
                return f"Appel entrant de {sender}."
            case FunetEventType.SECURITY_ALERT:
                return "Alerte sécurité sur ton compte FUNET."
            case FunetEventType.NEW_NOTIFICATION:
                title = event.metadata.get("title", "notification importante")
                return f"Notification FUNET importante : {title}."
            case _:
                return None

    @staticmethod
    def _in_quiet_hours(
        preferences: JarvisAlertPreferences,
        now: datetime,
    ) -> bool:
        start = preferences.quiet_hours_start
        end = preferences.quiet_hours_end
        if start is None or end is None:
            return False
        current = now.time().replace(tzinfo=None)
        if start <= end:
            return start <= current <= end
        return current >= start or current <= end
