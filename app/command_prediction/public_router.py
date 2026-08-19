"""Public Command Prediction API — /v1/jarvis/prediction/* (Étape 18)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import command_prediction_engine

router = APIRouter(prefix="/v1/jarvis/prediction", tags=["jarvis-prediction-v1"])


class PredictionRequest(BaseModel):
    userId: str
    text: str = ""
    lastAction: str | None = None
    screen: str | None = None
    suggestionId: str | None = None
    actionHint: str | None = None
    accepted: bool | None = None
    enabled: bool | None = None
    frequency: str | None = None
    quiet: bool | None = None
    force: bool = False
    activity: str | None = None
    action: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    consentStore: bool = False


class PredictionResponse(BaseModel):
    success: bool = True
    message: str = ""
    suggestion: dict[str, Any] | None = None
    suggestions: list[dict[str, Any]] = Field(default_factory=list)
    habits: list[dict[str, Any]] = Field(default_factory=list)
    habitPrediction: dict[str, Any] | None = None
    prepared: dict[str, Any] | None = None
    prefs: dict[str, Any] = Field(default_factory=dict)
    confidence: float | None = None
    confidenceLevel: str | None = None
    requiresConfirmation: bool = False
    needsUserChoice: bool = True
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> PredictionResponse:
    return PredictionResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        suggestion=data.get("suggestion"),
        suggestions=list(data.get("suggestions") or []),
        habits=list(data.get("habits") or []),
        habitPrediction=data.get("habitPrediction"),
        prepared=data.get("prepared"),
        prefs=dict(data.get("prefs") or {}),
        confidence=data.get("confidence"),
        confidenceLevel=data.get("confidenceLevel"),
        requiresConfirmation=bool(data.get("requiresConfirmation")),
        needsUserChoice=bool(data.get("needsUserChoice", True)),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/predict", response_model=PredictionResponse)
async def prediction_predict(request: PredictionRequest) -> PredictionResponse:
    return _resp(
        command_prediction_engine.predict(
            user_id=request.userId,
            context=request.context,
            last_action=request.lastAction,
            screen=request.screen,
            force=request.force,
        )
    )


@router.post("/habits", response_model=PredictionResponse)
async def prediction_habits(request: PredictionRequest) -> PredictionResponse:
    return _resp(command_prediction_engine.habits_summary(user_id=request.userId))


@router.post("/signal", response_model=PredictionResponse)
async def prediction_signal(request: PredictionRequest) -> PredictionResponse:
    return _resp(
        command_prediction_engine.record_signal(
            user_id=request.userId,
            activity=request.activity,
            screen=request.screen,
            action=request.action or request.lastAction,
            consent_store=request.consentStore,
        )
    )


@router.post("/feedback", response_model=PredictionResponse)
async def prediction_feedback(request: PredictionRequest) -> PredictionResponse:
    return _resp(
        command_prediction_engine.feedback(
            user_id=request.userId,
            suggestion_id=str(request.suggestionId or ""),
            accepted=bool(request.accepted),
            consent_store=request.consentStore,
        )
    )


@router.post("/prefs", response_model=PredictionResponse)
async def prediction_prefs(request: PredictionRequest) -> PredictionResponse:
    return _resp(
        command_prediction_engine.set_prefs(
            user_id=request.userId,
            enabled=request.enabled,
            frequency=request.frequency,
            quiet=request.quiet,
            consent_store=request.consentStore,
        )
    )


@router.post("/timing", response_model=PredictionResponse)
async def prediction_timing(request: PredictionRequest) -> PredictionResponse:
    data = command_prediction_engine.timing(
        user_id=request.userId,
        context=request.context,
    )
    return _resp(
        {
            "success": True,
            "message": data.get("message") or "",
            "needsUserChoice": False,
            "payload": data,
        }
    )


@router.post("/prepare", response_model=PredictionResponse)
async def prediction_prepare(request: PredictionRequest) -> PredictionResponse:
    return _resp(
        command_prediction_engine.prepare(
            user_id=request.userId,
            suggestion_id=request.suggestionId,
            action_hint=request.actionHint,
            context=request.context,
        )
    )


@router.post("/assist", response_model=PredictionResponse)
async def prediction_assist(request: PredictionRequest) -> PredictionResponse:
    return _resp(
        command_prediction_engine.assist(
            user_id=request.userId,
            text=request.text,
            context=request.context,
            consent_store=request.consentStore,
        )
    )
