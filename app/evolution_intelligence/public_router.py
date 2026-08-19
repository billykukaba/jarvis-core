"""Public Evolution API — /v1/jarvis/evolution/* (Étape 47).

Composes Learning / Correction / Health / Optimize / Healing / Anticipation / Mission.
Does NOT replace them. Never modifies production source code.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import evolution_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/evolution",
    tags=["jarvis-evolution-v1"],
)


class EvolutionRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    capability: str = "action"
    experimentId: str | None = None
    version: str | None = None
    kind: str = "cache"
    scope: str = "personal"
    confirmed: bool = False
    canary: bool = False
    automatic: bool = False
    autoPromote: bool = False
    correct: bool | None = None
    useful: bool | None = None
    reason: str = ""
    simulateUnavailable: str | None = None
    strategyA: dict[str, Any] = Field(default_factory=dict)
    strategyB: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    metricsA: dict[str, Any] = Field(default_factory=dict)
    metricsB: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class EvolutionResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> EvolutionResponse:
    return EvolutionResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: EvolutionRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "capability": request.capability,
        "experiment_id": request.experimentId or "",
        "version": request.version or "",
        "kind": request.kind,
        "scope": request.scope,
        "confirmed": request.confirmed,
        "canary": request.canary,
        "automatic": request.automatic,
        "auto_promote": request.autoPromote,
        "correct": request.correct,
        "useful": request.useful,
        "reason": request.reason,
        "simulate_unavailable": request.simulateUnavailable,
        "strategy_a": request.strategyA or None,
        "strategy_b": request.strategyB or None,
        "metrics": request.metrics or None,
        "metrics_a": request.metricsA or None,
        "metrics_b": request.metricsB or None,
        "error": request.error or None,
        "context": request.context,
    }


@router.post("/status", response_model=EvolutionResponse)
async def evo_status(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.status(user_id=request.userId))


@router.post("/baseline", response_model=EvolutionResponse)
async def evo_baseline(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.baseline(**_kwargs(request)))


@router.post("/evaluate", response_model=EvolutionResponse)
async def evo_evaluate(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.evaluate(**_kwargs(request)))


@router.post("/diagnose", response_model=EvolutionResponse)
async def evo_diagnose(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.diagnose(**_kwargs(request)))


@router.post("/propose", response_model=EvolutionResponse)
async def evo_propose(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.propose(**_kwargs(request)))


@router.post("/experiment", response_model=EvolutionResponse)
async def evo_experiment(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.experiment(**_kwargs(request)))


@router.post("/compare", response_model=EvolutionResponse)
async def evo_compare(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.compare(**_kwargs(request)))


@router.post("/promote", response_model=EvolutionResponse)
async def evo_promote(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.promote(**_kwargs(request)))


@router.post("/rollback", response_model=EvolutionResponse)
async def evo_rollback(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.rollback(**_kwargs(request)))


@router.post("/capabilities", response_model=EvolutionResponse)
async def evo_capabilities(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.capabilities(**_kwargs(request)))


@router.post("/apply-safe", response_model=EvolutionResponse)
async def evo_apply_safe(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.apply_safe(**_kwargs(request)))


@router.post("/feedback", response_model=EvolutionResponse)
async def evo_feedback(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.feedback(**_kwargs(request)))


@router.post("/report", response_model=EvolutionResponse)
async def evo_report(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.report(**_kwargs(request)))


@router.post("/assist", response_model=EvolutionResponse)
async def evo_assist(request: EvolutionRequest) -> EvolutionResponse:
    return _resp(evolution_intelligence_engine.assist(**_kwargs(request)))
