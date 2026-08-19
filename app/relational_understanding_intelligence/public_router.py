"""Public Relational Understanding API — /v1/jarvis/relational/* (Étape 49).

Composes KG44 / Semantic22 / Causal41 — does NOT replace them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import relational_understanding_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/relational",
    tags=["jarvis-relational-v1"],
)


class RelationalRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    fromId: str | None = None
    toId: str | None = None
    entityId: str | None = None
    relationId: str | None = None
    relationType: str | None = None
    confidence: str = "PROBABLE"
    persist: bool = False
    candidates: list[Any] = Field(default_factory=list)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class RelationalResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> RelationalResponse:
    return RelationalResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: RelationalRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "from_id": request.fromId or "",
        "to_id": request.toId or "",
        "entity_id": request.entityId,
        "relation_id": request.relationId or "",
        "relation_type": request.relationType or "RELATED_TO",
        "confidence": request.confidence,
        "persist": request.persist,
        "candidates": request.candidates or None,
        "funet_state": request.funetState or None,
        "context": request.context,
    }


@router.post("/status", response_model=RelationalResponse)
async def rel_status(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.status(user_id=request.userId))


@router.post("/understand", response_model=RelationalResponse)
async def rel_understand(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.understand(**_kwargs(request)))


@router.post("/disambiguate", response_model=RelationalResponse)
async def rel_disambiguate(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.disambiguate(**_kwargs(request)))


@router.post("/extract", response_model=RelationalResponse)
async def rel_extract(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.extract(**_kwargs(request)))


@router.post("/relate", response_model=RelationalResponse)
async def rel_relate(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.relate(**_kwargs(request)))


@router.post("/query", response_model=RelationalResponse)
async def rel_query(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.query(**_kwargs(request)))


@router.post("/path", response_model=RelationalResponse)
async def rel_path(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.path(**_kwargs(request)))


@router.post("/explain", response_model=RelationalResponse)
async def rel_explain(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.explain(**_kwargs(request)))


@router.post("/conflicts", response_model=RelationalResponse)
async def rel_conflicts(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.conflicts(**_kwargs(request)))


@router.post("/history", response_model=RelationalResponse)
async def rel_history(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.history(**_kwargs(request)))


@router.post("/correct", response_model=RelationalResponse)
async def rel_correct(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.correct(**_kwargs(request)))


@router.post("/assist", response_model=RelationalResponse)
async def rel_assist(request: RelationalRequest) -> RelationalResponse:
    return _resp(relational_understanding_intelligence_engine.assist(**_kwargs(request)))
