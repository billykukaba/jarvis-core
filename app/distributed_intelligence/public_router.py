"""Public Distributed Continuity API — /v1/jarvis/distributed/* (Étape 39).

Composes Orchestrator + Resilience + Mission + Situational + Memory.
Does NOT replace /v1/jarvis/orchestrate/* or /v1/jarvis/resilience/*.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import distributed_intelligence_engine

router = APIRouter(prefix="/v1/jarvis/distributed", tags=["jarvis-distributed-v1"])


class DistributedRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    scope: str = "private"
    sessionId: str | None = None
    taskId: str | None = None
    operationId: str | None = None
    eventId: str | None = None
    eventType: str | None = None
    idempotencyKey: str | None = None
    surface: str | None = None
    agent: str | None = None
    toAgent: str | None = None
    priority: str = "NORMAL"
    objective: str | None = None
    progress: int | None = None
    authenticated: bool = True
    sameGoal: bool = True
    fromCheckpoint: bool = False
    voiceIdentity: str | None = None
    avatarId: str | None = None
    device: dict[str, Any] = Field(default_factory=dict)
    funetState: dict[str, Any] = Field(default_factory=dict)
    localState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    checkpoint: dict[str, Any] = Field(default_factory=dict)
    clientTs: float | None = None
    logicalClock: int | None = None


class DistributedResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> DistributedResponse:
    return DistributedResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: DistributedRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "scope": request.scope,
        "session_id": request.sessionId,
        "sessionId": request.sessionId,
        "task_id": request.taskId,
        "taskId": request.taskId,
        "operation_id": request.operationId,
        "operationId": request.operationId,
        "event_id": request.eventId or request.idempotencyKey,
        "eventId": request.eventId,
        "event_type": request.eventType,
        "idempotency_key": request.idempotencyKey,
        "surface": request.surface,
        "agent": request.agent,
        "to_agent": request.toAgent,
        "toAgent": request.toAgent,
        "priority": request.priority,
        "objective": request.objective,
        "progress": request.progress,
        "authenticated": request.authenticated,
        "same_goal": request.sameGoal,
        "from_checkpoint": request.fromCheckpoint,
        "voice_identity": request.voiceIdentity,
        "avatar_id": request.avatarId,
        "device": request.device,
        "funet_state": request.funetState or None,
        "local_state": request.localState,
        "context": request.context,
        "checkpoint": request.checkpoint,
        "client_ts": request.clientTs,
        "logical_clock": request.logicalClock,
    }


@router.post("/status", response_model=DistributedResponse)
async def dist_status(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.status(user_id=request.userId))


@router.post("/continuity", response_model=DistributedResponse)
async def dist_continuity(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.continuity(**_kwargs(request)))


@router.post("/task/create", response_model=DistributedResponse)
async def dist_task_create(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.task_create(**_kwargs(request)))


@router.post("/task/checkpoint", response_model=DistributedResponse)
async def dist_task_checkpoint(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.task_checkpoint(**_kwargs(request)))


@router.post("/task/pause", response_model=DistributedResponse)
async def dist_task_pause(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.task_pause(**_kwargs(request)))


@router.post("/task/resume", response_model=DistributedResponse)
async def dist_task_resume(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.task_resume(**_kwargs(request)))


@router.post("/task/cancel", response_model=DistributedResponse)
async def dist_task_cancel(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.task_cancel(**_kwargs(request)))


@router.post("/event", response_model=DistributedResponse)
async def dist_event(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.event_ingest(**_kwargs(request)))


@router.post("/handoff", response_model=DistributedResponse)
async def dist_handoff(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.handoff(**_kwargs(request)))


@router.post("/reconnect", response_model=DistributedResponse)
async def dist_reconnect(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.reconnect(**_kwargs(request)))


@router.post("/reconcile", response_model=DistributedResponse)
async def dist_reconcile(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.reconcile(**_kwargs(request)))


@router.post("/route", response_model=DistributedResponse)
async def dist_route(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.route(**_kwargs(request)))


@router.post("/assist", response_model=DistributedResponse)
async def dist_assist(request: DistributedRequest) -> DistributedResponse:
    return _resp(distributed_intelligence_engine.assist(**_kwargs(request)))
