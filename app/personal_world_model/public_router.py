"""Public Personal World Model API — /v1/jarvis/world-model/* (Étape 28)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import personal_world_model_engine

router = APIRouter(prefix="/v1/jarvis/world-model", tags=["jarvis-world-model-v1"])


class WorldModelRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    question: str = ""
    kind: str | None = None
    scope: str = "private"
    consumer: str = "understanding"
    refresh: bool = True
    limit: int = 12
    consentStore: bool = False
    remove: bool = False
    entityId: str | None = None
    relationKey: str | None = None
    entity: dict[str, Any] = Field(default_factory=dict)
    relation: dict[str, Any] = Field(default_factory=dict)
    event: dict[str, Any] = Field(default_factory=dict)
    patch: dict[str, Any] = Field(default_factory=dict)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class WorldModelResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> WorldModelResponse:
    return WorldModelResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=WorldModelResponse)
async def wm_status(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(personal_world_model_engine.status(user_id=request.userId))


@router.post("/snapshot", response_model=WorldModelResponse)
async def wm_snapshot(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.snapshot(
            user_id=request.userId,
            scope=request.scope,
            funet_state=request.funetState or None,
            refresh=request.refresh,
        )
    )


@router.post("/update", response_model=WorldModelResponse)
async def wm_update(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.update(
            user_id=request.userId,
            event=request.event or None,
            entity=request.entity or None,
            relation=request.relation or None,
            scope=request.scope,
            consent_store=request.consentStore,
        )
    )


@router.post("/query", response_model=WorldModelResponse)
async def wm_query(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.query(
            user_id=request.userId,
            question=request.question or request.text,
            kind=request.kind,
            scope=request.scope,
            limit=request.limit,
        )
    )


@router.post("/resolve", response_model=WorldModelResponse)
async def wm_resolve(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.resolve(
            user_id=request.userId,
            text=request.text,
            scope=request.scope,
            context=request.context,
        )
    )


@router.post("/correct", response_model=WorldModelResponse)
async def wm_correct(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.correct(
            user_id=request.userId,
            entity_id=request.entityId,
            relation_key=request.relationKey,
            patch=request.patch or None,
            remove=request.remove,
            text=request.text,
        )
    )


@router.post("/consistency", response_model=WorldModelResponse)
async def wm_consistency(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.consistency(
            user_id=request.userId, scope=request.scope
        )
    )


@router.post("/context", response_model=WorldModelResponse)
async def wm_context(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.context_for(
            user_id=request.userId,
            consumer=request.consumer,
            scope=request.scope,
            limit=request.limit,
        )
    )


@router.post("/wipe", response_model=WorldModelResponse)
async def wm_wipe(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(personal_world_model_engine.wipe(user_id=request.userId))


@router.post("/assist", response_model=WorldModelResponse)
async def wm_assist(request: WorldModelRequest) -> WorldModelResponse:
    return _resp(
        personal_world_model_engine.assist(
            user_id=request.userId,
            text=request.text,
            scope=request.scope,
            context=request.context,
        )
    )
