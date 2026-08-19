from fastapi import APIRouter

from app.azure.registry import azure_registry
from app.azure.schemas import (
    AzureAICompletionRequest,
    AzureAICompletionResponse,
    AzureCommunicationSendRequest,
    AzureCommunicationSendResponse,
    AzurePlatformStatusResponse,
    AzureSpeechSynthesisRequest,
    AzureSpeechSynthesisResponse,
    AzureTranslationRequest,
    AzureTranslationResponse,
    AzureVisionAnalysisRequest,
    AzureVisionAnalysisResponse,
)

router = APIRouter(tags=["azure"])


@router.get("/azure/status", response_model=AzurePlatformStatusResponse)
async def azure_status() -> AzurePlatformStatusResponse:
    """Platform status — no secrets exposed."""
    return azure_registry.platform_status()


@router.post("/azure/mock/ai/complete", response_model=AzureAICompletionResponse)
async def azure_mock_ai_complete(
    request: AzureAICompletionRequest,
) -> AzureAICompletionResponse:
    return await azure_registry.ai.complete(request)


@router.post("/azure/mock/speech/synthesize", response_model=AzureSpeechSynthesisResponse)
async def azure_mock_speech_synthesize(
    request: AzureSpeechSynthesisRequest,
) -> AzureSpeechSynthesisResponse:
    return await azure_registry.speech.synthesize(request)


@router.post("/azure/mock/translator/translate", response_model=AzureTranslationResponse)
async def azure_mock_translator_translate(
    request: AzureTranslationRequest,
) -> AzureTranslationResponse:
    return await azure_registry.translator.translate(request)


@router.post("/azure/mock/vision/analyze", response_model=AzureVisionAnalysisResponse)
async def azure_mock_vision_analyze(
    request: AzureVisionAnalysisRequest,
) -> AzureVisionAnalysisResponse:
    return await azure_registry.vision.analyze(request)


@router.post(
    "/azure/mock/communication/send",
    response_model=AzureCommunicationSendResponse,
)
async def azure_mock_communication_send(
    request: AzureCommunicationSendRequest,
) -> AzureCommunicationSendResponse:
    return await azure_registry.communication.send_message(request)
