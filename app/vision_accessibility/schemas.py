"""Vision & Accessibility public schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class VisionMediaHint(BaseModel):
    """Host-authorized media metadata — never include private binary in logs."""

    kind: str = Field(default="image", examples=["image", "video", "document", "screenshot"])
    name: str | None = None
    mime: str | None = None
    width: int | None = None
    height: int | None = None
    durationSeconds: float | None = None
    meta: dict[str, Any] = Field(default_factory=dict)


class VisionRequest(BaseModel):
    userId: str
    question: str = ""
    surface: str = Field(default="post", examples=["post", "chat", "story", "accessibility"])
    mediaType: str = Field(default="image", examples=["image", "video", "document", "screenshot", "camera"])
    mediaHints: list[str] = Field(default_factory=list)
    media: list[VisionMediaHint] = Field(default_factory=list)
    locale: str = "fr_FR"
    consentAnalyze: bool = False
    accessibilityMode: bool = False
    context: dict[str, Any] = Field(default_factory=dict)


class VisionAssistResponse(BaseModel):
    success: bool = True
    message: str = ""
    description: str | None = None
    ocrText: str | None = None
    altText: str | None = None
    captions: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    explain: list[str] = Field(default_factory=list)
    scene: dict[str, Any] = Field(default_factory=dict)
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class VisionFeedbackRequest(BaseModel):
    userId: str
    kind: str = Field(..., examples=["analyze", "ocr", "alt_text", "accessibility"])
    accepted: bool = False
    suggestion: str | None = None
    consentPersonalize: bool = False
