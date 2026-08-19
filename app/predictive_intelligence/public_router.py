"""Public Predictive Intelligence API — /v1/jarvis/predictive/* (Étape 27)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import predictive_intelligence_engine

router = APIRouter(prefix="/v1/jarvis/predictive", tags=["jarvis-predictive-v1"])


class PredictiveRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    screen: str | None = None
    lastAction: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    funetState: dict[str, Any] = Field(default_factory=dict)
    sessionScope: str = "private"
    force: bool = False
    kinds: list[str] = Field(default_factory=list)
    explain: bool = False
    suggestionId: str | None = None
    actionHint: str | None = None
    accepted: bool | None = None
    ignored: bool = False


class PredictiveResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> PredictiveResponse:
    return PredictiveResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=PredictiveResponse)
async def pred_status(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(predictive_intelligence_engine.status(user_id=request.userId))


@router.post("/metrics", response_model=PredictiveResponse)
async def pred_metrics(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(predictive_intelligence_engine.metrics(user_id=request.userId))


@router.post("/predict", response_model=PredictiveResponse)
async def pred_predict(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.predict(
            user_id=request.userId,
            screen=request.screen,
            last_action=request.lastAction,
            text=request.text,
            context=request.context,
            funet_state=request.funetState,
            session_scope=request.sessionScope,
            force=request.force,
            kinds=request.kinds or None,
            explain=request.explain,
        )
    )


@router.post("/next", response_model=PredictiveResponse)
async def pred_next(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.next_action(
            user_id=request.userId,
            screen=request.screen,
            last_action=request.lastAction,
            text=request.text,
            context=request.context,
            funet_state=request.funetState,
            force=request.force,
        )
    )


@router.post("/content", response_model=PredictiveResponse)
async def pred_content(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.content(
            user_id=request.userId,
            screen=request.screen,
            context=request.context,
            funet_state=request.funetState,
            force=request.force,
        )
    )


@router.post("/task", response_model=PredictiveResponse)
async def pred_task(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.task(
            user_id=request.userId,
            screen=request.screen,
            context=request.context,
            funet_state=request.funetState,
            force=request.force,
        )
    )


@router.post("/prepare", response_model=PredictiveResponse)
async def pred_prepare(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.prepare(
            user_id=request.userId,
            action_hint=request.actionHint,
            context=request.context,
        )
    )


@router.post("/feedback", response_model=PredictiveResponse)
async def pred_feedback(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.feedback(
            user_id=request.userId,
            suggestion_id=request.suggestionId,
            accepted=request.accepted,
            ignored=request.ignored,
            action_hint=request.actionHint,
            context=request.context,
        )
    )


@router.post("/explain", response_model=PredictiveResponse)
async def pred_explain(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.explain(
            user_id=request.userId,
            screen=request.screen,
            last_action=request.lastAction,
            text=request.text,
            context=request.context,
            funet_state=request.funetState,
            force=True,
        )
    )


@router.post("/assist", response_model=PredictiveResponse)
async def pred_assist(request: PredictiveRequest) -> PredictiveResponse:
    return _resp(
        predictive_intelligence_engine.assist(
            user_id=request.userId,
            text=request.text,
            screen=request.screen,
            context=request.context,
        )
    )
