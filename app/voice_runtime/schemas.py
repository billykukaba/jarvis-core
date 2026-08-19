"""Voice session phases and public schemas."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class VoicePhase(str, Enum):
    idle = "idle"
    standby = "standby"  # always-on prepared / low power
    listening = "listening"
    processing = "processing"
    speaking = "speaking"
    clarifying = "clarifying"
    stopped = "stopped"


class VoiceSessionStartRequest(BaseModel):
    userId: str
    locale: str | None = Field(default="fr_FR")
    alwaysOnPrepared: bool = Field(
        default=False,
        description="Prepare always-on architecture without consuming resources.",
    )


class VoiceUtteranceRequest(BaseModel):
    text: str = Field(..., examples=["Ouvre Flow", "Hey Jarvis"])
    context: dict[str, Any] = Field(default_factory=dict)
    source: str = Field(default="funet_voice")
    locale: str | None = None


class VoiceWakeCheckRequest(BaseModel):
    text: str = Field(..., examples=["Hey Jarvis", "ouvre chat"])


class VoiceSttRequest(BaseModel):
    """Cloud STT — host may send transcript hint or mock audio metadata."""

    transcriptHint: str | None = Field(
        default=None,
        description="Device STT result when available (preferred low-latency path).",
    )
    audioBase64: str | None = None
    locale: str = "fr-FR"
    accentHint: str | None = Field(default=None, examples=["fr-CD", "fr-FR"])


class VoiceTtsRequest(BaseModel):
    text: str
    voice: str = "fr-FR-DeniseNeural"
    interruptible: bool = True


class VoiceDirectives(BaseModel):
    """Instructions for the host voice loop — never silent when speak=True."""

    phase: VoicePhase = VoicePhase.speaking
    speak: bool = True
    listenAfter: bool = True
    neverSilent: bool = True
    interruptible: bool = True
    wakeDetected: bool = False
    latencyHintMs: int | None = None


class VoiceSessionResponse(BaseModel):
    success: bool = True
    sessionId: str
    userId: str
    phase: VoicePhase
    alwaysOnPrepared: bool = False
    message: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)


class VoiceTurnResponse(BaseModel):
    success: bool
    sessionId: str
    action: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False
    voice: VoiceDirectives
