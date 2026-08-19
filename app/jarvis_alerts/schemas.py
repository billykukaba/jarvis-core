from __future__ import annotations

from datetime import time
from enum import Enum

from pydantic import BaseModel, Field

from app.firebase_events.schemas import FunetEventType


class AlertDeliveryMode(str, Enum):
    VOICE = "voice"
    SILENT = "silent"
    DO_NOT_DISTURB = "do_not_disturb"


class JarvisAlertPreferences(BaseModel):
    voice_announcements_enabled: bool = True
    silent_mode: bool = False
    do_not_disturb: bool = False
    volume: float = Field(default=1.0, ge=0.0, le=1.0)
    quiet_hours_start: time | None = None
    quiet_hours_end: time | None = None
    enabled_alert_types: list[FunetEventType] = Field(
        default_factory=lambda: [
            FunetEventType.NEW_MESSAGE,
            FunetEventType.FUSION_INVITATION,
            FunetEventType.LIVE_JOIN_REQUEST,
            FunetEventType.INCOMING_CALL,
            FunetEventType.SECURITY_ALERT,
            FunetEventType.NEW_NOTIFICATION,
        ]
    )


class JarvisAnnouncement(BaseModel):
    text: str
    event_type: FunetEventType
    should_speak: bool = True
    includes_private_content: bool = False


class MessageWorkflowState(BaseModel):
    active_message_id: str | None = None
    sender_name: str | None = None
    message_loaded: bool = False
    pending_reply: str | None = None
    awaiting_confirmation: bool = False
    last_sent_message_id: str | None = None


class VoiceIntentResponse(BaseModel):
    action: str
    jarvis_message: str
    requires_confirmation: bool = False
    confirmation_prompt: str | None = None
    tts_text: str | None = None
    sent_message_id: str | None = None
    workflow: MessageWorkflowState
