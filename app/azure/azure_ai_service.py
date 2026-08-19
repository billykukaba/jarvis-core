"""Azure AI Foundry adapter — mock/local until Azure is connected."""

from __future__ import annotations

import logging
import re

from app.azure.base_service import AzureServiceBase
from app.azure.schemas import AzureAICompletionRequest, AzureAICompletionResponse

logger = logging.getLogger(__name__)


class AzureAIService(AzureServiceBase):
    service_name = "azure_ai_foundry"

    async def complete(self, request: AzureAICompletionRequest) -> AzureAICompletionResponse:
        async def _run():
            if self.mock_mode:
                return self._mock_complete(request)
            self._ensure_configured(self.config.ai_configured, "Azure AI Foundry")
            # Real Azure AI Foundry HTTP integration will be wired here.
            return AzureAICompletionResponse(
                reply="Azure AI Foundry connecté côté Jarvis Core.",
                intent=self._detect_intent(request.message),
                mock=False,
            )

        return await self._with_timeout(_run())

    def _mock_complete(self, request: AzureAICompletionRequest) -> AzureAICompletionResponse:
        logger.info("Azure AI mock completion (content redacted from logs)")
        intent = self._detect_intent(request.message)
        reply = (
            f"[Mock Azure AI] Intention détectée : {intent}. "
            "Réponse simulée prête pour FUNET."
        )
        return AzureAICompletionResponse(reply=reply, intent=intent, mock=True)

    @staticmethod
    def _detect_intent(message: str) -> str:
        lowered = message.lower().strip()
        if re.search(r"\b(réponds?|repond|envoie)\b", lowered):
            return "REPLY_TO_MESSAGE"
        if re.search(r"\b(lis|lire|lit)\b", lowered):
            return "READ_MESSAGE"
        if re.search(r"\b(oui|ouais|confirme|envoie)\b", lowered):
            return "CONFIRM_ACTION"
        return "GENERAL_CONVERSATION"
