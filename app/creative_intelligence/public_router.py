"""Public Creative Intelligence API — /v1/jarvis/creative/* (Étape 36).

Distinct from Creator Intelligence `/v1/jarvis/creator/*` (text recommendations).
This package orchestrates creation end-to-end without being a new LLM.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.engine_registry import creative_intelligence_engine

router = APIRouter(prefix="/v1/jarvis/creative", tags=["jarvis-creative-v1"])


class CreativeRequest(BaseModel):
    userId: str = "system"
    text: str = ""
    scope: str = "private"
    style: str | None = None
    language: str = "fr"
    count: int | None = None
    draftId: str | None = None
    variantId: str | None = None
    jobId: str | None = None
    aspectRatio: str | None = None
    resolution: str | None = None
    image: dict[str, Any] = Field(default_factory=dict)
    funetState: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    allowWeb: bool = False
    offline: bool = True
    consentMedia: bool = True
    explicitPublish: bool = False


class CreativeResponse(BaseModel):
    success: bool = True
    message: str = ""
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


def _resp(data: dict) -> CreativeResponse:
    return CreativeResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: CreativeRequest) -> dict[str, Any]:
    return {
        "user_id": request.userId,
        "text": request.text,
        "scope": request.scope,
        "style": request.style,
        "language": request.language,
        "count": request.count,
        "draft_id": request.draftId,
        "draftId": request.draftId,
        "variant_id": request.variantId,
        "variantId": request.variantId,
        "job_id": request.jobId,
        "jobId": request.jobId,
        "aspect_ratio": request.aspectRatio,
        "resolution": request.resolution,
        "image": request.image or None,
        "funet_state": request.funetState or None,
        "context": request.context,
        "allow_web": request.allowWeb,
        "offline": request.offline,
        "consent_media": request.consentMedia,
        "explicit_publish": request.explicitPublish,
    }


@router.post("/status", response_model=CreativeResponse)
async def cr_status(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.status(user_id=request.userId))


@router.post("/plan", response_model=CreativeResponse)
async def cr_plan(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.plan(**_kwargs(request)))


@router.post("/brainstorm", response_model=CreativeResponse)
async def cr_brainstorm(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.brainstorm(**_kwargs(request)))


@router.post("/generate", response_model=CreativeResponse)
async def cr_generate(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.generate(**_kwargs(request)))


@router.post("/variants", response_model=CreativeResponse)
async def cr_variants(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.variants(**_kwargs(request)))


@router.post("/improve", response_model=CreativeResponse)
async def cr_improve(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.improve(**_kwargs(request)))


@router.post("/image", response_model=CreativeResponse)
async def cr_image(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.image_request(**_kwargs(request)))


@router.post("/video/storyboard", response_model=CreativeResponse)
async def cr_storyboard(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.video_storyboard(**_kwargs(request)))


@router.post("/video", response_model=CreativeResponse)
async def cr_video(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.video_request(**_kwargs(request)))


@router.post("/draft", response_model=CreativeResponse)
async def cr_draft(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.draft(**_kwargs(request)))


@router.post("/preview", response_model=CreativeResponse)
async def cr_preview(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.preview(**_kwargs(request)))


@router.post("/select", response_model=CreativeResponse)
async def cr_select(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.select(**_kwargs(request)))


@router.post("/job/status", response_model=CreativeResponse)
async def cr_job(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.job_status(**_kwargs(request)))


@router.post("/publish-handoff", response_model=CreativeResponse)
async def cr_publish(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.publish_handoff(**_kwargs(request)))


@router.post("/assist", response_model=CreativeResponse)
async def cr_assist(request: CreativeRequest) -> CreativeResponse:
    return _resp(creative_intelligence_engine.assist(**_kwargs(request)))
