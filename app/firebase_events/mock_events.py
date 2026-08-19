"""Mock Firebase events for local pipeline testing."""

from __future__ import annotations

from datetime import UTC, datetime

from app.firebase_events.schemas import FunetEvent, FunetEventPriority, FunetEventType

MOCK_MESSAGE_CONTENT = {
    "msg-billy-001": "Salut ! On se voit en Fusion ce soir ?",
}


def mock_new_message_event(user_id: str = "current-user") -> FunetEvent:
    return FunetEvent(
        eventType=FunetEventType.NEW_MESSAGE,
        userId=user_id,
        senderId="billy-k",
        senderName="Billy",
        messageId="msg-billy-001",
        priority=FunetEventPriority.IMPORTANT,
        timestamp=datetime.now(UTC),
        metadata={"channel": "secure"},
    )


def mock_fusion_invitation_event(user_id: str = "current-user") -> FunetEvent:
    return FunetEvent(
        eventType=FunetEventType.FUSION_INVITATION,
        userId=user_id,
        senderId="billy-k",
        senderName="Billy",
        priority=FunetEventPriority.IMPORTANT,
        timestamp=datetime.now(UTC),
        metadata={"fusionId": "fusion-mock-001"},
    )


def mock_live_join_request_event(user_id: str = "current-user") -> FunetEvent:
    return FunetEvent(
        eventType=FunetEventType.LIVE_JOIN_REQUEST,
        userId=user_id,
        senderId="viewer-42",
        senderName="Sarah",
        priority=FunetEventPriority.IMPORTANT,
        timestamp=datetime.now(UTC),
        metadata={"liveId": "live-01"},
    )


def mock_security_alert_event(user_id: str = "current-user") -> FunetEvent:
    return FunetEvent(
        eventType=FunetEventType.SECURITY_ALERT,
        userId=user_id,
        priority=FunetEventPriority.CRITICAL,
        timestamp=datetime.now(UTC),
        metadata={"reason": "new_login"},
    )
