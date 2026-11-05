"""FastAPI routes for Discover Action / Intelligence Layer (Phase 1).

Uses dict bodies so the router loads independently of pydantic variants.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body

from app.discover_action.schemas import (
    DiscoverEventDispatchRequest,
    DiscoverPlanRequest,
    DiscoverSessionSnapshot,
)
from app.services.engine_registry import discover_action_engine

discover_action_router = APIRouter(tags=["Discover Action Layer"])


def _snapshot(data: dict[str, Any] | None) -> DiscoverSessionSnapshot | None:
    if not data:
        return None
    return DiscoverSessionSnapshot(
        surface=str(data.get("surface", "discover")),
        section=str(data.get("section", "trends")),
        user_id=str(data.get("user_id", "local")),
        content_id=data.get("content_id"),
        publication_id=data.get("publication_id") or data.get("content_id"),
        author_id=data.get("author_id"),
        trend_id=data.get("trend_id"),
        topic_title=data.get("topic_title"),
        category=data.get("category"),
        filters=list(data.get("filters") or []),
        search_query=data.get("search_query"),
        active_author=data.get("active_author"),
        active_ranking=data.get("active_ranking"),
        ranking_period=data.get("ranking_period"),
        language=str(data.get("language", "FR")),
        caption=str(data.get("caption") or ""),
        content_type=str(data.get("content_type") or "publication"),
        preferences=dict(data.get("preferences") or {}),
        allowed_categories=list(data.get("allowed_categories") or []),
        blocked_categories=list(data.get("blocked_categories") or []),
        recent_topics=list(data.get("recent_topics") or []),
        conversation_context_id=data.get("conversation_context_id"),
        omni_enabled=bool(data.get("omni_enabled", True)),
        metadata=dict(data.get("metadata") or {}),
    )


def _plan_request(body: dict[str, Any]) -> DiscoverPlanRequest:
    return DiscoverPlanRequest(
        text=str(body.get("text", "")),
        user_id=str(body.get("user_id", "local")),
        context=_snapshot(body.get("context")),
        pending_plan_id=body.get("pending_plan_id"),
        confirm=body.get("confirm"),
        pending_ambiguity_id=body.get("pending_ambiguity_id"),
        selected_candidate=body.get("selected_candidate"),
        execute=bool(body.get("execute", False)),
        surface=str(body.get("surface", "discover")),
    )


@discover_action_router.post("/discover_action/plan")
async def build_discover_plan(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return discover_action_engine.plan_from_utterance(_plan_request(body)).to_dict()


@discover_action_router.post("/discover_action/orchestrate")
async def orchestrate_discover(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Intent → Context → specialized agents → Plan (+ Action Layer if execute)."""
    return discover_action_engine.handle(_plan_request(body)).to_dict()


@discover_action_router.post("/discover_action/execute")
async def execute_discover_plan(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Orchestrate with Action Layer execution enabled."""
    req = _plan_request(body)
    req.execute = True
    return discover_action_engine.handle(req).to_dict()


@discover_action_router.post("/discover_action/intent")
async def resolve_discover_intent(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return discover_action_engine.resolve_intent(
        str(body.get("text", "")),
        content_id=body.get("content_id"),
    )


@discover_action_router.post("/discover_action/context")
async def build_discover_context(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    from dataclasses import asdict

    snap = discover_action_engine.context_agent.build(
        _snapshot(body.get("context")),
        user_id=str(body.get("user_id", "local")),
        session_store=discover_action_engine.session_store,
    )
    return asdict(snap)


@discover_action_router.post("/discover_action/events")
async def dispatch_discover_event(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    req = DiscoverEventDispatchRequest(
        user_id=str(body.get("user_id", "local")),
        event=str(body.get("event", "")),
        payload=dict(body.get("payload") or {}),
    )
    return discover_action_engine.dispatch_event(req).to_dict()
