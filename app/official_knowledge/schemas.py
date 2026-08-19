from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class OfficialKnowledgeQueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class OfficialKnowledgeQueryResponse(BaseModel):
    matched: bool
    topic_id: str | None = None
    answer: str | None = None
    is_private: bool = False
    source: str = "official_company_knowledge"


class OfficialKnowledgeDocumentResponse(BaseModel):
    document: dict[str, Any]
