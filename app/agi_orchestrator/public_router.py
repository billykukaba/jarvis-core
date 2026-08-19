"""Public Unified Orchestrator API — /v1/jarvis/orchestrate/* (Étape 19)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import agi_orchestrator

router = APIRouter(prefix="/v1/jarvis/orchestrate", tags=["jarvis-orchestrate-v1"])


class OrchestrateRequest(BaseModel):
    userId: str
    text: str = ""
    sessionId: str | None = None
    source: str = "funet"
    context: dict[str, Any] = Field(default_factory=dict)
    simulateUnavailable: str | None = None  # agent id for tests only


class OrchestrateResponse(BaseModel):
    success: bool = True
    message: str = ""
    action: str | None = None
    requestId: str | None = None
    sessionId: str | None = None
    plan: list[dict[str, Any]] = Field(default_factory=list)
    agents: list[str] = Field(default_factory=list)
    specialistResults: dict[str, Any] = Field(default_factory=dict)
    confidence: float | None = None
    confidenceLevel: str | None = None
    requiresConfirmation: bool = False
    needsUserChoice: bool = False
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> OrchestrateResponse:
    return OrchestrateResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        action=data.get("action"),
        requestId=data.get("requestId"),
        sessionId=data.get("sessionId"),
        plan=list(data.get("plan") or []),
        agents=list(data.get("agents") or data.get("payload", {}).get("agentsUsed") or []),
        specialistResults=dict(data.get("specialistResults") or {}),
        confidence=data.get("confidence"),
        confidenceLevel=data.get("confidenceLevel"),
        requiresConfirmation=bool(data.get("requiresConfirmation")),
        needsUserChoice=bool(data.get("needsUserChoice")),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/plan", response_model=OrchestrateResponse)
async def orchestrate_plan(request: OrchestrateRequest) -> OrchestrateResponse:
    return _resp(
        agi_orchestrator.plan(
            user_id=request.userId,
            text=request.text,
            context=request.context,
            session_id=request.sessionId,
        )
    )


@router.post("/run", response_model=OrchestrateResponse)
async def orchestrate_run(request: OrchestrateRequest) -> OrchestrateResponse:
    if request.simulateUnavailable:
        try:
            from app.agi_orchestrator.protocol import AgentId

            agi_orchestrator.core.registry.mark_unavailable(
                AgentId(request.simulateUnavailable)
            )
        except Exception:
            pass
    try:
        return _resp(
            agi_orchestrator.run(
                user_id=request.userId,
                text=request.text,
                context=request.context,
                session_id=request.sessionId,
                source=request.source,
            )
        )
    finally:
        if request.simulateUnavailable:
            try:
                from app.agi_orchestrator.protocol import AgentId

                agi_orchestrator.core.registry.mark_available(
                    AgentId(request.simulateUnavailable)
                )
            except Exception:
                pass


@router.post("/assist", response_model=OrchestrateResponse)
async def orchestrate_assist(request: OrchestrateRequest) -> OrchestrateResponse:
    return _resp(
        agi_orchestrator.assist(
            user_id=request.userId,
            text=request.text,
            context=request.context,
            session_id=request.sessionId,
        )
    )


@router.post("/status", response_model=OrchestrateResponse)
async def orchestrate_status(request: OrchestrateRequest) -> OrchestrateResponse:
    data = agi_orchestrator.status(user_id=request.userId)
    return _resp(
        {
            **data,
            "specialistResults": {"agents": data.get("agents") or {}},
            "payload": data.get("payload") or {},
        }
    )
