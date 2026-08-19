"""Public Goal API — /v1/jarvis/goals/*"""

from __future__ import annotations

from fastapi import APIRouter

from app.goal_collaboration.schemas import (
    GoalAssistResponse,
    GoalFeedbackRequest,
    GoalRequest,
)
from app.services.engine_registry import goal_collaboration_suite

router = APIRouter(prefix="/v1/jarvis/goals", tags=["jarvis-goals-v1"])


def _to_response(data: dict) -> GoalAssistResponse:
    payload = dict(data.get("payload") or {})
    if data.get("needsUserChoice") is not None:
        payload.setdefault("needsUserChoice", data.get("needsUserChoice"))
    if data.get("requiresConfirmation") is not None:
        payload.setdefault("requiresConfirmation", data.get("requiresConfirmation"))
    return GoalAssistResponse(
        success=bool(data.get("success", True)),
        message=str(data.get("message") or ""),
        goal=dict(data.get("goal") or {}),
        goals=list(data.get("goals") or []),
        steps=list(data.get("steps") or []),
        suggestions=list(data.get("suggestions") or []),
        reminders=list(data.get("reminders") or []),
        warnings=list(data.get("warnings") or []),
        explain=list(data.get("explain") or []),
        progressPercent=data.get("progressPercent"),
        autoApplied=False,
        ephemeral=bool(data.get("ephemeral", True)),
        latencyMs=data.get("latencyMs"),
        payload=payload,
    )


def _kwargs(request: GoalRequest) -> dict:
    return {
        "user_id": request.userId,
        "goal_id": request.goalId,
        "run_id": request.runId,
        "title": request.title,
        "description": request.description,
        "question": request.question,
        "status": request.status,
        "priority": request.priority,
        "progress": request.progress,
        "steps": request.steps,
        "participants": request.participants,
        "visibility": request.visibility,
        "surface": request.surface,
        "consent_store": request.consentStore,
        "consent_personalize": request.consentPersonalize,
        "confirm": request.confirm,
        "confirm_replan": request.confirmReplan,
        "force_fail": request.forceFail,
        "force": request.force,
        "host_result": request.hostResult or None,
        "context": request.context,
    }


@router.post("/context", response_model=GoalAssistResponse)
async def goals_context(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.goal_context(**_kwargs(request)))


@router.post("/upsert", response_model=GoalAssistResponse)
async def goals_upsert(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.upsert(**_kwargs(request)))


@router.post("/list", response_model=GoalAssistResponse)
async def goals_list(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.list_goals(**_kwargs(request)))


@router.post("/delete", response_model=GoalAssistResponse)
async def goals_delete(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.delete_goal(**_kwargs(request)))


@router.post("/progress", response_model=GoalAssistResponse)
async def goals_progress(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.track_progress(**_kwargs(request)))


@router.post("/plan", response_model=GoalAssistResponse)
async def goals_plan(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.plan(**_kwargs(request)))


@router.post("/remind", response_model=GoalAssistResponse)
async def goals_remind(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.remind(**_kwargs(request)))


@router.post("/collaborate", response_model=GoalAssistResponse)
async def goals_collaborate(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.collaborate(**_kwargs(request)))


@router.post("/suggest", response_model=GoalAssistResponse)
async def goals_suggest(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.suggest(**_kwargs(request)))


@router.post("/assist", response_model=GoalAssistResponse)
async def goals_assist(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.assist(**_kwargs(request)))


@router.post("/understand", response_model=GoalAssistResponse)
async def goals_understand(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.understand_goal(**_kwargs(request)))


@router.post("/validate", response_model=GoalAssistResponse)
async def goals_validate(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.validate_plan(**_kwargs(request)))


@router.post("/run/start", response_model=GoalAssistResponse)
async def goals_run_start(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.start_run(**_kwargs(request)))


@router.post("/run/status", response_model=GoalAssistResponse)
async def goals_run_status(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.run_status(**_kwargs(request)))


@router.post("/run/pause", response_model=GoalAssistResponse)
async def goals_run_pause(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.pause_run(**_kwargs(request)))


@router.post("/run/resume", response_model=GoalAssistResponse)
async def goals_run_resume(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.resume_run(**_kwargs(request)))


@router.post("/run/interrupt", response_model=GoalAssistResponse)
async def goals_run_interrupt(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.interrupt_run(**_kwargs(request)))


@router.post("/run/advance", response_model=GoalAssistResponse)
async def goals_run_advance(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.advance_run(**_kwargs(request)))


@router.post("/run/recover", response_model=GoalAssistResponse)
async def goals_run_recover(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.recover_run(**_kwargs(request)))


@router.post("/conflicts", response_model=GoalAssistResponse)
async def goals_conflicts(request: GoalRequest) -> GoalAssistResponse:
    return _to_response(goal_collaboration_suite.conflicts(**_kwargs(request)))


@router.post("/feedback", response_model=GoalAssistResponse)
async def goals_feedback(request: GoalFeedbackRequest) -> GoalAssistResponse:
    return _to_response(
        goal_collaboration_suite.record_feedback(
            user_id=request.userId,
            kind=request.kind,
            accepted=request.accepted,
            suggestion=request.suggestion,
            goal_id=request.goalId,
            consent_personalize=request.consentPersonalize,
        )
    )
