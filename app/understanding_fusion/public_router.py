"""Public Understanding Fusion API — /v1/jarvis/understanding-fusion/* (Étape 26)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import understanding_fusion_engine

router = APIRouter(
    prefix="/v1/jarvis/understanding-fusion",
    tags=["jarvis-understanding-fusion-v1"],
)


class FusionUnderstandingRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    source: str = "text"
    modality: str = "text"
    context: dict[str, Any] = Field(default_factory=dict)
    funetState: dict[str, Any] = Field(default_factory=dict)
    sessionScope: str = "private"
    explain: bool = False
    correctionText: str | None = None
    predictionHint: dict[str, Any] | None = None


class FusionUnderstandingResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> FusionUnderstandingResponse:
    return FusionUnderstandingResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=FusionUnderstandingResponse)
async def uf_status(request: FusionUnderstandingRequest) -> FusionUnderstandingResponse:
    return _resp(understanding_fusion_engine.status(user_id=request.userId))


@router.post("/metrics", response_model=FusionUnderstandingResponse)
async def uf_metrics(request: FusionUnderstandingRequest) -> FusionUnderstandingResponse:
    return _resp(understanding_fusion_engine.metrics(user_id=request.userId))


@router.post("/understand", response_model=FusionUnderstandingResponse)
async def uf_understand(
    request: FusionUnderstandingRequest,
) -> FusionUnderstandingResponse:
    return _resp(
        understanding_fusion_engine.understand(
            user_id=request.userId,
            text=request.text,
            source=request.source,
            modality=request.modality,
            context=request.context,
            funet_state=request.funetState,
            session_scope=request.sessionScope,
            explain=request.explain,
            prediction_hint=request.predictionHint,
        )
    )


@router.post("/correct", response_model=FusionUnderstandingResponse)
async def uf_correct(
    request: FusionUnderstandingRequest,
) -> FusionUnderstandingResponse:
    return _resp(
        understanding_fusion_engine.apply_correction(
            user_id=request.userId,
            correction_text=str(request.correctionText or request.text),
            original_text=request.text,
            context=request.context,
        )
    )


@router.post("/explain", response_model=FusionUnderstandingResponse)
async def uf_explain(
    request: FusionUnderstandingRequest,
) -> FusionUnderstandingResponse:
    return _resp(
        understanding_fusion_engine.explain(
            user_id=request.userId,
            text=request.text,
            context=request.context,
        )
    )


@router.post("/assist", response_model=FusionUnderstandingResponse)
async def uf_assist(
    request: FusionUnderstandingRequest,
) -> FusionUnderstandingResponse:
    return _resp(
        understanding_fusion_engine.assist(
            user_id=request.userId,
            text=request.text,
            context=request.context,
        )
    )
