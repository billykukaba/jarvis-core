"""Public Creator API — /v1/jarvis/creator/*"""

from __future__ import annotations

from fastapi import APIRouter

from app.creator_intelligence.schemas import (
    CreatorAssistResponse,
    CreatorContentRequest,
    CreatorFeedbackRequest,
)
from app.services.engine_registry import creator_intelligence_suite

router = APIRouter(prefix="/v1/jarvis/creator", tags=["jarvis-creator-v1"])


def _to_response(data: dict) -> CreatorAssistResponse:
    return CreatorAssistResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        suggestions=list(data.get("suggestions") or []),
        hashtags=list(data.get("hashtags") or []),
        titles=list(data.get("titles") or []),
        warnings=list(data.get("warnings") or []),
        scores=dict(data.get("scores") or {}),
        analysis=dict(data.get("analysis") or {}),
        appliedStyle=data.get("appliedStyle"),
        autoApplied=False,
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.post("/analyze", response_model=CreatorAssistResponse)
async def creator_analyze(request: CreatorContentRequest) -> CreatorAssistResponse:
    data = creator_intelligence_suite.analyze(
        user_id=request.userId,
        text=request.text,
        media_type=request.mediaType.value,
        media_hints=request.mediaHints,
        surface=request.surface,
        style=request.style,
    )
    return _to_response(data)


@router.post("/caption", response_model=CreatorAssistResponse)
async def creator_caption(request: CreatorContentRequest) -> CreatorAssistResponse:
    data = creator_intelligence_suite.improve_caption(
        user_id=request.userId,
        text=request.text,
        style=request.style,
        media_type=request.mediaType.value,
        media_hints=request.mediaHints,
        surface=request.surface,
    )
    return _to_response(data)


@router.post("/hashtags", response_model=CreatorAssistResponse)
async def creator_hashtags(request: CreatorContentRequest) -> CreatorAssistResponse:
    data = creator_intelligence_suite.suggest_hashtags(
        user_id=request.userId,
        text=request.text,
        media_type=request.mediaType.value,
        media_hints=request.mediaHints,
        surface=request.surface,
    )
    return _to_response(data)


@router.post("/title", response_model=CreatorAssistResponse)
async def creator_title(request: CreatorContentRequest) -> CreatorAssistResponse:
    data = creator_intelligence_suite.suggest_titles(
        user_id=request.userId,
        text=request.text,
        media_type=request.mediaType.value,
        media_hints=request.mediaHints,
        surface=request.surface,
    )
    return _to_response(data)


@router.post("/publish-assist", response_model=CreatorAssistResponse)
async def creator_publish_assist(request: CreatorContentRequest) -> CreatorAssistResponse:
    data = creator_intelligence_suite.publish_assist(
        user_id=request.userId,
        text=request.text,
        media_type=request.mediaType.value,
        media_hints=request.mediaHints,
        surface=request.surface,
        style=request.style,
    )
    return _to_response(data)


@router.post("/quality", response_model=CreatorAssistResponse)
async def creator_quality(request: CreatorContentRequest) -> CreatorAssistResponse:
    data = creator_intelligence_suite.quality_only(
        user_id=request.userId,
        text=request.text,
        media_type=request.mediaType.value,
        media_hints=request.mediaHints,
        surface=request.surface,
    )
    return _to_response(data)


@router.post("/suggest", response_model=CreatorAssistResponse)
async def creator_suggest(request: CreatorContentRequest) -> CreatorAssistResponse:
    """Alias of publish-assist for a full recommendation pack."""
    return await creator_publish_assist(request)


@router.post("/feedback", response_model=CreatorAssistResponse)
async def creator_feedback(request: CreatorFeedbackRequest) -> CreatorAssistResponse:
    data = creator_intelligence_suite.record_feedback(
        user_id=request.userId,
        kind=request.kind,
        accepted=request.accepted,
        suggestion=request.suggestion,
        style=request.style,
    )
    return _to_response(data)
