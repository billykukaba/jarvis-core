"""Public Resilience API — /v1/jarvis/resilience/* (Étape 24)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import resilience_engine

router = APIRouter(prefix="/v1/jarvis/resilience", tags=["jarvis-resilience-v1"])


class ResilienceRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    component: str | None = None
    dependency: str | None = None
    operation: str | None = None
    operationId: str | None = None
    action: str | None = None
    idempotencyKey: str | None = None
    steps: list[str] = Field(default_factory=list)
    stepOk: bool = True
    forceFail: bool = False
    success: bool = True
    priority: str = "normal"
    payload: dict[str, Any] = Field(default_factory=dict)
    session: dict[str, Any] = Field(default_factory=dict)
    hostState: dict[str, Any] = Field(default_factory=dict)
    coreRevision: int | None = None
    event: str | None = None
    reason: str = "failure"
    preferred: list[str] = Field(default_factory=list)
    allowExternal: bool = False
    consentExternal: bool = False
    primaryAvailable: bool = False
    fallbackAvailable: bool = True
    pressure: bool = False


class ResilienceResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> ResilienceResponse:
    return ResilienceResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=ResilienceResponse)
async def res_status(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(resilience_engine.status(user_id=request.userId))


@router.post("/isolate", response_model=ResilienceResponse)
async def res_isolate(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.isolate(
            user_id=request.userId,
            component=str(request.component or "vision"),
            reason=request.reason,
        )
    )


@router.post("/circuit/status", response_model=ResilienceResponse)
async def res_circuit_status(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.circuit_status(
            dependency=str(request.dependency or request.component or "dep")
        )
    )


@router.post("/circuit/record", response_model=ResilienceResponse)
async def res_circuit_record(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.circuit_record(
            dependency=str(request.dependency or request.component or "dep"),
            success=request.success,
        )
    )


@router.post("/circuit/allow", response_model=ResilienceResponse)
async def res_circuit_allow(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.circuit_allow(
            dependency=str(request.dependency or request.component or "dep")
        )
    )


@router.post("/failover", response_model=ResilienceResponse)
async def res_failover(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.failover(
            user_id=request.userId,
            component=str(request.component or "voice"),
            preferred=request.preferred or None,
            allow_external=request.allowExternal,
            consent_external=request.consentExternal,
        )
    )


@router.post("/voice", response_model=ResilienceResponse)
async def res_voice(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.voice_continuity(
            user_id=request.userId,
            primary_available=request.primaryAvailable,
            fallback_available=request.fallbackAvailable,
        )
    )


@router.post("/operation/begin", response_model=ResilienceResponse)
async def res_op_begin(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.begin_operation(
            user_id=request.userId,
            operation=str(request.operation or "action"),
            idempotency_key=request.idempotencyKey,
            steps=request.steps or None,
        )
    )


@router.post("/operation/advance", response_model=ResilienceResponse)
async def res_op_advance(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.advance_operation(
            user_id=request.userId,
            operation_id=str(request.operationId or ""),
            step_ok=request.stepOk,
            force_fail=request.forceFail,
        )
    )


@router.post("/operation/status", response_model=ResilienceResponse)
async def res_op_status(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.operation_status(
            user_id=request.userId,
            operation_id=str(request.operationId or ""),
        )
    )


@router.post("/operation/compensate", response_model=ResilienceResponse)
async def res_op_compensate(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.compensate(
            user_id=request.userId,
            operation_id=str(request.operationId or ""),
        )
    )


@router.post("/queue/enqueue", response_model=ResilienceResponse)
async def res_enqueue(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.enqueue(
            user_id=request.userId,
            operation=str(request.operation or "task"),
            priority=request.priority,
            payload=request.payload,
        )
    )


@router.post("/queue/process", response_model=ResilienceResponse)
async def res_process(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.process_queue(
            user_id=request.userId, force_fail=request.forceFail
        )
    )


@router.post("/queue/dead-letter", response_model=ResilienceResponse)
async def res_dlq(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(resilience_engine.dead_letters(user_id=request.userId))


@router.post("/session/save", response_model=ResilienceResponse)
async def res_session_save(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.save_session(
            user_id=request.userId, session=request.session
        )
    )


@router.post("/session/restore", response_model=ResilienceResponse)
async def res_session_restore(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(resilience_engine.restore_session(user_id=request.userId))


@router.post("/resync", response_model=ResilienceResponse)
async def res_resync(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.resync(
            user_id=request.userId,
            host_state=request.hostState,
            core_revision=request.coreRevision,
        )
    )


@router.post("/network", response_model=ResilienceResponse)
async def res_network(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.network_event(
            user_id=request.userId,
            event=str(request.event or "lost"),
            operation_id=request.operationId,
        )
    )


@router.post("/pressure", response_model=ResilienceResponse)
async def res_pressure(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.set_pressure(
            user_id=request.userId, pressure=request.pressure
        )
    )


@router.post("/can-execute", response_model=ResilienceResponse)
async def res_can_execute(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.can_execute_safe(
            user_id=request.userId, action=str(request.action or "")
        )
    )


@router.post("/assist", response_model=ResilienceResponse)
async def res_assist(request: ResilienceRequest) -> ResilienceResponse:
    return _resp(
        resilience_engine.assist(user_id=request.userId, text=request.text)
    )
