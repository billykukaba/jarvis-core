"""Public Trust & Safety API — /v1/jarvis/trust/*"""

from __future__ import annotations

from fastapi import APIRouter

from app.services.engine_registry import trust_safety_suite
from app.trust_safety.schemas import (
    TrustSafetyAssistResponse,
    TrustSafetyFeedbackRequest,
    TrustSafetyRequest,
)

router = APIRouter(prefix="/v1/jarvis/trust", tags=["jarvis-trust-v1"])


def _to_response(data: dict) -> TrustSafetyAssistResponse:
    return TrustSafetyAssistResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        riskLevel=str(data.get("riskLevel") or "none"),
        riskScore=float(data.get("riskScore") or 0),
        trustScore=data.get("trustScore"),
        recommendations=list(data.get("recommendations") or []),
        warnings=list(data.get("warnings") or []),
        explain=list(data.get("explain") or []),
        findings=list(data.get("findings") or []),
        requiresConfirmation=bool(data.get("requiresConfirmation")),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


def _kwargs(request: TrustSafetyRequest) -> dict:
    return {
        "user_id": request.userId,
        "text": request.text,
        "event_type": request.eventType,
        "surface": request.surface,
        "media_type": request.mediaType,
        "media_hints": request.mediaHints,
        "signals": request.signals,
        "consent_analyze": request.consentAnalyze,
        "context": request.context,
    }


@router.post("/analyze", response_model=TrustSafetyAssistResponse)
async def trust_analyze(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.analyze(**_kwargs(request)))


@router.post("/risk", response_model=TrustSafetyAssistResponse)
async def trust_risk(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.assess_risk(**_kwargs(request)))


@router.post("/content", response_model=TrustSafetyAssistResponse)
async def trust_content(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.content_safety(**_kwargs(request)))


@router.post("/account", response_model=TrustSafetyAssistResponse)
async def trust_account(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.account_protect(**_kwargs(request)))


@router.post("/conversation", response_model=TrustSafetyAssistResponse)
async def trust_conversation(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.conversation_protect(**_kwargs(request)))


@router.post("/score", response_model=TrustSafetyAssistResponse)
async def trust_score(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.trust_score(**_kwargs(request)))


@router.post("/incidents", response_model=TrustSafetyAssistResponse)
async def trust_incidents(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.list_incidents(**_kwargs(request)))


@router.post("/assist", response_model=TrustSafetyAssistResponse)
async def trust_assist(request: TrustSafetyRequest) -> TrustSafetyAssistResponse:
    return _to_response(trust_safety_suite.assist(**_kwargs(request)))


@router.post("/feedback", response_model=TrustSafetyAssistResponse)
async def trust_feedback(
    request: TrustSafetyFeedbackRequest,
) -> TrustSafetyAssistResponse:
    return _to_response(
        trust_safety_suite.record_feedback(
            user_id=request.userId,
            kind=request.kind,
            accepted=request.accepted,
            suggestion=request.suggestion,
            consent_personalize=request.consentPersonalize,
        )
    )
