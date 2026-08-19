"""Public Self-Healing API — /v1/jarvis/self-healing/* (Étape 38).

Composes System Health + Resilience + Optimize.
Does NOT replace /v1/jarvis/health/* or /v1/jarvis/resilience/*.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import self_healing_intelligence_engine

router = APIRouter(prefix="/v1/jarvis/self-healing", tags=["jarvis-self-healing-v1"])


class SelfHealingRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    symptom: str = ""
    scope: str = "private"
    incidentId: str | None = None
    snapshotId: str | None = None
    classification: str | None = None
    severity: str | None = None
    repairAction: str | None = None
    port: int | None = None
    processOwner: str | None = None
    processName: str | None = None
    freePct: float | None = None
    recentChanges: list[str] = Field(default_factory=list)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    explicitApprove: bool = False
    forceVerifyFail: bool = False
    autoHealLikely: bool = True


class SelfHealingResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> SelfHealingResponse:
    return SelfHealingResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: SelfHealingRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text or request.symptom,
        "symptom": request.symptom or request.text,
        "scope": request.scope,
        "incident_id": request.incidentId,
        "incidentId": request.incidentId,
        "snapshot_id": request.snapshotId,
        "snapshotId": request.snapshotId,
        "classification": request.classification,
        "severity": request.severity,
        "repair_action": request.repairAction,
        "port": request.port,
        "process_owner": request.processOwner,
        "process_name": request.processName,
        "free_pct": request.freePct,
        "recent_changes": request.recentChanges,
        "funet_state": request.funetState or None,
        "context": request.context,
        "explicit_approve": request.explicitApprove,
        "force_verify_fail": request.forceVerifyFail,
        "auto_heal_likely": request.autoHealLikely,
    }


@router.post("/status", response_model=SelfHealingResponse)
async def sh_status(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.status(user_id=request.userId))


@router.post("/detect", response_model=SelfHealingResponse)
async def sh_detect(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.detect(**_kwargs(request)))


@router.post("/diagnose", response_model=SelfHealingResponse)
async def sh_diagnose(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.diagnose(**_kwargs(request)))


@router.post("/plan", response_model=SelfHealingResponse)
async def sh_plan(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.plan(**_kwargs(request)))


@router.post("/heal", response_model=SelfHealingResponse)
async def sh_heal(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.heal(**_kwargs(request)))


@router.post("/verify", response_model=SelfHealingResponse)
async def sh_verify(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.verify(**_kwargs(request)))


@router.post("/rollback", response_model=SelfHealingResponse)
async def sh_rollback(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.rollback(**_kwargs(request)))


@router.post("/escalate", response_model=SelfHealingResponse)
async def sh_escalate(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.escalate(**_kwargs(request)))


@router.post("/incident", response_model=SelfHealingResponse)
async def sh_incident(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.incident(**_kwargs(request)))


@router.post("/port", response_model=SelfHealingResponse)
async def sh_port(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.port_check(**_kwargs(request)))


@router.post("/disk", response_model=SelfHealingResponse)
async def sh_disk(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.disk_check(**_kwargs(request)))


@router.post("/run", response_model=SelfHealingResponse)
async def sh_run(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.run(**_kwargs(request)))


@router.post("/assist", response_model=SelfHealingResponse)
async def sh_assist(request: SelfHealingRequest) -> SelfHealingResponse:
    return _resp(self_healing_intelligence_engine.assist(**_kwargs(request)))
