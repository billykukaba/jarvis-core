"""Azure service registry — single entry point for Jarvis Core."""

from app.azure.azure_ai_service import AzureAIService
from app.azure.azure_communication_service import AzureCommunicationService
from app.azure.azure_speech_service import AzureSpeechService
from app.azure.azure_translator_service import AzureTranslatorService
from app.azure.azure_vision_service import AzureVisionService
from app.azure.config import get_azure_config
from app.azure.schemas import AzurePlatformStatusResponse, AzureServiceStatus


class AzureServiceRegistry:
    def __init__(self) -> None:
        config = get_azure_config()
        self.config = config
        self.ai = AzureAIService(config)
        self.speech = AzureSpeechService(config)
        self.translator = AzureTranslatorService(config)
        self.vision = AzureVisionService(config)
        self.communication = AzureCommunicationService(config)

    def platform_status(self) -> AzurePlatformStatusResponse:
        cfg = self.config
        return AzurePlatformStatusResponse(
            mock_mode=cfg.mock_mode,
            services=[
                AzureServiceStatus(
                    name="Azure AI Foundry",
                    mock_mode=cfg.mock_mode,
                    configured=cfg.ai_configured,
                    message="Mock actif" if cfg.mock_mode else "Prêt pour connexion",
                ),
                AzureServiceStatus(
                    name="Azure Speech",
                    mock_mode=cfg.mock_mode,
                    configured=cfg.speech_configured,
                    message="Mock actif" if cfg.mock_mode else "Prêt pour connexion",
                ),
                AzureServiceStatus(
                    name="Azure Translator",
                    mock_mode=cfg.mock_mode,
                    configured=cfg.translator_configured,
                    message="Mock actif" if cfg.mock_mode else "Prêt pour connexion",
                ),
                AzureServiceStatus(
                    name="Azure AI Vision",
                    mock_mode=cfg.mock_mode,
                    configured=cfg.vision_configured,
                    message="Mock actif" if cfg.mock_mode else "Prêt pour connexion",
                ),
                AzureServiceStatus(
                    name="Azure Communication Services",
                    mock_mode=cfg.mock_mode,
                    configured=cfg.communication_configured,
                    message="Mock actif" if cfg.mock_mode else "Prêt pour connexion",
                ),
            ],
        )


azure_registry = AzureServiceRegistry()
