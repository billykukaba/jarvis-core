"""Tests for Azure mock architecture."""

import asyncio
import os

from httpx import ASGITransport, AsyncClient

from app.azure.registry import azure_registry
from app.azure.schemas import AzureAICompletionRequest
from app.main import app


def test_azure_status_endpoint():
    async def _run():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/azure/status")

    response = asyncio.run(_run())
    assert response.status_code == 200
    payload = response.json()
    assert payload["mock_mode"] is True
    assert len(payload["services"]) == 5


def test_azure_ai_mock_complete():
    os.environ["AZURE_MOCK_MODE"] = "true"
    result = asyncio.run(
        azure_registry.ai.complete(
            AzureAICompletionRequest(message="réponds-lui que je vais arriver")
        )
    )
    assert result.mock is True
    assert result.intent == "REPLY_TO_MESSAGE"


def test_app_imports_without_gemini():
    import app.main as main_module

    source = open(main_module.__file__, encoding="utf-8").read()
    assert "gemini" not in source.lower()


def test_app_starts():
    from app.main import app as fastapi_app

    assert fastapi_app.title == "JARVIS CORE"
