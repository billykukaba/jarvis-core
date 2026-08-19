"""Public Knowledge Synthesis API — /v1/jarvis/knowledge-synthesis/* (Étape 43).

Composes Research Intelligence / Semantic Knowledge / Causal / Strategic.
Does NOT replace them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import knowledge_synthesis_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/knowledge-synthesis",
    tags=["jarvis-knowledge-synthesis-v1"],
)


class KnowledgeSynthesisRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    depth: str | None = None
    language: str = "fr"
    scope: str = "private"
    timeRange: str | None = None
    researchId: str | None = None
    action: str = "resume"
    allowWeb: bool = True
    offline: bool = False
    force: bool = False
    storeMemory: bool = False
    options: list[Any] = Field(default_factory=list)
    sources: list[dict[str, Any]] = Field(default_factory=list)
    constraints: list[Any] = Field(default_factory=list)
    requirements: list[Any] = Field(default_factory=list)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class KnowledgeSynthesisResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> KnowledgeSynthesisResponse:
    return KnowledgeSynthesisResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: KnowledgeSynthesisRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "depth": request.depth,
        "language": request.language,
        "scope": request.scope,
        "time_range": request.timeRange,
        "research_id": request.researchId,
        "action": request.action,
        "allow_web": request.allowWeb,
        "offline": request.offline,
        "force": request.force,
        "store_memory": request.storeMemory,
        "options": request.options,
        "sources": request.sources,
        "constraints": request.constraints,
        "requirements": request.requirements,
        "funet_state": request.funetState or None,
        "context": request.context,
    }


@router.post("/status", response_model=KnowledgeSynthesisResponse)
async def ks_status(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.status(user_id=request.userId))


@router.post("/request", response_model=KnowledgeSynthesisResponse)
async def ks_request(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.request(**_kwargs(request)))


@router.post("/search", response_model=KnowledgeSynthesisResponse)
async def ks_search(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.search(**_kwargs(request)))


@router.post("/verify", response_model=KnowledgeSynthesisResponse)
async def ks_verify(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.verify(**_kwargs(request)))


@router.post("/synthesize", response_model=KnowledgeSynthesisResponse)
async def ks_synthesize(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.synthesize(**_kwargs(request)))


@router.post("/compare", response_model=KnowledgeSynthesisResponse)
async def ks_compare(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.compare(**_kwargs(request)))


@router.post("/recommend", response_model=KnowledgeSynthesisResponse)
async def ks_recommend(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.recommend(**_kwargs(request)))


@router.post("/resume", response_model=KnowledgeSynthesisResponse)
async def ks_resume(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.resume(**_kwargs(request)))


@router.post("/assist", response_model=KnowledgeSynthesisResponse)
async def ks_assist(request: KnowledgeSynthesisRequest) -> KnowledgeSynthesisResponse:
    return _resp(knowledge_synthesis_intelligence_engine.assist(**_kwargs(request)))
