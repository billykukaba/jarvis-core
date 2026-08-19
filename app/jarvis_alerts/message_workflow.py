"""Message read / reply workflow with explicit consent and confirmation."""

from __future__ import annotations

import logging
import re

from app.azure.registry import azure_registry
from app.azure.schemas import (
    AzureAICompletionRequest,
    AzureCommunicationSendRequest,
    AzureSpeechSynthesisRequest,
)
from app.firebase_events.mock_events import MOCK_MESSAGE_CONTENT
from app.jarvis_alerts.schemas import MessageWorkflowState, VoiceIntentResponse

logger = logging.getLogger(__name__)

READ_PATTERNS = (
    r"\b(lis[- ]?le|lis[- ]?la|lis le message|lire le message)\b",
)
REPLY_PATTERNS = (
    r"(?:réponds?[- ]?(?:lui|leur|à)|repond(?:s)?[- ]?(?:lui|leur|à))\s*(?:que\s*)?(.+)",
    r"(?:envoie[- ]?(?:lui|leur))\s*(?:que\s*)?(.+)",
)
CONFIRM_PATTERNS = (r"\b(oui|ouais|confirme|envoie|d'accord|ok)\b",)
DENY_PATTERNS = (r"\b(non|annule|stop|pas maintenant)\b",)


class MessageWorkflow:
    def __init__(self) -> None:
        self._states: dict[str, MessageWorkflowState] = {}

    def get_state(self, user_id: str) -> MessageWorkflowState:
        return self._states.setdefault(user_id, MessageWorkflowState())

    def bind_message(
        self,
        user_id: str,
        *,
        message_id: str,
        sender_name: str,
    ) -> MessageWorkflowState:
        state = self.get_state(user_id)
        state.active_message_id = message_id
        state.sender_name = sender_name
        state.message_loaded = False
        state.pending_reply = None
        state.awaiting_confirmation = False
        self._states[user_id] = state
        return state

    async def process_voice(
        self,
        user_id: str,
        utterance: str,
    ) -> VoiceIntentResponse:
        state = self.get_state(user_id)
        lowered = utterance.lower().strip()

        ai = await azure_registry.ai.complete(
            AzureAICompletionRequest(message=utterance, context={"user_id": user_id})
        )

        if state.awaiting_confirmation:
            return await self._handle_confirmation(user_id, lowered, state)

        if self._matches(lowered, READ_PATTERNS):
            return await self._read_message(user_id, state)

        reply_text = self._extract_reply_text(lowered)
        if reply_text:
            return await self._prepare_reply(user_id, reply_text, state, ai.intent)

        return VoiceIntentResponse(
            action="UNKNOWN",
            jarvis_message=(
                "Je peux annoncer un message, le lire sur demande, "
                "ou préparer une réponse avec confirmation."
            ),
            workflow=state,
        )

    async def _read_message(
        self,
        user_id: str,
        state: MessageWorkflowState,
    ) -> VoiceIntentResponse:
        if not state.active_message_id:
            return VoiceIntentResponse(
                action="READ_MESSAGE",
                jarvis_message="Aucun message actif à lire pour le moment.",
                workflow=state,
            )

        content = MOCK_MESSAGE_CONTENT.get(
            state.active_message_id,
            "Message mock indisponible.",
        )
        state.message_loaded = True
        self._states[user_id] = state

        tts = await azure_registry.speech.synthesize(
            AzureSpeechSynthesisRequest(text=content)
        )

        logger.info(
            "Message read authorized user=%s message_id=%s (content not logged)",
            user_id,
            state.active_message_id,
        )
        return VoiceIntentResponse(
            action="READ_MESSAGE",
            jarvis_message=f"Message de {state.sender_name or 'contact'} : {content}",
            tts_text=tts.text,
            workflow=state,
        )

    async def _prepare_reply(
        self,
        user_id: str,
        reply_text: str,
        state: MessageWorkflowState,
        intent: str | None,
    ) -> VoiceIntentResponse:
        if not state.active_message_id:
            return VoiceIntentResponse(
                action="REPLY_TO_MESSAGE",
                jarvis_message=(
                    "Aucun message actif. Dis-moi d'abord quel message traiter."
                ),
                workflow=state,
            )

        cleaned = reply_text.strip().rstrip(".")
        state.pending_reply = cleaned
        state.awaiting_confirmation = True
        self._states[user_id] = state

        prompt = f"Veux-tu que j'envoie : {cleaned} ?"
        logger.info(
            "Reply draft prepared user=%s intent=%s (content not logged)",
            user_id,
            intent or "REPLY_TO_MESSAGE",
        )
        return VoiceIntentResponse(
            action="REPLY_TO_MESSAGE",
            jarvis_message=prompt,
            requires_confirmation=True,
            confirmation_prompt=prompt,
            workflow=state,
        )

    async def _handle_confirmation(
        self,
        user_id: str,
        lowered: str,
        state: MessageWorkflowState,
    ) -> VoiceIntentResponse:
        if self._matches(lowered, DENY_PATTERNS):
            state.pending_reply = None
            state.awaiting_confirmation = False
            self._states[user_id] = state
            return VoiceIntentResponse(
                action="REPLY_CANCELLED",
                jarvis_message="D'accord, je n'envoie rien.",
                workflow=state,
            )

        if not self._matches(lowered, CONFIRM_PATTERNS):
            return VoiceIntentResponse(
                action="CONFIRMATION_REQUIRED",
                jarvis_message="Dis « Oui » pour envoyer ou « Non » pour annuler.",
                requires_confirmation=True,
                confirmation_prompt=f"Veux-tu que j'envoie : {state.pending_reply} ?",
                workflow=state,
            )

        reply = state.pending_reply or ""
        send = await azure_registry.communication.send_message(
            AzureCommunicationSendRequest(
                recipient_id=state.sender_name or "unknown",
                message=reply,
            )
        )
        state.awaiting_confirmation = False
        state.pending_reply = None
        state.last_sent_message_id = send.message_id
        self._states[user_id] = state

        logger.info(
            "Mock message sent user=%s message_id=%s",
            user_id,
            send.message_id,
        )
        return VoiceIntentResponse(
            action="REPLY_SENT",
            jarvis_message="Message envoyé.",
            sent_message_id=send.message_id,
            workflow=state,
        )

    @staticmethod
    def _matches(text: str, patterns: tuple[str, ...]) -> bool:
        return any(re.search(pattern, text) for pattern in patterns)

    @staticmethod
    def _extract_reply_text(text: str) -> str | None:
        for pattern in REPLY_PATTERNS:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None


message_workflow = MessageWorkflow()
