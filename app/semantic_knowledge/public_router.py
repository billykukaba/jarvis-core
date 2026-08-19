"""Public Semantic Knowledge API — /v1/jarvis/semantic/* (Étape 22)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import semantic_knowledge_engine

router = APIRouter(prefix="/v1/jarvis/semantic", tags=["jarvis-semantic-v1"])


class SemanticRequest(BaseModel):
    userId: str
    text: str = ""
    conceptId: str | None = None
    locale: str = "fr"
    limit: int = 5
    context: dict[str, Any] = Field(default_factory=dict)


class SemanticResponse(BaseModel):
    success: bool = True
    message: str = ""
    action: str | None = None
    confidence: float | None = None
    confidenceLevel: str | None = None
    concepts: list[dict[str, Any]] = Field(default_factory=list)
    relations: list[dict[str, Any]] = Field(default_factory=list)
    candidates: list[dict[str, Any]] = Field(default_factory=list)
    needsClarification: bool = False
    clarification: str = ""
    requiresConfirmation: bool = False
    needsUserChoice: bool = False
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> SemanticResponse:
    return SemanticResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        action=data.get("action"),
        confidence=data.get("confidence"),
        confidenceLevel=data.get("confidenceLevel"),
        concepts=list(data.get("concepts") or []),
        relations=list(data.get("relations") or []),
        candidates=list(data.get("candidates") or []),
        needsClarification=bool(data.get("needsClarification")),
        clarification=str(data.get("clarification") or ""),
        requiresConfirmation=bool(data.get("requiresConfirmation")),
        needsUserChoice=bool(data.get("needsUserChoice")),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/status", response_model=SemanticResponse)
async def semantic_status(request: SemanticRequest) -> SemanticResponse:
    return _resp(semantic_knowledge_engine.status(user_id=request.userId))


@router.post("/concepts", response_model=SemanticResponse)
async def semantic_concepts(request: SemanticRequest) -> SemanticResponse:
    return _resp(semantic_knowledge_engine.concepts(user_id=request.userId))


@router.post("/relations", response_model=SemanticResponse)
async def semantic_relations(request: SemanticRequest) -> SemanticResponse:
    return _resp(
        semantic_knowledge_engine.relations(
            user_id=request.userId, concept_id=request.conceptId
        )
    )


@router.post("/analyze", response_model=SemanticResponse)
async def semantic_analyze(request: SemanticRequest) -> SemanticResponse:
    return _resp(
        semantic_knowledge_engine.analyze(
            user_id=request.userId,
            text=request.text,
            context=request.context,
            locale=request.locale,
        )
    )


@router.post("/search", response_model=SemanticResponse)
async def semantic_search(request: SemanticRequest) -> SemanticResponse:
    return _resp(
        semantic_knowledge_engine.search(
            user_id=request.userId,
            text=request.text,
            context=request.context,
            limit=request.limit,
        )
    )


@router.post("/resolve", response_model=SemanticResponse)
async def semantic_resolve(request: SemanticRequest) -> SemanticResponse:
    return _resp(
        semantic_knowledge_engine.resolve_reference(
            user_id=request.userId,
            text=request.text,
            context=request.context,
        )
    )


@router.post("/disambiguate", response_model=SemanticResponse)
async def semantic_disambiguate(request: SemanticRequest) -> SemanticResponse:
    return _resp(
        semantic_knowledge_engine.disambiguate(
            user_id=request.userId,
            text=request.text,
            context=request.context,
        )
    )


@router.post("/awareness", response_model=SemanticResponse)
async def semantic_awareness(request: SemanticRequest) -> SemanticResponse:
    return _resp(
        semantic_knowledge_engine.awareness(
            user_id=request.userId, context=request.context
        )
    )


@router.post("/assist", response_model=SemanticResponse)
async def semantic_assist(request: SemanticRequest) -> SemanticResponse:
    return _resp(
        semantic_knowledge_engine.assist(
            user_id=request.userId,
            text=request.text,
            context=request.context,
            locale=request.locale,
        )
    )
