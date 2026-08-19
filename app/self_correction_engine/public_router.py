"""Public Self Correction API — /v1/jarvis/correction/* (Étape 16)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import self_correction_engine

router = APIRouter(prefix="/v1/jarvis/correction", tags=["jarvis-correction-v1"])


class CorrectionRequest(BaseModel):
    userId: str
    text: str = ""
    kind: str = Field(default="general", examples=["ambiguous", "action_result", "feedback"])
    actionId: str | None = None
    success: bool | None = None
    errorCode: str | None = None
    detail: str | None = None
    confidence: float | None = None
    expected: str | None = None
    actual: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    consentStore: bool = False


class CorrectionAssistResponse(BaseModel):
    success: bool = True
    message: str = ""
    findings: list[dict[str, Any]] = Field(default_factory=list)
    severity: str | None = None
    status: str | None = None
    suggestions: list[str] = Field(default_factory=list)
    needsUserInput: bool = False
    correctedAction: str | None = None
    initialConfidence: float | None = None
    reevaluatedConfidence: float | None = None
    healthy: bool | None = None
    modules: dict[str, Any] = Field(default_factory=dict)
    recentErrors: list[dict[str, Any]] = Field(default_factory=list)
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> CorrectionAssistResponse:
    return CorrectionAssistResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        findings=list(data.get("findings") or []),
        severity=data.get("severity"),
        status=data.get("status"),
        suggestions=list(data.get("suggestions") or []),
        needsUserInput=bool(data.get("needsUserInput")),
        correctedAction=data.get("correctedAction"),
        initialConfidence=data.get("initialConfidence"),
        reevaluatedConfidence=data.get("reevaluatedConfidence"),
        healthy=data.get("healthy"),
        modules=dict(data.get("modules") or {}),
        recentErrors=list(data.get("recentErrors") or []),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/detect", response_model=CorrectionAssistResponse)
async def correction_detect(request: CorrectionRequest) -> CorrectionAssistResponse:
    return _resp(
        self_correction_engine.detect(
            user_id=request.userId,
            kind=request.kind,
            text=request.text,
            action=request.actionId,
            success=request.success,
            error_code=request.errorCode,
            detail=request.detail,
            confidence=request.confidence,
            expected=request.expected,
            actual=request.actual,
        )
    )


@router.post("/verify-before", response_model=CorrectionAssistResponse)
async def correction_verify_before(
    request: CorrectionRequest,
) -> CorrectionAssistResponse:
    data = self_correction_engine.verify_before(
        user_id=request.userId,
        action_id=str(request.actionId or ""),
        params=request.params,
        context=request.context,
        confidence=request.confidence,
    )
    return _resp(data)


@router.post("/verify-after", response_model=CorrectionAssistResponse)
async def correction_verify_after(
    request: CorrectionRequest,
) -> CorrectionAssistResponse:
    data = self_correction_engine.verify_after(
        user_id=request.userId,
        action_id=str(request.actionId or ""),
        success=bool(request.success),
        expected_result=request.expected,
        actual_result=request.actual,
        error_code=request.errorCode,
        detail=request.detail,
        initial_confidence=request.confidence,
    )
    return _resp(data)


@router.post("/recover", response_model=CorrectionAssistResponse)
async def correction_recover(request: CorrectionRequest) -> CorrectionAssistResponse:
    data = self_correction_engine.recover(
        user_id=request.userId,
        action_id=str(request.actionId or "UNKNOWN"),
        error_code=request.errorCode,
        detail=request.detail,
    )
    return _resp(data)


@router.post("/feedback", response_model=CorrectionAssistResponse)
async def correction_feedback(request: CorrectionRequest) -> CorrectionAssistResponse:
    return _resp(
        self_correction_engine.learn_from_feedback(
            user_id=request.userId,
            text=request.text,
            consent_store=request.consentStore,
        )
    )


@router.post("/diagnose", response_model=CorrectionAssistResponse)
async def correction_diagnose(request: CorrectionRequest) -> CorrectionAssistResponse:
    return _resp(self_correction_engine.diagnose(user_id=request.userId))


@router.post("/assist", response_model=CorrectionAssistResponse)
async def correction_assist(request: CorrectionRequest) -> CorrectionAssistResponse:
    """Route helper: feedback text → learn; else detect."""
    if request.text and (
        "quand je dis" in request.text.lower()
        or "je voulais" in request.text.lower()
        or request.kind == "feedback"
    ):
        return await correction_feedback(request)
    if request.success is False or request.errorCode:
        return await correction_verify_after(request)
    return await correction_detect(request)
