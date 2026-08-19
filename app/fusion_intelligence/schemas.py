"""Fusion Intelligence public schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FusionParticipant(BaseModel):
    id: str | None = None
    displayName: str
    role: str = Field(default="participant", examples=["host", "participant", "guest"])


class FusionSessionRequest(BaseModel):
    userId: str
    sessionId: str = Field(default="", examples=["fus_abc123"])
    surface: str = Field(default="fusion", examples=["fusion", "live_fusion"])
    mode: str = Field(default="video", examples=["video", "audio"])
    phase: str = Field(
        default="live",
        examples=["setup", "live", "ended"],
    )
    participants: list[FusionParticipant] = Field(default_factory=list)
    durationSeconds: int = 0
    highlights: list[str] = Field(default_factory=list)
    transcriptSnippet: str = ""
    question: str = ""
    locale: str = "fr_FR"
    targetLocale: str | None = None
    consentPersist: bool = Field(
        default=False,
        description="Required True to store summary/notes. Default ephemeral.",
    )
    context: dict[str, Any] = Field(default_factory=dict)


class FusionAssistResponse(BaseModel):
    success: bool = True
    message: str = ""
    suggestions: list[str] = Field(default_factory=list)
    summary: str | None = None
    translations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    session: dict[str, Any] = Field(default_factory=dict)
    ephemeral: bool = True
    autoApplied: bool = False
    consentRequired: bool = False
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class FusionFeedbackRequest(BaseModel):
    userId: str
    sessionId: str = ""
    kind: str = Field(..., examples=["assist", "summary", "translate", "collaborate"])
    accepted: bool = False
    suggestion: str | None = None
    consentPersist: bool = False
