from fastapi import APIRouter

from app.official_knowledge.schemas import (
    OfficialKnowledgeDocumentResponse,
    OfficialKnowledgeQueryRequest,
    OfficialKnowledgeQueryResponse,
)
from app.services.engine_registry import official_knowledge_base

router = APIRouter(tags=["official_knowledge"])


@router.get(
    "/official_knowledge",
    response_model=OfficialKnowledgeDocumentResponse,
)
async def get_official_knowledge_document() -> OfficialKnowledgeDocumentResponse:
    return OfficialKnowledgeDocumentResponse(
        document=official_knowledge_base.get_document(),
    )


@router.post(
    "/official_knowledge/query",
    response_model=OfficialKnowledgeQueryResponse,
)
async def query_official_knowledge(
    request: OfficialKnowledgeQueryRequest,
) -> OfficialKnowledgeQueryResponse:
    hit = official_knowledge_base.query(request.question)
    if hit is None:
        return OfficialKnowledgeQueryResponse(matched=False)
    return OfficialKnowledgeQueryResponse(
        matched=True,
        topic_id=hit.topic_id,
        answer=hit.answer,
        is_private=hit.is_private,
        source=hit.source,
    )


@router.post("/official_knowledge/reload")
async def reload_official_knowledge() -> dict[str, str]:
    official_knowledge_base.reload()
    return {"status": "reloaded"}
