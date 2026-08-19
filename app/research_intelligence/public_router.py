"""Public Research Intelligence API — /v1/jarvis/research-intel/* (Étape 35).

Distinct from legacy CRUD `/research/{user_id}` and `/websearch/search`.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import research_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/research-intel",
    tags=["jarvis-research-intel-v1"],
)


class ResearchRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    scope: str = "private"
    depth: str | None = None
    language: str = "fr"
    sources: list[Any] = Field(default_factory=list)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    image: dict[str, Any] = Field(default_factory=dict)
    allowWeb: bool = True
    offline: bool = False
    force: bool = False
    consentStore: bool = False
    researchId: str | None = None


class ResearchResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> ResearchResponse:
    return ResearchResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: ResearchRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "scope": request.scope,
        "depth": request.depth,
        "language": request.language,
        "sources": request.sources or None,
        "funet_state": request.funetState or None,
        "context": request.context,
        "image": request.image or None,
        "allow_web": request.allowWeb,
        "offline": request.offline,
        "force": request.force,
        "consent_store": request.consentStore,
        "research_id": request.researchId,
    }


@router.post("/status", response_model=ResearchResponse)
async def ri_status(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.status(user_id=request.userId))


@router.post("/plan", response_model=ResearchResponse)
async def ri_plan(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.plan(**_kwargs(request)))


@router.post("/search", response_model=ResearchResponse)
async def ri_search(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.search(**_kwargs(request)))


@router.post("/verify", response_model=ResearchResponse)
async def ri_verify(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.verify(**_kwargs(request)))


@router.post("/compare", response_model=ResearchResponse)
async def ri_compare(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.compare(**_kwargs(request)))


@router.post("/synthesize", response_model=ResearchResponse)
async def ri_synthesize(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.synthesize(**_kwargs(request)))


@router.post("/run", response_model=ResearchResponse)
async def ri_run(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.run(**_kwargs(request)))


@router.post("/cite", response_model=ResearchResponse)
async def ri_cite(request: ResearchRequest) -> ResearchResponse:
    return _resp(
        research_intelligence_engine.cite(
            user_id=request.userId,
            research_id=request.researchId,
        )
    )


@router.post("/assist", response_model=ResearchResponse)
async def ri_assist(request: ResearchRequest) -> ResearchResponse:
    return _resp(research_intelligence_engine.assist(**_kwargs(request)))
