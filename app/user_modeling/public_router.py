"""Public User Modeling API — /v1/jarvis/user-model/* (Étape 34)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import user_modeling_engine

router = APIRouter(prefix="/v1/jarvis/user-model", tags=["jarvis-user-model-v1"])


class UserModelRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    scope: str = "private"
    key: str | None = None
    value: Any = None
    signal: str = ""
    category: str = "preferences"
    alias: str = ""
    means: str = ""
    suggestion: str | None = None
    temporary: bool = False
    ttlSeconds: float | None = None
    consentStore: bool = False
    keepMemories: bool = True
    prefs: dict[str, Any] = Field(default_factory=dict)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    source: str = "user"


class UserModelResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> UserModelResponse:
    return UserModelResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=UserModelResponse)
async def um_status(request: UserModelRequest) -> UserModelResponse:
    return _resp(user_modeling_engine.status(user_id=request.userId))


@router.post("/get", response_model=UserModelResponse)
async def um_get(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.get(
            user_id=request.userId,
            funet_state=request.funetState or None,
            context=request.context,
            scope=request.scope,
        )
    )


@router.post("/snapshot", response_model=UserModelResponse)
async def um_snapshot(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.snapshot(
            user_id=request.userId,
            funet_state=request.funetState or None,
            context=request.context,
            scope=request.scope,
        )
    )


@router.post("/observe", response_model=UserModelResponse)
async def um_observe(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.observe(
            user_id=request.userId,
            signal=request.signal or request.text,
            value=request.value,
            category=request.category,
            context=request.context,
            funet_state=request.funetState or None,
            consent_store=request.consentStore,
            source=request.source,
            text=request.text,
        )
    )


@router.post("/explicit", response_model=UserModelResponse)
async def um_explicit(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.explicit(
            user_id=request.userId,
            key=request.key,
            value=request.value,
            text=request.text,
            temporary=request.temporary,
            ttl_seconds=request.ttlSeconds,
            category=request.category,
            consent_store=request.consentStore if request.consentStore else True,
        )
    )


@router.post("/correct", response_model=UserModelResponse)
async def um_correct(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.correct(
            user_id=request.userId,
            key=request.key,
            value=request.value,
            text=request.text,
        )
    )


@router.post("/adapt", response_model=UserModelResponse)
async def um_adapt(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.adapt(
            user_id=request.userId,
            text=request.text,
            funet_state=request.funetState or None,
            context=request.context,
            scope=request.scope,
        )
    )


@router.post("/explain", response_model=UserModelResponse)
async def um_explain(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.explain(
            user_id=request.userId,
            key=request.key,
            text=request.text,
            suggestion=request.suggestion,
        )
    )


@router.post("/alias/set", response_model=UserModelResponse)
async def um_alias_set(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.alias_set(
            user_id=request.userId,
            alias=request.alias,
            means=request.means,
            consent_store=True,
        )
    )


@router.post("/alias/resolve", response_model=UserModelResponse)
async def um_alias_resolve(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.alias_resolve(
            user_id=request.userId,
            text=request.text,
            alias=request.alias,
        )
    )


@router.post("/edit", response_model=UserModelResponse)
async def um_edit(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.edit(
            user_id=request.userId,
            key=str(request.key or ""),
            value=request.value,
        )
    )


@router.post("/delete", response_model=UserModelResponse)
async def um_delete(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.delete(
            user_id=request.userId,
            key=str(request.key or ""),
        )
    )


@router.post("/reset", response_model=UserModelResponse)
async def um_reset(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.reset(
            user_id=request.userId,
            keep_memories=request.keepMemories,
        )
    )


@router.post("/prefs/get", response_model=UserModelResponse)
async def um_prefs_get(request: UserModelRequest) -> UserModelResponse:
    return _resp(user_modeling_engine.prefs_get(user_id=request.userId))


@router.post("/prefs/set", response_model=UserModelResponse)
async def um_prefs_set(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.prefs_set(
            user_id=request.userId,
            prefs=request.prefs or None,
        )
    )


@router.post("/assist", response_model=UserModelResponse)
async def um_assist(request: UserModelRequest) -> UserModelResponse:
    return _resp(
        user_modeling_engine.assist(
            user_id=request.userId,
            text=request.text,
            funet_state=request.funetState or None,
            context=request.context,
            scope=request.scope,
        )
    )
