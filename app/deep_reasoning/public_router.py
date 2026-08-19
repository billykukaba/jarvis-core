"""Public Deep Reasoning API — /v1/jarvis/deep-reasoning/* (Étape 29)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import deep_reasoning_engine

router = APIRouter(prefix="/v1/jarvis/deep-reasoning", tags=["jarvis-deep-reasoning-v1"])


class DeepReasoningRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    objective: str = ""
    title: str = ""
    depth: str | None = None
    scope: str = "private"
    strategyId: str | None = None
    optionId: str | None = None
    planId: str | None = None
    constraints: list[Any] = Field(default_factory=list)
    change: dict[str, Any] = Field(default_factory=dict)
    plan: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    funetState: dict[str, Any] = Field(default_factory=dict)


class DeepReasoningResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> DeepReasoningResponse:
    return DeepReasoningResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=DeepReasoningResponse)
async def dr_status(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(deep_reasoning_engine.status(user_id=request.userId))


@router.post("/reason", response_model=DeepReasoningResponse)
async def dr_reason(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(
        deep_reasoning_engine.reason(
            user_id=request.userId,
            text=request.text,
            objective=request.objective or request.title,
            constraints=request.constraints or None,
            context=request.context,
            funet_state=request.funetState,
            scope=request.scope,
            depth=request.depth,
        )
    )


@router.post("/strategies", response_model=DeepReasoningResponse)
async def dr_strategies(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(
        deep_reasoning_engine.strategies(
            user_id=request.userId,
            text=request.text or request.objective,
            context=request.context,
            scope=request.scope,
        )
    )


@router.post("/what-if", response_model=DeepReasoningResponse)
async def dr_what_if(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(
        deep_reasoning_engine.what_if(
            user_id=request.userId,
            text=request.text or request.objective,
            strategy_id=request.strategyId,
            option_id=request.optionId,
            context=request.context,
            scope=request.scope,
        )
    )


@router.post("/plan", response_model=DeepReasoningResponse)
async def dr_plan(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(
        deep_reasoning_engine.plan(
            user_id=request.userId,
            text=request.text,
            title=request.title or request.objective,
            context=request.context,
            scope=request.scope,
            strategy_id=request.strategyId,
        )
    )


@router.post("/replan", response_model=DeepReasoningResponse)
async def dr_replan(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(
        deep_reasoning_engine.replan(
            user_id=request.userId,
            text=request.text,
            plan_id=request.planId,
            change=request.change or {"reason": request.text},
            context=request.context,
            scope=request.scope,
        )
    )


@router.post("/validate", response_model=DeepReasoningResponse)
async def dr_validate(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(
        deep_reasoning_engine.validate(
            user_id=request.userId,
            plan=request.plan or None,
            plan_id=request.planId,
            text=request.text or request.objective,
            context=request.context,
        )
    )


@router.post("/assist", response_model=DeepReasoningResponse)
async def dr_assist(request: DeepReasoningRequest) -> DeepReasoningResponse:
    return _resp(
        deep_reasoning_engine.assist(
            user_id=request.userId,
            text=request.text or request.objective,
            context=request.context,
            funet_state=request.funetState,
            scope=request.scope,
        )
    )
