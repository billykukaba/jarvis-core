"""Action contracts — structured, host-agnostic, extensible."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ActionCategory(str, Enum):
    navigation = "navigation"
    home = "home"
    flow = "flow"
    messaging = "messaging"
    publications = "publications"
    search = "search"
    profile = "profile"
    settings = "settings"
    notifications = "notifications"
    fusion = "fusion"
    system = "system"
    meta = "meta"


class ActionErrorCode(str, Enum):
    missing_param = "MISSING_PARAM"
    ambiguous = "AMBIGUOUS"
    unauthorized = "UNAUTHORIZED"
    unknown_action = "UNKNOWN_ACTION"
    validation_failed = "VALIDATION_FAILED"
    host_failed = "HOST_FAILED"
    cancelled = "CANCELLED"
    incomplete = "INCOMPLETE"


class ActionParamSpec(BaseModel):
    name: str
    type: str = "string"
    required: bool = True
    prompt: str = ""
    description: str = ""


class ActionSpec(BaseModel):
    """One registerable action — never tied to a Flutter page widget."""

    id: str = Field(..., examples=["OPEN_HOME"])
    name: str
    description: str = ""
    category: ActionCategory = ActionCategory.navigation
    synonyms: tuple[str, ...] = ()
    patterns: tuple[str, ...] = ()
    params: tuple[ActionParamSpec, ...] = ()
    permissions: tuple[str, ...] = ("authenticated",)
    requires_confirmation: bool = False
    expected_result: str = "host_ui_updated"
    error_codes: tuple[str, ...] = (
        ActionErrorCode.missing_param.value,
        ActionErrorCode.unauthorized.value,
        ActionErrorCode.host_failed.value,
    )
    confirm_message: str = ""
    host: str = "funet"
    enabled: bool = True


class ActionResolveRequest(BaseModel):
    userId: str
    text: str = ""
    actionId: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    source: str = "funet_voice"


class ActionResultReport(BaseModel):
    userId: str
    actionId: str
    success: bool = True
    errorCode: str | None = None
    detail: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class ActionCatalogItem(BaseModel):
    id: str
    name: str
    description: str
    category: ActionCategory
    requiresConfirmation: bool
    params: list[dict[str, Any]] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
    expectedResult: str
    synonyms: list[str] = Field(default_factory=list)


class ActionEnvelopeResponse(BaseModel):
    """Clean decision envelope for FUNET execution."""

    success: bool
    action: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False
    errorCode: str | None = None
    category: str | None = None
    latencyMs: int | None = None


class UnderstandingAnalyzeRequest(BaseModel):
    userId: str
    text: str = ""
    source: str = "funet_voice"
    context: dict[str, Any] = Field(default_factory=dict)


class UnderstandingLearnRequest(BaseModel):
    userId: str
    alias: str
    target: str
    consentStore: bool = False


class UnderstandingAssistResponse(BaseModel):
    success: bool = True
    message: str = ""
    originalText: str = ""
    normalizedText: str = ""
    correctedText: str = ""
    confidence: float | None = None
    confidenceLevel: str = "high"
    intentHints: list[str] = Field(default_factory=list)
    corrections: list[str] = Field(default_factory=list)
    needsClarification: bool = False
    clarification: str = ""
    contextResolved: bool = False
    action: str | None = None
    requiresConfirmation: bool = False
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class IntentAnalyzeRequest(BaseModel):
    userId: str
    text: str = ""
    source: str = "funet_voice"
    context: dict[str, Any] = Field(default_factory=dict)


class IntentLearnRequest(BaseModel):
    userId: str
    alias: str = ""
    target: str = ""
    text: str = ""  # optional full correction phrase
    consentStore: bool = False


class IntentAssistResponse(BaseModel):
    success: bool = True
    message: str = ""
    intents: list[dict[str, Any]] = Field(default_factory=list)
    primaryIntent: dict[str, Any] = Field(default_factory=dict)
    plan: list[dict[str, Any]] = Field(default_factory=list)
    confidence: float | None = None
    confidenceLevel: str = "high"
    needsClarification: bool = False
    clarification: str = ""
    multiIntent: bool = False
    action: str | None = None
    requiresConfirmation: bool = False
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
