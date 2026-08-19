"""Public Memory API — host-facing, never exposes internal stores."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.memory_personalization.schemas import (
    MemoryAssistResponse,
    MemoryContextResponse,
    MemoryEventRequest,
    MemoryForgetRequest,
    MemoryLayerRequest,
    MemoryOkResponse,
    MemoryPreferenceRequest,
    MemoryRememberRequest,
    MemoryResolveRequest,
    MemorySearchRequest,
    MemorySummaryResponse,
)
from app.services.engine_registry import memory_personalization_engine

router = APIRouter(tags=["jarvis-memory-v1"])


@router.get(
    "/memory/{user_id}/context",
    response_model=MemoryContextResponse,
)
async def get_memory_context(user_id: str) -> MemoryContextResponse:
    data = memory_personalization_engine.get_context(user_id)
    return MemoryContextResponse(**data)


@router.get(
    "/memory/{user_id}/summary",
    response_model=MemorySummaryResponse,
)
async def get_memory_summary(user_id: str) -> MemorySummaryResponse:
    data = memory_personalization_engine.get_summary(user_id)
    return MemorySummaryResponse(**data)


@router.post(
    "/memory/{user_id}/remember",
    response_model=MemoryOkResponse,
)
async def remember(user_id: str, request: MemoryRememberRequest) -> MemoryOkResponse:
    if not request.text.strip():
        raise HTTPException(status_code=422, detail="text required")
    note = memory_personalization_engine.remember(
        user_id,
        request.text,
        kind=request.kind,
        metadata=request.metadata,
        consent_store=request.consentStore,
    )
    if note.get("ok") is False:
        return MemoryOkResponse(success=False, message=str(note.get("message") or ""), data=note)
    return MemoryOkResponse(
        message="Souvenir enregistré.",
        data={"note": note},
    )


@router.get("/memory/{user_id}/preferences")
async def get_preferences(user_id: str) -> dict:
    return {
        "userId": user_id,
        "preferences": memory_personalization_engine.get_preferences(user_id),
    }


@router.put(
    "/memory/{user_id}/preferences",
    response_model=MemoryOkResponse,
)
async def put_preference(
    user_id: str,
    request: MemoryPreferenceRequest,
) -> MemoryOkResponse:
    try:
        memory_personalization_engine.set_preference(
            user_id,
            request.key,
            request.value,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return MemoryOkResponse(
        message="Préférence mise à jour.",
        data={"key": request.key, "value": request.value},
    )


@router.delete(
    "/memory/{user_id}/preferences/{key}",
    response_model=MemoryOkResponse,
)
async def delete_preference(user_id: str, key: str) -> MemoryOkResponse:
    deleted = memory_personalization_engine.delete_preference(user_id, key)
    if not deleted:
        raise HTTPException(status_code=404, detail="preference not found")
    return MemoryOkResponse(message="Préférence supprimée.", data={"key": key})


@router.post(
    "/memory/{user_id}/event",
    response_model=MemoryOkResponse,
)
async def ingest_event(user_id: str, request: MemoryEventRequest) -> MemoryOkResponse:
    memory_personalization_engine.ingest_event(
        user_id,
        event_type=request.eventType,
        screen=request.screen,
        action=request.action,
        topic=request.topic,
        payload=request.payload,
    )
    return MemoryOkResponse(message="Événement mémorisé.")


@router.delete(
    "/memory/{user_id}",
    response_model=MemoryOkResponse,
)
async def wipe_memory(user_id: str) -> MemoryOkResponse:
    memory_personalization_engine.wipe_user(user_id)
    return MemoryOkResponse(message="Mémoire utilisateur effacée.")


# --- Étape 15 Context Memory extensions ---


@router.post(
    "/memory/{user_id}/search",
    response_model=MemoryAssistResponse,
)
async def search_memory(
    user_id: str, request: MemorySearchRequest
) -> MemoryAssistResponse:
    data = memory_personalization_engine.search_memory(
        user_id, request.query, limit=request.limit
    )
    return MemoryAssistResponse(
        success=True,
        message=str(data.get("message") or ""),
        results=list(data.get("results") or []),
        autoApplied=False,
        ephemeral=True,
        latencyMs=data.get("latencyMs"),
        payload=dict(data.get("payload") or {}),
    )


@router.get("/memory/{user_id}/items")
async def list_memory_items(
    user_id: str,
    kind: str | None = Query(default=None),
    limit: int = Query(default=40, ge=1, le=100),
) -> dict:
    items = memory_personalization_engine.list_items(
        user_id, kind=kind, limit=limit
    )
    return {"userId": user_id, "count": len(items), "items": items}


@router.post(
    "/memory/{user_id}/forget",
    response_model=MemoryOkResponse,
)
async def forget_memory(
    user_id: str, request: MemoryForgetRequest
) -> MemoryOkResponse:
    result = memory_personalization_engine.forget_item(user_id, request.itemId)
    return MemoryOkResponse(
        success=bool(result.get("ok")),
        message=str(result.get("message") or ""),
        data=result,
    )


@router.post(
    "/memory/{user_id}/layers",
    response_model=MemoryOkResponse,
)
async def set_memory_layer(
    user_id: str, request: MemoryLayerRequest
) -> MemoryOkResponse:
    result = memory_personalization_engine.set_layer_enabled(
        user_id, request.layer, request.enabled
    )
    return MemoryOkResponse(
        success=bool(result.get("ok")),
        message=str(result.get("message") or ""),
        data=result,
    )


@router.post(
    "/memory/{user_id}/resolve",
    response_model=MemoryAssistResponse,
)
async def resolve_memory_context(
    user_id: str, request: MemoryResolveRequest
) -> MemoryAssistResponse:
    resolved = memory_personalization_engine.resolve_referential_command(
        user_id, request.text
    )
    return MemoryAssistResponse(
        success=True,
        message=(resolved or {}).get("message")
        or "Aucune référence mémoire trouvée.",
        resolved=resolved,
        autoApplied=False,
        ephemeral=True,
        payload={"kind": (resolved or {}).get("payload", {}).get("kind")},
    )


@router.post(
    "/memory/{user_id}/assist",
    response_model=MemoryAssistResponse,
)
async def memory_assist(
    user_id: str, request: MemoryResolveRequest
) -> MemoryAssistResponse:
    data = memory_personalization_engine.analyze_context(user_id, request.text)
    return MemoryAssistResponse(
        success=True,
        message=str(data.get("message") or ""),
        context=dict(data.get("context") or {}),
        resolved=data.get("resolved"),
        layers=dict(data.get("layers") or {}),
        autoApplied=False,
        ephemeral=True,
        latencyMs=data.get("latencyMs"),
    )
