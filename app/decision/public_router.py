"""Public Decision Assistant API — /v1/jarvis/decision/* (Étape 17)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import decision_engine

router = APIRouter(prefix="/v1/jarvis/decision", tags=["jarvis-decision-v1"])


class DecisionAssistRequest(BaseModel):
    userId: str
    text: str = ""
    optionId: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    consentStore: bool = False


class DecisionAssistResponse(BaseModel):
    success: bool = True
    message: str = ""
    domain: str | None = None
    options: list[dict[str, Any]] = Field(default_factory=list)
    recommendation: dict[str, Any] | None = None
    option: dict[str, Any] | None = None
    choice: dict[str, Any] | None = None
    explanation: dict[str, Any] | None = None
    pros: list[str] = Field(default_factory=list)
    cons: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    confidence: float | None = None
    confidenceLevel: str | None = None
    history: list[dict[str, Any]] = Field(default_factory=list)
    suggestedAction: str | None = None
    requiresConfirmation: bool = False
    needsUserChoice: bool = True
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> DecisionAssistResponse:
    return DecisionAssistResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        domain=data.get("domain"),
        options=list(data.get("options") or []),
        recommendation=data.get("recommendation"),
        option=data.get("option"),
        choice=data.get("choice"),
        explanation=data.get("explanation"),
        pros=list(data.get("pros") or []),
        cons=list(data.get("cons") or []),
        risks=list(data.get("risks") or []),
        confidence=data.get("confidence"),
        confidenceLevel=data.get("confidenceLevel"),
        history=list(data.get("history") or []),
        suggestedAction=data.get("suggestedAction"),
        requiresConfirmation=bool(data.get("requiresConfirmation")),
        needsUserChoice=bool(data.get("needsUserChoice", True)),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/analyze", response_model=DecisionAssistResponse)
async def decision_analyze(request: DecisionAssistRequest) -> DecisionAssistResponse:
    return _resp(
        decision_engine.analyze(
            user_id=request.userId,
            text=request.text,
            context=request.context,
        )
    )


@router.post("/options", response_model=DecisionAssistResponse)
async def decision_options(request: DecisionAssistRequest) -> DecisionAssistResponse:
    return _resp(
        decision_engine.options(
            user_id=request.userId,
            text=request.text,
            context=request.context,
        )
    )


@router.post("/consequences", response_model=DecisionAssistResponse)
async def decision_consequences(
    request: DecisionAssistRequest,
) -> DecisionAssistResponse:
    return _resp(
        decision_engine.consequences(
            user_id=request.userId,
            text=request.text,
            option_id=request.optionId,
            context=request.context,
        )
    )


@router.post("/recommend", response_model=DecisionAssistResponse)
async def decision_recommend(
    request: DecisionAssistRequest,
) -> DecisionAssistResponse:
    return _resp(
        decision_engine.recommend(
            user_id=request.userId,
            text=request.text,
            context=request.context,
        )
    )


@router.post("/explain", response_model=DecisionAssistResponse)
async def decision_explain(request: DecisionAssistRequest) -> DecisionAssistResponse:
    return _resp(
        decision_engine.explain(
            user_id=request.userId,
            text=request.text,
            option_id=request.optionId,
            context=request.context,
        )
    )


@router.post("/choose", response_model=DecisionAssistResponse)
async def decision_choose(request: DecisionAssistRequest) -> DecisionAssistResponse:
    return _resp(
        decision_engine.choose(
            user_id=request.userId,
            option_id=str(request.optionId or ""),
            text=request.text,
            consent_store=request.consentStore,
            context=request.context,
        )
    )


@router.post("/history", response_model=DecisionAssistResponse)
async def decision_history(request: DecisionAssistRequest) -> DecisionAssistResponse:
    return _resp(
        decision_engine.history(
            user_id=request.userId,
            consent_store=request.consentStore,
        )
    )


@router.post("/feedback", response_model=DecisionAssistResponse)
async def decision_feedback(request: DecisionAssistRequest) -> DecisionAssistResponse:
    return _resp(
        decision_engine.feedback(
            user_id=request.userId,
            text=request.text,
            consent_store=request.consentStore,
        )
    )


@router.post("/assist", response_model=DecisionAssistResponse)
async def decision_assist(request: DecisionAssistRequest) -> DecisionAssistResponse:
    return _resp(
        decision_engine.assist(
            user_id=request.userId,
            text=request.text,
            context=request.context,
            consent_store=request.consentStore,
        )
    )
