"""Public Situational Reasoning API — /v1/jarvis/situational-reasoning/* (Étape 40).

Composes World Model (28) + Situational (31). Does NOT replace them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import situational_reasoning_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/situational-reasoning",
    tags=["jarvis-situational-reasoning-v1"],
)


class SituationalReasoningRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    scope: str = "private"
    eventId: str | None = None
    eventType: str | None = None
    situationId: str | None = None
    action: str | None = None
    priority: str = "NORMAL"
    updateWorld: bool = True
    candidates: list[dict[str, Any]] = Field(default_factory=list)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    entities: list[dict[str, Any]] = Field(default_factory=list)


class SituationalReasoningResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> SituationalReasoningResponse:
    return SituationalReasoningResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: SituationalReasoningRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "scope": request.scope,
        "event_id": request.eventId,
        "event_type": request.eventType,
        "situation_id": request.situationId,
        "situationId": request.situationId,
        "action": request.action,
        "priority": request.priority,
        "update_world": request.updateWorld,
        "candidates": request.candidates,
        "funet_state": request.funetState or None,
        "context": request.context,
        "entities": request.entities,
    }


@router.post("/status", response_model=SituationalReasoningResponse)
async def sr_status(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.status(user_id=request.userId))


@router.post("/observe", response_model=SituationalReasoningResponse)
async def sr_observe(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.observe(**_kwargs(request)))


@router.post("/synthesize", response_model=SituationalReasoningResponse)
async def sr_synthesize(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.synthesize(**_kwargs(request)))


@router.post("/resolve", response_model=SituationalReasoningResponse)
async def sr_resolve(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.resolve_ref(**_kwargs(request)))


@router.post("/validate-action", response_model=SituationalReasoningResponse)
async def sr_validate(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.validate_action(**_kwargs(request)))


@router.post("/situation", response_model=SituationalReasoningResponse)
async def sr_situation(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.situation(**_kwargs(request)))


@router.post("/query", response_model=SituationalReasoningResponse)
async def sr_query(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.query(**_kwargs(request)))


@router.post("/freshness", response_model=SituationalReasoningResponse)
async def sr_freshness(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.freshness(**_kwargs(request)))


@router.post("/assist", response_model=SituationalReasoningResponse)
async def sr_assist(request: SituationalReasoningRequest) -> SituationalReasoningResponse:
    return _resp(situational_reasoning_intelligence_engine.assist(**_kwargs(request)))
