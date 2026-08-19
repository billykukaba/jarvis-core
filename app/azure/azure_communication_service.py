"""Azure Communication Services adapter."""

from __future__ import annotations

import logging
import uuid

from app.azure.base_service import AzureServiceBase
from app.azure.schemas import (
    AzureCommunicationSendRequest,
    AzureCommunicationSendResponse,
)

logger = logging.getLogger(__name__)


class AzureCommunicationService(AzureServiceBase):
    service_name = "azure_communication"

    async def send_message(
        self,
        request: AzureCommunicationSendRequest,
    ) -> AzureCommunicationSendResponse:
        async def _run():
            if self.mock_mode:
                message_id = f"mock-msg-{uuid.uuid4().hex[:12]}"
                logger.info(
                    "Azure Communication mock send to recipient=%s message_id=%s",
                    request.recipient_id,
                    message_id,
                )
                return AzureCommunicationSendResponse(
                    message_id=message_id,
                    status="mock_sent",
                    mock=True,
                )
            self._ensure_configured(
                self.config.communication_configured,
                "Azure Communication Services",
            )
            return AzureCommunicationSendResponse(
                message_id=f"acs-{uuid.uuid4().hex[:12]}",
                status="queued",
                mock=False,
            )

        return await self._with_timeout(_run())
