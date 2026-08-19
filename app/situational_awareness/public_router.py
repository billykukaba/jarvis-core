"""Public Situational Awareness API — /v1/jarvis/situational/* (Étape 31)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import situational_awareness_engine

router = APIRouter(prefix="/v1/jarvis/situational", tags=["jarvis-situational-v1"])


class SituationalRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    scope: str = "private"
    window: str = "immediate"
    event: dict[str, Any] = Field(default_factory=dict)
    events: list[Any] = Field(default_factory=list)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class SituationalResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> SituationalResponse:
    return SituationalResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=SituationalResponse)
async def sa_status(request: SituationalRequest) -> SituationalResponse:
    return _resp(situational_awareness_engine.status(user_id=request.userId))


@router.post("/ingest", response_model=SituationalResponse)
async def sa_ingest(request: SituationalRequest) -> SituationalResponse:
    return _resp(
        situational_awareness_engine.ingest(
            user_id=request.userId,
            event=request.event or None,
            events=request.events or None,
            funet_state=request.funetState or None,
            scope=request.scope,
        )
    )


@router.post("/snapshot", response_model=SituationalResponse)
async def sa_snapshot(request: SituationalRequest) -> SituationalResponse:
    return _resp(
        situational_awareness_engine.snapshot(
            user_id=request.userId,
            scope=request.scope,
            funet_state=request.funetState or None,
            window=request.window,
        )
    )


@router.post("/resolve", response_model=SituationalResponse)
async def sa_resolve(request: SituationalRequest) -> SituationalResponse:
    return _resp(
        situational_awareness_engine.resolve(
            user_id=request.userId,
            text=request.text,
            scope=request.scope,
            funet_state=request.funetState or None,
            context=request.context,
        )
    )


@router.post("/relevance", response_model=SituationalResponse)
async def sa_relevance(request: SituationalRequest) -> SituationalResponse:
    return _resp(
        situational_awareness_engine.relevance(
            user_id=request.userId,
            event=request.event or None,
            scope=request.scope,
        )
    )


@router.post("/interrupt-check", response_model=SituationalResponse)
async def sa_interrupt(request: SituationalRequest) -> SituationalResponse:
    return _resp(
        situational_awareness_engine.interrupt_check(
            user_id=request.userId,
            event=request.event or None,
            scope=request.scope,
        )
    )


@router.post("/reconcile", response_model=SituationalResponse)
async def sa_reconcile(request: SituationalRequest) -> SituationalResponse:
    return _resp(
        situational_awareness_engine.reconcile(
            user_id=request.userId,
            funet_state=request.funetState or None,
            scope=request.scope,
        )
    )


@router.post("/assist", response_model=SituationalResponse)
async def sa_assist(request: SituationalRequest) -> SituationalResponse:
    return _resp(
        situational_awareness_engine.assist(
            user_id=request.userId,
            text=request.text,
            funet_state=request.funetState or None,
            scope=request.scope,
            context=request.context,
        )
    )
