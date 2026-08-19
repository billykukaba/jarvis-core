"""Public Voice First API — /v1/jarvis/voice/*"""

from __future__ import annotations

from fastapi import APIRouter

from app.services.engine_registry import voice_runtime_manager
from app.voice_runtime.schemas import (
    VoiceSessionResponse,
    VoiceSessionStartRequest,
    VoiceSttRequest,
    VoiceTtsRequest,
    VoiceTurnResponse,
    VoiceUtteranceRequest,
    VoiceWakeCheckRequest,
)

router = APIRouter(prefix="/v1/jarvis/voice", tags=["jarvis-voice-v1"])


@router.post("/session/start", response_model=VoiceSessionResponse)
async def voice_session_start(request: VoiceSessionStartRequest) -> VoiceSessionResponse:
    data = voice_runtime_manager.start_session(
        request.userId,
        locale=request.locale or "fr_FR",
        always_on_prepared=request.alwaysOnPrepared,
    )
    return VoiceSessionResponse(**data)


@router.get("/session/{user_id}", response_model=VoiceSessionResponse)
async def voice_session_get(user_id: str) -> VoiceSessionResponse:
    data = voice_runtime_manager.get_session(user_id)
    return VoiceSessionResponse(**data)


@router.post("/session/{user_id}/stop", response_model=VoiceSessionResponse)
async def voice_session_stop(user_id: str) -> VoiceSessionResponse:
    data = voice_runtime_manager.stop_session(user_id)
    return VoiceSessionResponse(**data)


@router.post("/session/{user_id}/utterance", response_model=VoiceTurnResponse)
async def voice_utterance(user_id: str, request: VoiceUtteranceRequest) -> VoiceTurnResponse:
    data = voice_runtime_manager.process_utterance(
        user_id,
        request.text,
        context=request.context,
        source=request.source,
        locale=request.locale,
    )
    return VoiceTurnResponse(
        success=bool(data.get("success")),
        sessionId=str(data.get("sessionId") or ""),
        action=str(data.get("action") or "UNKNOWN"),
        message=str(data.get("message") or ""),
        payload=dict(data.get("payload") or {}),
        requires_confirmation=bool(data.get("requires_confirmation", False)),
        voice=data.get("voice") or {},
    )


@router.post("/wake/check")
async def voice_wake_check(request: VoiceWakeCheckRequest) -> dict:
    return voice_runtime_manager.check_wake(request.text)


@router.post("/stt/recognize")
async def voice_stt_recognize(request: VoiceSttRequest) -> dict:
    return voice_runtime_manager.stt.recognize(
        transcript_hint=request.transcriptHint,
        audio_base64=request.audioBase64,
        locale=request.locale,
        accent_hint=request.accentHint,
    )


@router.post("/tts/synthesize")
async def voice_tts_synthesize(request: VoiceTtsRequest) -> dict:
    return await voice_runtime_manager.tts.synthesize(
        request.text,
        voice=request.voice,
        interruptible=request.interruptible,
    )
