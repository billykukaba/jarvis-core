"""Shared base for Azure service adapters."""

from __future__ import annotations

import asyncio
import logging
from abc import ABC

from app.azure.config import AzureConfig, get_azure_config

logger = logging.getLogger(__name__)


class AzureServiceError(Exception):
    """Base Azure service error."""


class AzureServiceTimeoutError(AzureServiceError):
    """Raised when an Azure call exceeds the configured timeout."""


class AzureServiceNotConfiguredError(AzureServiceError):
    """Raised when a real Azure call is attempted without credentials."""


class AzureServiceBase(ABC):
    service_name: str = "azure_service"

    def __init__(self, config: AzureConfig | None = None) -> None:
        self._config = config or get_azure_config()

    @property
    def mock_mode(self) -> bool:
        return self._config.mock_mode

    @property
    def config(self) -> AzureConfig:
        return self._config

    async def _with_timeout(self, coro, timeout_seconds: float | None = None):
        timeout = timeout_seconds or self._config.request_timeout_seconds
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError as exc:
            logger.error("%s timed out after %.1fs", self.service_name, timeout)
            raise AzureServiceTimeoutError(
                f"{self.service_name} timed out after {timeout}s"
            ) from exc

    def _ensure_configured(self, configured: bool, service_label: str) -> None:
        if self.mock_mode:
            return
        if not configured:
            logger.warning("%s is not configured", service_label)
            raise AzureServiceNotConfiguredError(
                f"{service_label} is not configured. Set AZURE_MOCK_MODE=true "
                "for local simulation or provide Azure credentials."
            )
