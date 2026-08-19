"""Public Anticipation API — /v1/jarvis/anticipation/* (Étape 45).

Composes Predictive / Command Prediction / KG / Causal / Simulation.
Does NOT replace them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import anticipation_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/anticipation",
    tags=["jarvis-anticipation-v1"],
)


class AnticipationRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    horizon: str | None = None
    screen: str | None = None
    domain: str | None = None
    focus: str | None = None
    anticipationId: str | None = None
    deep: bool = False
    force: bool = False
    maxScenarios: int = 3
    accepted: bool | None = None
    ignored: bool = False
    useful: bool | None = None
    correct: bool | None = None
    kind: str | None = None
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class AnticipationResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> AnticipationResponse:
    return AnticipationResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: AnticipationRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "horizon": request.horizon,
        "screen": request.screen,
        "domain": request.domain,
        "focus": request.focus,
        "anticipation_id": request.anticipationId,
        "deep": request.deep,
        "force": request.force,
        "max_scenarios": request.maxScenarios,
        "accepted": request.accepted,
        "ignored": request.ignored,
        "useful": request.useful,
        "correct": request.correct,
        "kind": request.kind,
        "funet_state": request.funetState or None,
        "context": request.context,
    }


@router.post("/status", response_model=AnticipationResponse)
async def ant_status(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.status(user_id=request.userId))


@router.post("/predict", response_model=AnticipationResponse)
async def ant_predict(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.predict(**_kwargs(request)))


@router.post("/trends", response_model=AnticipationResponse)
async def ant_trends(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.trends(**_kwargs(request)))


@router.post("/risks", response_model=AnticipationResponse)
async def ant_risks(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.risks(**_kwargs(request)))


@router.post("/opportunities", response_model=AnticipationResponse)
async def ant_opportunities(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.opportunities(**_kwargs(request)))


@router.post("/scenarios", response_model=AnticipationResponse)
async def ant_scenarios(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.scenarios(**_kwargs(request)))


@router.post("/explain", response_model=AnticipationResponse)
async def ant_explain(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.explain(**_kwargs(request)))


@router.post("/feedback", response_model=AnticipationResponse)
async def ant_feedback(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.feedback(**_kwargs(request)))


@router.post("/assist", response_model=AnticipationResponse)
async def ant_assist(request: AnticipationRequest) -> AnticipationResponse:
    return _resp(anticipation_intelligence_engine.assist(**_kwargs(request)))
