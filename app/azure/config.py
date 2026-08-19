"""Azure configuration — environment variables only, no real secrets in code."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool = True) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AzureConfig:
    mock_mode: bool
    request_timeout_seconds: float

    ai_endpoint: str | None
    ai_api_key: str | None

    speech_key: str | None
    speech_region: str | None

    translator_key: str | None
    translator_region: str | None

    vision_endpoint: str | None
    vision_key: str | None

    communication_connection_string: str | None

    @property
    def ai_configured(self) -> bool:
        return bool(self.ai_endpoint and self.ai_api_key)

    @property
    def speech_configured(self) -> bool:
        return bool(self.speech_key and self.speech_region)

    @property
    def translator_configured(self) -> bool:
        return bool(self.translator_key and self.translator_region)

    @property
    def vision_configured(self) -> bool:
        return bool(self.vision_endpoint and self.vision_key)

    @property
    def communication_configured(self) -> bool:
        return bool(self.communication_connection_string)


def get_azure_config() -> AzureConfig:
    return AzureConfig(
        mock_mode=_env_bool("AZURE_MOCK_MODE", default=True),
        request_timeout_seconds=float(os.getenv("AZURE_REQUEST_TIMEOUT_SECONDS", "15")),
        ai_endpoint=os.getenv("AZURE_AI_ENDPOINT"),
        ai_api_key=os.getenv("AZURE_AI_API_KEY"),
        speech_key=os.getenv("AZURE_SPEECH_KEY"),
        speech_region=os.getenv("AZURE_SPEECH_REGION"),
        translator_key=os.getenv("AZURE_TRANSLATOR_KEY"),
        translator_region=os.getenv("AZURE_TRANSLATOR_REGION"),
        vision_endpoint=os.getenv("AZURE_VISION_ENDPOINT"),
        vision_key=os.getenv("AZURE_VISION_KEY"),
        communication_connection_string=os.getenv(
            "AZURE_COMMUNICATION_CONNECTION_STRING"
        ),
    )
