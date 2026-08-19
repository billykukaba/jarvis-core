"""End-to-end mock alert + message workflow tests."""

import asyncio
import os

from httpx import ASGITransport, AsyncClient

from app.firebase_events.mock_events import mock_new_message_event
from app.jarvis_alerts.notification_orchestrator import notification_orchestrator
from app.main import app

USER_ID = "test-user"


def test_new_message_announcement_without_content():
    os.environ["AZURE_MOCK_MODE"] = "true"

    async def _run():
        event = mock_new_message_event(user_id=USER_ID)
        return await notification_orchestrator.handle_event(event)

    announcement = asyncio.run(_run())
    assert announcement is not None
    assert "Billy" in announcement.text
    assert "nouveau message" in announcement.text.lower()
    assert announcement.includes_private_content is False


def test_message_read_reply_confirm_pipeline():
    os.environ["AZURE_MOCK_MODE"] = "true"

    async def _run():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            trigger = await client.post(
                "/jarvis-alerts/mock/event",
                json={"scenario": "NEW_MESSAGE", "user_id": USER_ID},
            )
            read = await client.post(
                f"/jarvis-alerts/{USER_ID}/process-voice",
                json={"utterance": "Lis le message"},
            )
            draft = await client.post(
                f"/jarvis-alerts/{USER_ID}/process-voice",
                json={"utterance": "Réponds-lui que je vais arriver"},
            )
            confirm = await client.post(
                f"/jarvis-alerts/{USER_ID}/process-voice",
                json={"utterance": "Oui"},
            )
            return trigger, read, draft, confirm

    trigger, read, draft, confirm = asyncio.run(_run())

    assert trigger.status_code == 200
    assert trigger.json()["announcement"]["includes_private_content"] is False

    assert read.status_code == 200
    read_payload = read.json()
    assert read_payload["action"] == "READ_MESSAGE"
    assert "Fusion" in read_payload["jarvis_message"]

    assert draft.status_code == 200
    draft_payload = draft.json()
    assert draft_payload["requires_confirmation"] is True
    assert "je vais arriver" in draft_payload["confirmation_prompt"].lower()

    assert confirm.status_code == 200
    confirm_payload = confirm.json()
    assert confirm_payload["action"] == "REPLY_SENT"
    assert confirm_payload["sent_message_id"] is not None
