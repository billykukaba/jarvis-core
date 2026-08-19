from pydantic import BaseModel, Field


class AzureServiceStatus(BaseModel):
    name: str
    mock_mode: bool
    configured: bool
    message: str


class AzurePlatformStatusResponse(BaseModel):
    mock_mode: bool
    services: list[AzureServiceStatus]


class AzureAICompletionRequest(BaseModel):
    message: str
    context: dict = Field(default_factory=dict)


class AzureAICompletionResponse(BaseModel):
    reply: str
    intent: str | None = None
    mock: bool = True


class AzureSpeechSynthesisRequest(BaseModel):
    text: str
    voice: str = "fr-FR-DeniseNeural"


class AzureSpeechSynthesisResponse(BaseModel):
    text: str
    audio_url: str | None = None
    mock: bool = True


class AzureTranslationRequest(BaseModel):
    text: str
    target_language: str = "fr"


class AzureTranslationResponse(BaseModel):
    translated_text: str
    mock: bool = True


class AzureVisionAnalysisRequest(BaseModel):
    image_url: str | None = None
    image_base64: str | None = None


class AzureVisionAnalysisResponse(BaseModel):
    description: str
    mock: bool = True


class AzureCommunicationSendRequest(BaseModel):
    recipient_id: str
    message: str


class AzureCommunicationSendResponse(BaseModel):
    message_id: str
    status: str
    mock: bool = True
