"""FastAPI routes for Chat Action / Intelligence Layer (Phase 1).

Uses dict bodies so the router loads independently of pydantic variants.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body

from app.chat_action.schemas import (
    ChatEventDispatchRequest,
    ChatPlanRequest,
    ChatSessionSnapshot,
)
from app.services.engine_registry import chat_action_engine

chat_action_router = APIRouter(tags=["Chat Action Layer"])


def _snapshot(data: dict[str, Any] | None) -> ChatSessionSnapshot | None:
    if not data:
        return None
    return ChatSessionSnapshot(
        conversation_id=data.get("conversation_id"),
        title=data.get("title"),
        local_user=data.get("local_user"),
        local_role=data.get("local_role", "member"),
        is_group=bool(data.get("is_group", False)),
        participants=list(data.get("participants") or []),
        participant_ids=list(data.get("participant_ids") or []),
        selected_message_id=data.get("selected_message_id"),
        selected_media_ref=data.get("selected_media_ref"),
        selected_status_id=data.get("selected_status_id"),
        current_search=data.get("current_search"),
        recent_messages=list(data.get("recent_messages") or []),
        known_contacts=list(data.get("known_contacts") or []),
        pending_invitations=list(data.get("pending_invitations") or []),
        omni_enabled=bool(data.get("omni_enabled", True)),
        metadata=dict(data.get("metadata") or {}),
    )


def _plan_request(body: dict[str, Any]) -> ChatPlanRequest:
    return ChatPlanRequest(
        text=str(body.get("text", "")),
        user_id=str(body.get("user_id", "local")),
        context=_snapshot(body.get("context")),
        last_contact=body.get("last_contact"),
        pending_plan_id=body.get("pending_plan_id"),
        confirm=body.get("confirm"),
        pending_ambiguity_id=body.get("pending_ambiguity_id"),
        selected_candidate=body.get("selected_candidate"),
        execute=bool(body.get("execute", False)),
        surface=str(body.get("surface", "chat")),
    )


@chat_action_router.post("/chat_action/plan")
async def build_chat_plan(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return chat_action_engine.plan_from_utterance(_plan_request(body)).to_dict()


@chat_action_router.post("/chat_action/orchestrate")
async def orchestrate_chat(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Intent → Context → specialized agents → Plan (Phase 1)."""
    return chat_action_engine.handle(_plan_request(body)).to_dict()


@chat_action_router.post("/chat_action/intent")
async def resolve_chat_intent(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return chat_action_engine.resolve_intent(
        str(body.get("text", "")),
        last_contact=body.get("last_contact"),
    )


@chat_action_router.post("/chat_action/context")
async def build_chat_context(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    from dataclasses import asdict

    snap = chat_action_engine.context_agent.build(
        _snapshot(body.get("context")),
        user_id=str(body.get("user_id", "local")),
        extras=dict(body.get("extras") or {}),
        session_store=chat_action_engine.session_store,
    )
    return asdict(snap)


@chat_action_router.post("/chat_action/execute")
async def execute_chat_plan(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Orchestrate with Action Layer execution enabled."""
    req = _plan_request(body)
    req.execute = True
    return chat_action_engine.handle(req).to_dict()


@chat_action_router.post("/chat_action/status_count")
async def chat_status_count(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    statuses = list(body.get("statuses") or [])
    return chat_action_engine.status_count_for(statuses).to_dict()


@chat_action_router.post("/chat_action/status_viewed")
async def chat_status_viewed(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return chat_action_engine.mark_status_read(
        user_id=str(body.get("user_id", "local")),
        status_id=str(body.get("status_id", "")),
        statuses=list(body.get("statuses") or []) or None,
    ).to_dict()


@chat_action_router.post("/chat_action/events")
async def dispatch_chat_event(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    req = ChatEventDispatchRequest(
        user_id=str(body.get("user_id", "local")),
        event=str(body.get("event", "")),
        conversation_id=body.get("conversation_id"),
        payload=dict(body.get("payload") or {}),
    )
    return chat_action_engine.dispatch_event(req).to_dict()
