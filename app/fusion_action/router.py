"""FastAPI routes for Fusion Action / Intelligence Layer.

Uses dict responses so the router loads even if pydantic models differ.
Engine itself is stdlib-only.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Body, HTTPException, status

from app.fusion_action.schemas import (
    FusionActionResultModel,
    FusionAutomationCreateRequest,
    FusionEventDispatchRequest,
    FusionPlanRequest,
    FusionSessionSnapshot,
)
from app.services.engine_registry import fusion_action_engine

fusion_action_router = APIRouter(tags=["Fusion Action Layer"])


def _snapshot(data: dict[str, Any] | None) -> FusionSessionSnapshot | None:
    if not data:
        return None
    return FusionSessionSnapshot(
        fusion_id=data.get("fusion_id"),
        title=data.get("title"),
        local_user=data.get("local_user"),
        local_role=data.get("local_role", "participant"),
        viewing_room_id=data.get("viewing_room_id", "main"),
        viewing_room_name=data.get("viewing_room_name", "Main Room"),
        participants=list(data.get("participants") or []),
        participant_roles=dict(data.get("participant_roles") or {}),
        rooms=list(data.get("rooms") or []),
        breakout_rooms=list(data.get("breakout_rooms") or []),
        stage_primary=data.get("stage_primary"),
        stage_participants=list(data.get("stage_participants") or []),
        active_activity=data.get("active_activity"),
        shared_content=data.get("shared_content"),
        captions_active=bool(data.get("captions_active", False)),
        translation_active=bool(data.get("translation_active", False)),
        preferred_language=data.get("preferred_language", "fr"),
        recent_events=list(data.get("recent_events") or []),
        recent_messages=list(data.get("recent_messages") or []),
        tasks=list(data.get("tasks") or []),
        decisions=list(data.get("decisions") or []),
        omni_enabled=bool(data.get("omni_enabled", True)),
        metadata=dict(data.get("metadata") or {}),
    )


def _plan_request(body: dict[str, Any]) -> FusionPlanRequest:
    return FusionPlanRequest(
        text=str(body.get("text", "")),
        user_id=str(body.get("user_id", "local")),
        context=_snapshot(body.get("context")),
        last_room=body.get("last_room"),
        pending_plan_id=body.get("pending_plan_id"),
        confirm=body.get("confirm"),
        pending_ambiguity_id=body.get("pending_ambiguity_id"),
        selected_candidate=body.get("selected_candidate"),
        execute=bool(body.get("execute", False)),
        max_retries=int(body.get("max_retries", 1)),
        surface=str(body.get("surface", "fusion")),
    )


@fusion_action_router.post("/fusion_action/context")
async def build_universal_fusion_context(
    body: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Build Universal Fusion Context (adapter over ContextEngine + session)."""
    user_id = str(body.get("user_id", "local"))
    surface = str(body.get("surface", "fusion"))
    uni = fusion_action_engine.universal_context.build(
        user_id=user_id,
        surface=surface,
        fusion=_snapshot(body.get("context")),
        preferred_language=body.get("preferred_language"),
        extras=dict(body.get("extras") or {}),
    )
    return uni.to_dict()


@fusion_action_router.post("/fusion_action/plan")
async def build_fusion_plan(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return fusion_action_engine.plan_from_utterance(_plan_request(body)).to_dict()


@fusion_action_router.post("/fusion_action/orchestrate")
async def orchestrate_fusion(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Full Intent → Context → Plan → (optional Action Layer) → Result."""
    return fusion_action_engine.handle(_plan_request(body)).to_dict()


@fusion_action_router.post("/fusion_action/execute")
async def execute_fusion_plan(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Plan + execute via Action Layer (progress / partial / rollback proposal)."""
    req = _plan_request(body)
    req.execute = True
    return fusion_action_engine.handle(req).to_dict()


@fusion_action_router.post("/fusion_action/intent")
async def resolve_fusion_intent(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    intent = fusion_action_engine.intent_agent.resolve(
        str(body.get("text", "")),
        has_pending_confirmation=bool(body.get("pending_plan_id")),
        last_room=body.get("last_room"),
    )
    return asdict(intent)


@fusion_action_router.post("/fusion_action/explain")
async def explain_fusion_action(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    from app.fusion_action.schemas import FusionExplainRequest

    resp = fusion_action_engine.explain(
        FusionExplainRequest(
            text=str(body.get("text", "")),
            action=body.get("action"),
            user_id=str(body.get("user_id", "local")),
            context=_snapshot(body.get("context")),
            last_denial_reason=body.get("last_denial_reason"),
        )
    )
    return resp.to_dict()


@fusion_action_router.post("/fusion_action/plan/{plan_id}/cancel")
async def cancel_running_plan(plan_id: str) -> dict[str, Any]:
    fusion_action_engine.action_layer.request_cancel(plan_id)
    return {"cancelled": True, "plan_id": plan_id}


@fusion_action_router.post("/fusion_action/plan/{plan_id}/result")
async def record_plan_result(
    plan_id: str,
    body: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    result = FusionActionResultModel(
        success=bool(body.get("success")),
        action=str(body.get("action", "")),
        message=str(body.get("message", "")),
        error=body.get("error"),
        reason=body.get("reason"),
        permission_denied=bool(body.get("permission_denied", False)),
        agent=body.get("agent"),
        code=body.get("code"),
        affected=dict(body.get("affected") or {}),
        status=body.get("status"),
    )
    user_id = str(body.get("user_id", "local"))
    plan = fusion_action_engine.record_step_result(user_id, plan_id, result)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    return plan.to_dict()


@fusion_action_router.post("/fusion_action/automations")
async def create_fusion_automation(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    req = FusionAutomationCreateRequest(
        text=str(body.get("text", "")),
        user_id=str(body.get("user_id", "local")),
        context=_snapshot(body.get("context")),
        session_only=bool(body.get("session_only", True)),
    )
    rule = fusion_action_engine.create_automation_from_utterance(req)
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not parse automation from utterance",
        )
    return asdict(rule)


@fusion_action_router.get("/fusion_action/automations/{user_id}")
async def list_fusion_automations(user_id: str) -> list[dict[str, Any]]:
    return [asdict(r) for r in fusion_action_engine.list_automations(user_id)]


@fusion_action_router.post("/fusion_action/automations/{user_id}/{automation_id}/cancel")
async def cancel_fusion_automation(user_id: str, automation_id: str) -> dict[str, Any]:
    ok = fusion_action_engine.cancel_automation(user_id, automation_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Automation not found")
    return {"cancelled": True, "automation_id": automation_id}


@fusion_action_router.post("/fusion_action/events")
async def dispatch_fusion_event(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    req = FusionEventDispatchRequest(
        user_id=str(body.get("user_id", "local")),
        event=str(body.get("event", "")),
        fusion_id=body.get("fusion_id"),
        room_id=body.get("room_id"),
        payload=dict(body.get("payload") or {}),
    )
    resp = fusion_action_engine.dispatch_event(req)
    return asdict(resp)


@fusion_action_router.post("/fusion_action/recap")
async def build_fusion_recap(body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """Build structured FusionRecap (QUICK / STANDARD / DETAILED)."""
    req = _plan_request(body)
    level = str(body.get("level") or "STANDARD")
    text = body.get("text") or f"Fais-moi le résumé {level.lower()}"
    req.text = str(text)
    req.execute = False
    result = fusion_action_engine.handle(req)
    return {
        "status": result.status.value
        if hasattr(result.status, "value")
        else result.status,
        "message": result.message,
        "recap": result.recap
        or fusion_action_engine.build_recap(
            context=req.context,
            user_id=req.user_id,
            level=level,
        ),
    }


@fusion_action_router.get("/fusion_action/permissions/matrix")
async def fusion_permission_matrix() -> dict[str, list[str]]:
    return fusion_action_engine.permission_gate.matrix_snapshot()
