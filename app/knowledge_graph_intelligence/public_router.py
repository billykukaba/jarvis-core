"""Public Knowledge Graph API — /v1/jarvis/knowledge-graph/* (Étape 44).

Composes Semantic Knowledge / World Model / Research / Causal / Strategic.
Does NOT replace them. Legacy knowledge_graph_engine CRUD untouched.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import knowledge_graph_intelligence_engine

router = APIRouter(
    prefix="/v1/jarvis/knowledge-graph",
    tags=["jarvis-knowledge-graph-v1"],
)


class KnowledgeGraphRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    scope: str = "PRIVATE"
    entityId: str | None = None
    fromId: str | None = None
    toId: str | None = None
    relationType: str = "RELATED_TO"
    entityType: str = "CONCEPT"
    name: str = ""
    focus: str | None = None
    relationId: str | None = None
    eventType: str = ""
    eventId: str | None = None
    depth: int = 1
    maxDepth: int = 4
    direction: str = "both"
    confidence: str = "MEDIUM"
    kind: str = "FACT"
    source: str = "user"
    explicit: bool = True
    inferred: bool = False
    aliases: list[str] = Field(default_factory=list)
    properties: dict[str, Any] = Field(default_factory=dict)
    entityIds: list[str] = Field(default_factory=list)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class KnowledgeGraphResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> KnowledgeGraphResponse:
    return KnowledgeGraphResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: KnowledgeGraphRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "scope": request.scope,
        "entity_id": request.entityId,
        "from_id": request.fromId,
        "to_id": request.toId,
        "relation_type": request.relationType,
        "entity_type": request.entityType,
        "name": request.name,
        "focus": request.focus,
        "relation_id": request.relationId,
        "event_type": request.eventType,
        "event_id": request.eventId,
        "depth": request.depth,
        "max_depth": request.maxDepth,
        "direction": request.direction,
        "confidence": request.confidence,
        "kind": request.kind,
        "source": request.source,
        "explicit": request.explicit,
        "inferred": request.inferred,
        "aliases": request.aliases,
        "properties": request.properties,
        "entity_ids": request.entityIds,
        "funet_state": request.funetState or None,
        "context": request.context,
    }


@router.post("/status", response_model=KnowledgeGraphResponse)
async def kg_status(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.status(user_id=request.userId))


@router.post("/upsert-entity", response_model=KnowledgeGraphResponse)
async def kg_upsert(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.upsert_entity(**_kwargs(request)))


@router.post("/relate", response_model=KnowledgeGraphResponse)
async def kg_relate(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.relate(**_kwargs(request)))


@router.post("/find-related", response_model=KnowledgeGraphResponse)
async def kg_find_related(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.find_related(**_kwargs(request)))


@router.post("/find-path", response_model=KnowledgeGraphResponse)
async def kg_find_path(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.find_path(**_kwargs(request)))


@router.post("/context-graph", response_model=KnowledgeGraphResponse)
async def kg_context(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.context_graph(**_kwargs(request)))


@router.post("/query", response_model=KnowledgeGraphResponse)
async def kg_query(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.query(**_kwargs(request)))


@router.post("/explain", response_model=KnowledgeGraphResponse)
async def kg_explain(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.explain(**_kwargs(request)))


@router.post("/ingest-event", response_model=KnowledgeGraphResponse)
async def kg_ingest(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.ingest_event(**_kwargs(request)))


@router.post("/resolve", response_model=KnowledgeGraphResponse)
async def kg_resolve(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.resolve(**_kwargs(request)))


@router.post("/assist", response_model=KnowledgeGraphResponse)
async def kg_assist(request: KnowledgeGraphRequest) -> KnowledgeGraphResponse:
    return _resp(knowledge_graph_intelligence_engine.assist(**_kwargs(request)))
