"""Public API Gateway — sole host-facing HTTP surface for JARVIS Core.

Hosts (FUNET, future apps) talk here. They never import internal engines.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.chat.chat_engine import ChatEngine
from app.public_api.schemas import (
    JarvisChatRequest,
    JarvisChatResponse,
    JarvisStatusResponse,
    JarvisTurnRequest,
    JarvisTurnResponse,
    PUBLIC_HTTP_ENDPOINTS,
)
from app.jarvis_core.core_engine import process_jarvis_core
from app.services.engine_registry import (
    chat_engine,
    context_engine,
    funet_realtime_awareness,
    memory_personalization_engine,
    official_knowledge_base,
    personality_engine,
)

router = APIRouter(prefix="/v1/jarvis", tags=["jarvis-public-v1"])


@router.get("/status", response_model=JarvisStatusResponse)
async def jarvis_status() -> JarvisStatusResponse:
    return JarvisStatusResponse()


@router.get("/contract")
async def jarvis_contract() -> dict:
    """Machine-readable public contract (for host SDKs / docs)."""
    return {
        "version": "v1",
        "endpoints": list(PUBLIC_HTTP_ENDPOINTS),
        "turn": {
            "path": "POST /v1/jarvis/turn",
            "description": "Single intelligence turn — reasoning, commands, reply",
        },
        "chat": {
            "path": "POST /v1/jarvis/chat/{userId}",
            "description": "Chat-only reply (UI conversation)",
        },
        "rules": [
            "Hosts send text + context only — never audio internals.",
            "Hosts execute actions locally from the action field.",
            "Hosts must not call internal CRUD engine routers.",
        ],
    }


@router.post("/turn", response_model=JarvisTurnResponse)
async def jarvis_turn(request: JarvisTurnRequest) -> JarvisTurnResponse:
    """Official host entry — unique live intelligence turn."""
    context = dict(request.context or {})
    if request.sessionId:
        context.setdefault("session_id", request.sessionId)
    if request.locale:
        context.setdefault("user_language", request.locale)

    result = process_jarvis_core(
        user_id=request.userId,
        text=request.text,
        source=request.source,
        context=context,
        chat_engine=chat_engine,
        personality_engine=personality_engine,
        awareness=funet_realtime_awareness,
        funet_context_engine=context_engine,
        official_knowledge=official_knowledge_base,
        memory=memory_personalization_engine,
    )
    payload = dict(result.get("payload") or {})
    payload.setdefault("api", "v1")
    # Voice directives for host TTS/listen loop (Étape 3).
    if str(request.source or "").startswith("funet_voice") or request.source == "funet_voice":
        from app.voice_runtime.schemas import VoiceDirectives, VoicePhase

        action = str(result.get("action") or "UNKNOWN")
        phase = VoicePhase.clarifying if action == "CLARIFY" else VoicePhase.speaking
        voice = VoiceDirectives(
            phase=phase,
            speak=True,
            listenAfter=True,
            neverSilent=True,
            interruptible=True,
        )
        payload.setdefault("voice", voice.model_dump())
        payload.setdefault("voice_runtime", True)
        # Never silent
        message = str(result.get("message") or "").strip()
        if not message:
            message = (
                "Je n'ai pas compris votre demande. Pouvez-vous reformuler ?"
                if action in {"UNKNOWN", "CLARIFY"}
                else "C'est fait."
            )
            result = dict(result)
            result["message"] = message

    return JarvisTurnResponse(
        success=bool(result.get("success")),
        action=str(result.get("action") or "UNKNOWN"),
        message=str(result.get("message") or ""),
        payload=payload,
        requires_confirmation=bool(result.get("requires_confirmation", False)),
    )


@router.post("/chat/{user_id}", response_model=JarvisChatResponse)
async def jarvis_chat(user_id: str, request: JarvisChatRequest) -> JarvisChatResponse:
    """Chat UI path — same Core intelligence as /turn; reply text only."""
    result = process_jarvis_core(
        user_id=user_id,
        text=request.message,
        source="funet_chat",
        context=request.context,
        chat_engine=chat_engine,
        personality_engine=personality_engine,
        awareness=funet_realtime_awareness,
        funet_context_engine=context_engine,
        official_knowledge=official_knowledge_base,
        memory=memory_personalization_engine,
    )
    message = str(result.get("message") or "").strip()
    if not message:
        engine: ChatEngine = chat_engine
        message = engine.generate_funet_reply(
            user_id=user_id,
            message=request.message,
            screen=(request.context or {}).get("current_screen", ""),
            snapshot=request.context or {},
        )
        message = personality_engine.style_reply(user_id, message)
    return JarvisChatResponse(reply=message)
