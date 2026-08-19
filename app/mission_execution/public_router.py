"""Public Mission Execution API — /v1/jarvis/mission/* (Étape 30)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import mission_execution_engine

router = APIRouter(prefix="/v1/jarvis/mission", tags=["jarvis-mission-v1"])


class MissionRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    title: str = ""
    missionId: str | None = None
    operationId: str | None = None
    scope: str = "private"
    autonomyLevel: int = 1
    approved: bool = False
    confirm: bool = False
    confirmReplan: bool = False
    forceFail: bool = False
    plan: dict[str, Any] = Field(default_factory=dict)
    steps: list[Any] = Field(default_factory=list)
    hostResult: dict[str, Any] = Field(default_factory=dict)
    change: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class MissionResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> MissionResponse:
    return MissionResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=MissionResponse)
async def mission_status(request: MissionRequest) -> MissionResponse:
    return _resp(mission_execution_engine.status(user_id=request.userId))


@router.post("/create", response_model=MissionResponse)
async def mission_create(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.create(
            user_id=request.userId,
            text=request.text,
            title=request.title,
            plan=request.plan or None,
            steps=request.steps or None,
            context=request.context,
            scope=request.scope,
            autonomy_level=request.autonomyLevel,
            operation_id=request.operationId,
            approved=request.approved,
        )
    )


@router.post("/approve", response_model=MissionResponse)
async def mission_approve(request: MissionRequest) -> MissionResponse:
    # Default approve=True when endpoint is called unless explicitly refused
    approved = True if request.approved or not request.forceFail else False
    if "approved" in request.model_fields_set:
        approved = bool(request.approved)
    return _resp(
        mission_execution_engine.approve(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
            approved=approved,
        )
    )


@router.post("/start", response_model=MissionResponse)
async def mission_start(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.start(
            user_id=request.userId,
            mission_id=request.missionId,
            text=request.text,
            title=request.title,
            context=request.context,
            scope=request.scope,
            autonomy_level=request.autonomyLevel,
            approved=request.approved,
            operation_id=request.operationId,
        )
    )


@router.post("/tick", response_model=MissionResponse)
async def mission_tick(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.tick(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
            confirm=request.confirm or request.approved,
            host_result=request.hostResult or None,
            force_fail=request.forceFail,
        )
    )


@router.post("/pause", response_model=MissionResponse)
async def mission_pause(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.pause(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
        )
    )


@router.post("/resume", response_model=MissionResponse)
async def mission_resume(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.resume(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
        )
    )


@router.post("/cancel", response_model=MissionResponse)
async def mission_cancel(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.cancel(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
        )
    )


@router.post("/recover", response_model=MissionResponse)
async def mission_recover(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.recover(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
            confirm_replan=request.confirmReplan,
            change=request.change or None,
        )
    )


@router.post("/progress", response_model=MissionResponse)
async def mission_progress(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.progress(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
        )
    )


@router.post("/get", response_model=MissionResponse)
async def mission_get(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.get(
            user_id=request.userId,
            mission_id=str(request.missionId or ""),
        )
    )


@router.post("/assist", response_model=MissionResponse)
async def mission_assist(request: MissionRequest) -> MissionResponse:
    return _resp(
        mission_execution_engine.assist(
            user_id=request.userId,
            text=request.text or request.title,
            mission_id=request.missionId,
            context=request.context,
            scope=request.scope,
            approved=request.approved,
        )
    )
