"""FastAPI routes for Content Preview (Tendances Aperçu IA)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body

from app.content_preview import (
    ContentFollowUpRequest,
    ContentInsightRequest,
    ContentPreviewEngine,
)
from app.services.engine_registry import content_preview_engine

content_preview_router = APIRouter(tags=["Content Preview"])


def _insight_request(body: dict[str, Any]) -> ContentInsightRequest:
    return ContentInsightRequest(
        publication_id=str(body.get("publication_id") or body.get("publicationId") or ""),
        content_type=str(body.get("content_type") or body.get("contentType") or "publication"),
        caption=str(body.get("caption") or ""),
        author_id=str(body.get("author_id") or body.get("authorId") or ""),
        author_name=str(body.get("author_name") or body.get("authorName") or ""),
        media_url=body.get("media_url") or body.get("mediaUrl"),
        topic_title=body.get("topic_title") or body.get("topicTitle"),
        recommendation_reason=body.get("recommendation_reason")
        or body.get("recommendationReason"),
        source=body.get("source"),
        language=str(body.get("language") or "FR"),
        user_id=str(body.get("user_id") or body.get("userId") or "local"),
        requested_depth=str(body.get("requested_depth") or "standard"),
    )


@content_preview_router.post("/content_preview/analyze")
async def analyze_content(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return content_preview_engine.analyze(_insight_request(body)).to_dict()


@content_preview_router.post("/content_preview/follow_up")
async def follow_up_content(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    req = ContentFollowUpRequest(
        conversation_context_id=str(
            body.get("conversation_context_id")
            or body.get("conversationContextId")
            or ""
        ),
        question=str(body.get("question") or ""),
        user_id=str(body.get("user_id") or body.get("userId") or "local"),
    )
    return content_preview_engine.follow_up(req).to_dict()
