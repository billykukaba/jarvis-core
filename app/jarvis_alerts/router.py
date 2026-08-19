from fastapi import APIRouter

from app.firebase_events.mock_events import (
    mock_fusion_invitation_event,
    mock_live_join_request_event,
    mock_new_message_event,
    mock_security_alert_event,
)
from app.firebase_events.schemas import FunetEvent
from app.jarvis_alerts.message_workflow import message_workflow
from app.jarvis_alerts.notification_orchestrator import notification_orchestrator
from app.jarvis_alerts.schemas import (
    JarvisAlertPreferences,
    JarvisAnnouncement,
    MessageWorkflowState,
    VoiceIntentResponse,
)
from pydantic import BaseModel, Field

router = APIRouter(tags=["jarvis-alerts"])


class MockEventRequest(BaseModel):
    scenario: str = Field(
        default="NEW_MESSAGE",
        description="NEW_MESSAGE | FUSION_INVITATION | LIVE_JOIN_REQUEST | SECURITY_ALERT",
    )
    user_id: str = "current-user"


class MockEventResponse(BaseModel):
    event: FunetEvent
    announcement: JarvisAnnouncement | None


class ProcessVoiceRequest(BaseModel):
    utterance: str


@router.get("/jarvis-alerts/{user_id}/preferences", response_model=JarvisAlertPreferences)
async def get_alert_preferences(user_id: str) -> JarvisAlertPreferences:
    return notification_orchestrator.get_preferences(user_id)


@router.put("/jarvis-alerts/{user_id}/preferences", response_model=JarvisAlertPreferences)
async def update_alert_preferences(
    user_id: str,
    preferences: JarvisAlertPreferences,
) -> JarvisAlertPreferences:
    return notification_orchestrator.update_preferences(user_id, preferences)


@router.get(
    "/jarvis-alerts/{user_id}/workflow",
    response_model=MessageWorkflowState,
)
async def get_workflow_state(user_id: str) -> MessageWorkflowState:
    return message_workflow.get_state(user_id)


@router.post("/jarvis-alerts/mock/event", response_model=MockEventResponse)
async def trigger_mock_event(request: MockEventRequest) -> MockEventResponse:
    """Simulate a future Firebase event without connecting Firebase."""
    builders = {
        "NEW_MESSAGE": mock_new_message_event,
        "FUSION_INVITATION": mock_fusion_invitation_event,
        "LIVE_JOIN_REQUEST": mock_live_join_request_event,
        "SECURITY_ALERT": mock_security_alert_event,
    }
    builder = builders.get(request.scenario.upper(), mock_new_message_event)
    event = builder(user_id=request.user_id)
    announcement = await notification_orchestrator.handle_event(event)
    return MockEventResponse(event=event, announcement=announcement)


@router.post(
    "/jarvis-alerts/{user_id}/process-voice",
    response_model=VoiceIntentResponse,
)
async def process_voice_intent(
    user_id: str,
    request: ProcessVoiceRequest,
) -> VoiceIntentResponse:
    """Mock voice pipeline: read message, draft reply, confirm send."""
    return await message_workflow.process_voice(user_id, request.utterance)
