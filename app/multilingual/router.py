"""Public Multilingual API — /v1/jarvis/multilingual/*"""

from __future__ import annotations

from fastapi import APIRouter

from app.multilingual.schemas import (
    MultilingualAssistResponse,
    MultilingualFeedbackRequest,
    MultilingualPrefsRequest,
    MultilingualRequest,
)
from app.services.engine_registry import multilingual_suite

router = APIRouter(prefix="/v1/jarvis/multilingual", tags=["jarvis-multilingual-v1"])


def _to_response(data: dict) -> MultilingualAssistResponse:
    return MultilingualAssistResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        detectedLocale=data.get("detectedLocale"),
        sourceLocale=data.get("sourceLocale"),
        targetLocale=data.get("targetLocale"),
        translatedText=data.get("translatedText"),
        translations=list(data.get("translations") or []),
        suggestions=list(data.get("suggestions") or []),
        warnings=list(data.get("warnings") or []),
        explain=list(data.get("explain") or []),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: MultilingualRequest) -> dict:
    return {
        "user_id": request.userId,
        "text": request.text,
        "source_locale": request.sourceLocale,
        "target_locale": request.targetLocale,
        "surface": request.surface,
        "session_id": request.sessionId,
        "polyglot": request.polyglot,
        "consent_store_prefs": request.consentStorePrefs,
        "consent_persist_translation": request.consentPersistTranslation,
        "voice_hint": request.voiceHint,
        "context": request.context,
    }


@router.post("/detect", response_model=MultilingualAssistResponse)
async def ml_detect(request: MultilingualRequest) -> MultilingualAssistResponse:
    return _to_response(multilingual_suite.detect(**_kwargs(request)))


@router.post("/translate", response_model=MultilingualAssistResponse)
async def ml_translate(request: MultilingualRequest) -> MultilingualAssistResponse:
    return _to_response(multilingual_suite.translate(**_kwargs(request)))


@router.post("/polyglot", response_model=MultilingualAssistResponse)
async def ml_polyglot(request: MultilingualRequest) -> MultilingualAssistResponse:
    return _to_response(multilingual_suite.polyglot_turn(**_kwargs(request)))


@router.post("/content", response_model=MultilingualAssistResponse)
async def ml_content(request: MultilingualRequest) -> MultilingualAssistResponse:
    return _to_response(multilingual_suite.content_translate(**_kwargs(request)))


@router.post("/voice", response_model=MultilingualAssistResponse)
async def ml_voice(request: MultilingualRequest) -> MultilingualAssistResponse:
    return _to_response(multilingual_suite.voice_translate(**_kwargs(request)))


@router.post("/prefs/get", response_model=MultilingualAssistResponse)
async def ml_prefs_get(request: MultilingualRequest) -> MultilingualAssistResponse:
    return _to_response(multilingual_suite.get_prefs(**_kwargs(request)))


@router.post("/prefs/set", response_model=MultilingualAssistResponse)
async def ml_prefs_set(request: MultilingualPrefsRequest) -> MultilingualAssistResponse:
    return _to_response(
        multilingual_suite.set_prefs(
            user_id=request.userId,
            primary_locale=request.primaryLocale,
            secondary_locales=request.secondaryLocales,
            display_mode=request.displayMode,
            consent_store_prefs=request.consentStorePrefs,
        )
    )


@router.post("/assist", response_model=MultilingualAssistResponse)
async def ml_assist(request: MultilingualRequest) -> MultilingualAssistResponse:
    return _to_response(multilingual_suite.assist(**_kwargs(request)))


@router.post("/feedback", response_model=MultilingualAssistResponse)
async def ml_feedback(
    request: MultilingualFeedbackRequest,
) -> MultilingualAssistResponse:
    return _to_response(
        multilingual_suite.record_feedback(
            user_id=request.userId,
            kind=request.kind,
            accepted=request.accepted,
            suggestion=request.suggestion,
            target_locale=request.targetLocale,
            consent_personalize=request.consentPersonalize,
        )
    )
