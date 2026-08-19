"""Azure AI Vision adapter."""

from __future__ import annotations

import logging

from app.azure.base_service import AzureServiceBase
from app.azure.schemas import AzureVisionAnalysisRequest, AzureVisionAnalysisResponse

logger = logging.getLogger(__name__)


class AzureVisionService(AzureServiceBase):
    service_name = "azure_vision"

    async def analyze(
        self,
        request: AzureVisionAnalysisRequest,
    ) -> AzureVisionAnalysisResponse:
        async def _run():
            if self.mock_mode:
                logger.info("Azure Vision mock analysis requested")
                return AzureVisionAnalysisResponse(
                    description="Analyse visuelle simulée — aucune image transmise aux logs.",
                    mock=True,
                )
            self._ensure_configured(self.config.vision_configured, "Azure AI Vision")
            return AzureVisionAnalysisResponse(
                description="Azure AI Vision connecté.",
                mock=False,
            )

        return await self._with_timeout(_run())
