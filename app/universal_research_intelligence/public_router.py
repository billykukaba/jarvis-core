"""Public Universal Research API — /v1/jarvis/universal-research/* (Étape 48).

Composes KS43 / Research35 / KG44 — does NOT replace them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import universal_research_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/universal-research",
    tags=["jarvis-universal-research-v1"],
)


class UniversalResearchRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    researchId: str | None = None
    docId: str | None = None
    content: str = ""
    style: str = "short"
    offline: bool = False
    allowWeb: bool = False
    evidenceMode: bool = False
    redTeam: bool = False
    force: bool = False
    useful: bool | None = None
    correct: bool | None = None
    badSource: bool = False
    sources: list[Any] = Field(default_factory=list)
    options: list[Any] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)


class UniversalResearchResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> UniversalResearchResponse:
    return UniversalResearchResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: UniversalResearchRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "research_id": request.researchId or "",
        "doc_id": request.docId or "",
        "content": request.content,
        "style": request.style,
        "offline": request.offline,
        "allow_web": request.allowWeb,
        "evidence_mode": request.evidenceMode,
        "red_team": request.redTeam,
        "force": request.force,
        "useful": request.useful,
        "correct": request.correct,
        "bad_source": request.badSource,
        "sources": request.sources or None,
        "options": request.options or None,
        "context": request.context,
    }


@router.post("/status", response_model=UniversalResearchResponse)
async def ur_status(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.status(user_id=request.userId))


@router.post("/decompose", response_model=UniversalResearchResponse)
async def ur_decompose(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.decompose(**_kwargs(request)))


@router.post("/plan", response_model=UniversalResearchResponse)
async def ur_plan(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.plan(**_kwargs(request)))


@router.post("/research", response_model=UniversalResearchResponse)
async def ur_research(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.research(**_kwargs(request)))


@router.post("/verify", response_model=UniversalResearchResponse)
async def ur_verify(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.verify(**_kwargs(request)))


@router.post("/compare", response_model=UniversalResearchResponse)
async def ur_compare(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.compare(**_kwargs(request)))


@router.post("/synthesize", response_model=UniversalResearchResponse)
async def ur_synthesize(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.synthesize(**_kwargs(request)))


@router.post("/evidence", response_model=UniversalResearchResponse)
async def ur_evidence(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.evidence(**_kwargs(request)))


@router.post("/redteam", response_model=UniversalResearchResponse)
async def ur_redteam(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.redteam(**_kwargs(request)))


@router.post("/ingest-private", response_model=UniversalResearchResponse)
async def ur_ingest(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.ingest_private(**_kwargs(request)))


@router.post("/get-private", response_model=UniversalResearchResponse)
async def ur_get_private(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.get_private(**_kwargs(request)))


@router.post("/feedback", response_model=UniversalResearchResponse)
async def ur_feedback(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.feedback(**_kwargs(request)))


@router.post("/assist", response_model=UniversalResearchResponse)
async def ur_assist(request: UniversalResearchRequest) -> UniversalResearchResponse:
    return _resp(universal_research_intelligence_engine.assist(**_kwargs(request)))
