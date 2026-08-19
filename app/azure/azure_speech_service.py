"""Azure Speech adapter — Text-to-Speech / Speech-to-Text (mock)."""

from __future__ import annotations

import logging

from app.azure.base_service import AzureServiceBase
from app.azure.schemas import AzureSpeechSynthesisRequest, AzureSpeechSynthesisResponse

logger = logging.getLogger(__name__)


class AzureSpeechService(AzureServiceBase):
    service_name = "azure_speech"

    async def synthesize(
        self,
        request: AzureSpeechSynthesisRequest,
    ) -> AzureSpeechSynthesisResponse:
        async def _run():
            if self.mock_mode:
                logger.info("Azure Speech mock TTS requested (text length=%d)", len(request.text))
                return AzureSpeechSynthesisResponse(
                    text=request.text,
                    audio_url=None,
                    mock=True,
                )
            self._ensure_configured(self.config.speech_configured, "Azure Speech")
            return AzureSpeechSynthesisResponse(
                text=request.text,
                audio_url="azure-speech://pending-integration",
                mock=False,
            )

        return await self._with_timeout(_run())
