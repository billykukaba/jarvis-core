"""Firebase event abstraction — prepared for future integration, mock-only for now."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field


class FunetEventType(str, Enum):
    NEW_MESSAGE = "NEW_MESSAGE"
    NEW_NOTIFICATION = "NEW_NOTIFICATION"
    FUSION_INVITATION = "FUSION_INVITATION"
    LIVE_JOIN_REQUEST = "LIVE_JOIN_REQUEST"
    INCOMING_CALL = "INCOMING_CALL"
    SECURITY_ALERT = "SECURITY_ALERT"


class FunetEventPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    IMPORTANT = "important"
    CRITICAL = "critical"


class FunetEvent(BaseModel):
    event_type: FunetEventType = Field(alias="eventType")
    user_id: str = Field(alias="userId")
    sender_id: str | None = Field(default=None, alias="senderId")
    sender_name: str | None = Field(default=None, alias="senderName")
    message_id: str | None = Field(default=None, alias="messageId")
    priority: FunetEventPriority = FunetEventPriority.NORMAL
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict = Field(default_factory=dict)

    model_config = {"populate_by_name": True}

    @property
    def is_auto_announcement_eligible(self) -> bool:
        if self.event_type == FunetEventType.NEW_MESSAGE:
            return self.priority in {
                FunetEventPriority.IMPORTANT,
                FunetEventPriority.CRITICAL,
            }
        return self.event_type in {
            FunetEventType.FUSION_INVITATION,
            FunetEventType.LIVE_JOIN_REQUEST,
            FunetEventType.INCOMING_CALL,
            FunetEventType.SECURITY_ALERT,
            FunetEventType.NEW_NOTIFICATION,
        }
