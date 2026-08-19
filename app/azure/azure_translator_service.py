"""Azure Translator adapter."""

from __future__ import annotations

import logging

from app.azure.base_service import AzureServiceBase
from app.azure.schemas import AzureTranslationRequest, AzureTranslationResponse

logger = logging.getLogger(__name__)


class AzureTranslatorService(AzureServiceBase):
    service_name = "azure_translator"

    async def translate(
        self,
        request: AzureTranslationRequest,
    ) -> AzureTranslationResponse:
        async def _run():
            if self.mock_mode:
                logger.info(
                    "Azure Translator mock (%s chars → %s)",
                    len(request.text),
                    request.target_language,
                )
                return AzureTranslationResponse(
                    translated_text=f"[Mock {request.target_language}] {request.text}",
                    mock=True,
                )
            self._ensure_configured(
                self.config.translator_configured,
                "Azure Translator",
            )
            return AzureTranslationResponse(
                translated_text=request.text,
                mock=False,
            )

        return await self._with_timeout(_run())
