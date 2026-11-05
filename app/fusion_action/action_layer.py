"""Fusion Action Layer — execute structured actions (OMNI Core).

No reasoning here: receives plans/steps, checks preconditions + permissions,
executes via an injectable session store, tracks progress/history/retry.

FUNET remains the UI executor for live Call; this layer validates and can
simulate session state for Core tests / offline planning feedback.
Not a second Automation/Scheduler/Memory/Permission engine.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Callable

from app.fusion_action.agents import FusionSafetyPermissionAgent
from app.fusion_action.schemas import (
    FusionActionHistoryEntry,
    FusionActionProgress,
    FusionActionRequest,
    FusionActionResultModel,
    FusionEventKind,
    FusionExecutionStatus,
    FusionPlanModel,
    FusionPlanState,
    FusionPlanStepModel,
    FusionSessionSnapshot,
)

logger = logging.getLogger("omni.fusion.action_layer")

RETRYABLE_ACTIONS = {
    "moveParticipant",
    "addToStage",
    "setCaptions",
    "setTranslation",
    "setLanguage",
    "joinRoom",
}


@dataclass
class InMemoryFusionSession:
    """Ephemeral session state for Core execution — not long-term memory."""

    fusion_id: str | None = None
    title: str | None = None
    local_role: str = "host"
    local_user: str = "local"
    participants: list[str] = field(default_factory=list)
    rooms: list[str] = field(default_factory=lambda: ["Main Room"])
    stage: list[str] = field(default_factory=list)
    stage_primary: str | None = None
    active_activity: str | None = None
    captions: bool = False
    translation: bool = False
    language: str = "fr"
    shared: str | None = None
    notes: list[str] = field(default_factory=list)
    tasks: list[str] = field(default_factory=list)
    participant_rooms: dict[str, str] = field(default_factory=dict)
    force_fail_actions: set[str] = field(default_factory=set)


class FusionActionLayer:
    """Executes FusionActionRequest / plan steps with preconditions."""

    def __init__(
        self,
        safety: FusionSafetyPermissionAgent | None = None,
        event_sink: Callable[[str, dict[str, Any]], None] | None = None,
    ) -> None:
        self._lock = Lock()
        self.safety = safety or FusionSafetyPermissionAgent()
        self._sessions: dict[str, InMemoryFusionSession] = {}
        self._history: list[FusionActionHistoryEntry] = []
        self._cancel_flags: dict[str, bool] = {}
        self._event_sink = event_sink
        self._events: list[dict[str, Any]] = []

    def seed_from_snapshot(
        self, user_id: str, snap: FusionSessionSnapshot | None
    ) -> InMemoryFusionSession:
        with self._lock:
            session = self._sessions.get(user_id) or InMemoryFusionSession()
            if snap:
                if not session.fusion_id:
                    session.fusion_id = snap.fusion_id
                session.title = snap.title or session.title
                session.local_role = snap.local_role or session.local_role
                session.local_user = snap.local_user or user_id
                for p in snap.participants or []:
                    if p not in session.participants:
                        session.participants.append(p)
                for r in snap.rooms or []:
                    if r not in session.rooms:
                        session.rooms.append(r)
                for p in snap.stage_participants or []:
                    if p not in session.stage:
                        session.stage.append(p)
                if snap.stage_primary and not session.stage_primary:
                    session.stage_primary = snap.stage_primary
                if snap.active_activity and not session.active_activity:
                    session.active_activity = snap.active_activity
                if snap.captions_active:
                    session.captions = True
                if snap.translation_active:
                    session.translation = True
                if snap.preferred_language:
                    session.language = snap.preferred_language
            self._sessions[user_id] = session
            return session

    def get_session(self, user_id: str) -> InMemoryFusionSession:
        with self._lock:
            return self._sessions.setdefault(user_id, InMemoryFusionSession())

    def request_cancel(self, plan_id: str) -> None:
        with self._lock:
            self._cancel_flags[plan_id] = True

    def is_cancelled(self, plan_id: str) -> bool:
        with self._lock:
            return bool(self._cancel_flags.get(plan_id))

    def clear_cancel(self, plan_id: str) -> None:
        with self._lock:
            self._cancel_flags.pop(plan_id, None)

    def history_for(self, user_id: str | None = None) -> list[FusionActionHistoryEntry]:
        with self._lock:
            if user_id is None:
                return list(self._history)
            return [h for h in self._history if h.user_id == user_id]

    def emitted_events(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._events)

    def _emit(self, event: str, payload: dict[str, Any]) -> None:
        entry = {"event": event, "payload": payload, "at": _now()}
        with self._lock:
            self._events.append(entry)
        if self._event_sink:
            try:
                self._event_sink(event, payload)
            except Exception:
                pass

    def _record_history(self, entry: FusionActionHistoryEntry) -> None:
        with self._lock:
            self._history.append(entry)

    def check_preconditions(
        self,
        action: str,
        *,
        session: InMemoryFusionSession,
        participant: str | None = None,
        room: str | None = None,
        context: FusionSessionSnapshot | None = None,
    ) -> FusionActionResultModel | None:
        snap = context or FusionSessionSnapshot(
            fusion_id=session.fusion_id,
            local_role=session.local_role,
            participants=list(session.participants),
            rooms=list(session.rooms),
        )

        denied = self.safety.check(action, snap)
        if denied:
            denied.explanation = denied.message
            denied.status = FusionExecutionStatus.DENIED.value
            return denied

        if action in {
            "moveParticipant",
            "addToStage",
            "removeFromStage",
            "muteParticipant",
            "removeParticipant",
        }:
            if participant and session.participants:
                matched = _match_name(participant, session.participants)
                if matched is None and action != "addParticipant":
                    return _fail(
                        action,
                        f"Participant '{participant}' absent de la session.",
                        code="participant_missing",
                        retryable=False,
                        explanation=(
                            f"Je ne peux pas executer {action} : "
                            f"{participant} n'est pas dans cette Fusion."
                        ),
                    )

        if action == "moveParticipant":
            if not room:
                return _fail(
                    action,
                    "Room destination manquante.",
                    code="room_missing",
                    retryable=False,
                )
            if session.rooms and not _room_exists(room, session.rooms):
                return _fail(
                    action,
                    f"Room '{room}' introuvable.",
                    code="room_missing",
                    retryable=False,
                    explanation=f"La salle {room} n'existe pas dans cette Fusion.",
                )

        if action in {"closeRoom", "joinRoom", "renameRoom"}:
            if room and session.rooms and not _room_exists(room, session.rooms):
                return _fail(
                    action,
                    f"Room '{room}' introuvable.",
                    code="room_missing",
                    retryable=False,
                )

        if action == "createPoll" and not (
            session.fusion_id or session.participants or session.rooms
        ):
            return _fail(
                action,
                "Fusion inactive — impossible de lancer un sondage.",
                code="no_fusion",
                retryable=False,
            )

        if action == "requestSummary" and not (
            session.fusion_id or session.participants
        ):
            return _fail(
                action,
                "Contexte de session insuffisant pour un resume.",
                code="no_context",
                retryable=False,
            )

        return None

    def execute_request(
        self,
        request: FusionActionRequest,
        *,
        user_id: str = "local",
        max_retries: int = 1,
    ) -> FusionActionResultModel:
        request_id = request.request_id or f"req_{uuid.uuid4().hex[:10]}"
        session = self.seed_from_snapshot(user_id, request.context)
        action = request.action
        participant = request.target or (
            request.target_ids[0] if request.target_ids else None
        )
        room = request.room_id or request.parameters.get("room")

        self._emit(
            FusionEventKind.ACTION_STARTED.value,
            {"request_id": request_id, "action": action, "user_id": user_id},
        )

        pre = self.check_preconditions(
            action,
            session=session,
            participant=participant if isinstance(participant, str) else None,
            room=room if isinstance(room, str) else None,
            context=request.context,
        )
        if pre is not None:
            pre.request_id = request_id
            self._record_history(
                FusionActionHistoryEntry(
                    request_id=request_id,
                    actor=request.actor or request.actor_id,
                    action=action,
                    target=participant if isinstance(participant, str) else None,
                    timestamp=_now(),
                    status=pre.status or FusionExecutionStatus.FAILED.value,
                    result_message=pre.message,
                    fusion_id=session.fusion_id,
                    user_id=user_id,
                )
            )
            self._emit(
                FusionEventKind.ACTION_FAILED.value,
                {"request_id": request_id, "action": action, "reason": pre.message},
            )
            return pre

        attempts = 0
        last: FusionActionResultModel | None = None
        while attempts <= max(0, max_retries):
            attempts += 1
            last = self._apply(action, session, request, participant, room, request_id)
            if last.success:
                break
            if not last.retryable or action not in RETRYABLE_ACTIONS:
                break
            if attempts > max_retries:
                break

        assert last is not None
        self._record_history(
            FusionActionHistoryEntry(
                request_id=request_id,
                actor=request.actor or request.actor_id,
                action=action,
                target=participant if isinstance(participant, str) else None,
                timestamp=_now(),
                status=last.status
                or (
                    FusionExecutionStatus.SUCCESS.value
                    if last.success
                    else FusionExecutionStatus.FAILED.value
                ),
                result_message=last.message,
                fusion_id=session.fusion_id,
                user_id=user_id,
            )
        )
        self._emit(
            FusionEventKind.ACTION_COMPLETED.value
            if last.success
            else FusionEventKind.ACTION_FAILED.value,
            {"request_id": request_id, "action": action, "success": last.success},
        )
        return last

    def _apply(
        self,
        action: str,
        session: InMemoryFusionSession,
        request: FusionActionRequest,
        participant: str | None,
        room: str | None,
        request_id: str,
    ) -> FusionActionResultModel:
        if action in session.force_fail_actions:
            return _fail(
                action,
                f"Echec simule pour {action}.",
                code="forced_fail",
                retryable=action in RETRYABLE_ACTIONS,
                request_id=request_id,
            )

        with self._lock:
            if action == "createFusion":
                session.fusion_id = session.fusion_id or f"fusion_{uuid.uuid4().hex[:8]}"
                session.title = (
                    request.parameters.get("title") or session.title or "Fusion"
                )
                session.local_role = "host"
                for n in list(request.parameters.get("participants") or []):
                    if str(n) not in session.participants:
                        session.participants.append(str(n))
                return _ok(
                    action,
                    f"Fusion creee ({session.fusion_id}).",
                    request_id=request_id,
                    affected={"fusion_id": session.fusion_id},
                    events=[FusionEventKind.FUSION_CREATED.value],
                )

            if action == "joinFusion":
                session.fusion_id = session.fusion_id or request.fusion_id or "joined"
                return _ok(action, "Fusion rejointe.", request_id=request_id)

            if action == "leaveFusion":
                fid = session.fusion_id
                session.fusion_id = None
                return _ok(
                    action,
                    "Fusion quitte.",
                    request_id=request_id,
                    affected={"left": fid},
                )

            if action == "createRoom":
                name = str(room or request.parameters.get("room") or "Breakout")
                if name not in session.rooms:
                    session.rooms.append(name)
                return _ok(
                    action,
                    f"Room '{name}' creee.",
                    request_id=request_id,
                    affected={"room": name},
                    events=[FusionEventKind.ROOM_CREATED.value],
                )

            if action == "closeRoom":
                name = str(room or "")
                session.rooms = [r for r in session.rooms if r.lower() != name.lower()]
                for p, r in list(session.participant_rooms.items()):
                    if r.lower() == name.lower():
                        session.participant_rooms[p] = "Main Room"
                return _ok(
                    action,
                    f"Room '{name}' fermee.",
                    request_id=request_id,
                    events=[FusionEventKind.ROOM_CLOSED.value],
                )

            if action == "renameRoom":
                old = str(room or "")
                new = str(request.parameters.get("value") or f"{old} 2")
                session.rooms = [
                    new if r.lower() == old.lower() else r for r in session.rooms
                ]
                return _ok(action, f"Room renommee -> {new}.", request_id=request_id)

            if action == "joinRoom":
                name = str(room or "Main Room")
                session.participant_rooms[session.local_user] = name
                return _ok(action, f"Rejoint '{name}'.", request_id=request_id)

            if action in {"leaveBreakout", "leaveBreakoutToMain"}:
                session.participant_rooms[session.local_user] = "Main Room"
                return _ok(action, "Retour Main Room.", request_id=request_id)

            if action == "moveParticipant":
                who = str(participant or "")
                dest = str(room or "")
                resolved = _match_name(who, session.participants) or who
                if resolved not in session.participants:
                    session.participants.append(resolved)
                session.participant_rooms[resolved] = dest
                return _ok(
                    action,
                    f"{resolved} -> {dest}.",
                    request_id=request_id,
                    affected={"participant": resolved, "room": dest},
                    events=[FusionEventKind.PARTICIPANT_MOVED.value],
                )

            if action == "addParticipant":
                who = str(participant or "")
                if who and who not in session.participants:
                    session.participants.append(who)
                return _ok(
                    action,
                    f"{who} ajoute.",
                    request_id=request_id,
                    events=[FusionEventKind.PARTICIPANT_ADDED.value],
                )

            if action == "removeParticipant":
                who = str(participant or "")
                session.participants = [
                    p for p in session.participants if p.lower() != who.lower()
                ]
                return _ok(action, f"{who} retire.", request_id=request_id)

            if action == "muteParticipant":
                return _ok(action, f"{participant} mute.", request_id=request_id)

            if action == "addToStage":
                who = str(participant or "")
                resolved = _match_name(who, session.participants) or who
                if resolved not in session.stage:
                    session.stage.append(resolved)
                session.stage_primary = resolved
                return _ok(
                    action,
                    f"{resolved} sur le Stage.",
                    request_id=request_id,
                    events=[FusionEventKind.STAGE_CHANGED.value],
                )

            if action == "removeFromStage":
                who = str(participant or "")
                session.stage = [p for p in session.stage if p.lower() != who.lower()]
                if (
                    session.stage_primary
                    and session.stage_primary.lower() == who.lower()
                ):
                    session.stage_primary = session.stage[0] if session.stage else None
                return _ok(action, f"{who} retire du Stage.", request_id=request_id)

            if action == "shareScreen":
                session.shared = "screen"
                return _ok(
                    action,
                    "Partage d'ecran prepare.",
                    request_id=request_id,
                    events=[FusionEventKind.MEDIA_SHARED.value],
                )

            if action == "shareContent":
                mt = str(request.parameters.get("media_type") or "file")
                session.shared = mt
                return _ok(action, f"Partage ({mt}) prepare.", request_id=request_id)

            if action == "stopSharing":
                session.shared = None
                return _ok(action, "Partage arrete.", request_id=request_id)

            if action == "createPoll":
                session.active_activity = "poll"
                q = request.parameters.get("question")
                return _ok(
                    action,
                    f"Sondage lance{': ' + str(q) if q else ''}.",
                    request_id=request_id,
                    events=[FusionEventKind.POLL_CREATED.value],
                )

            if action == "createQuiz":
                session.active_activity = "quiz"
                return _ok(action, "Quiz lance.", request_id=request_id)

            if action == "startWatch":
                session.active_activity = "watch"
                return _ok(
                    action,
                    "Watch Together demarre.",
                    request_id=request_id,
                    events=[FusionEventKind.ACTIVITY_STARTED.value],
                )

            if action == "startListen":
                session.active_activity = "listen"
                return _ok(action, "Listen Together demarre.", request_id=request_id)

            if action == "startActivity":
                session.active_activity = str(
                    request.parameters.get("type") or "activity"
                )
                return _ok(action, "Activite demarree.", request_id=request_id)

            if action == "stopActivity":
                session.active_activity = None
                return _ok(action, "Activite arretee.", request_id=request_id)

            if action == "setCaptions":
                on = True
                if "enabled" in request.parameters:
                    on = bool(request.parameters.get("enabled"))
                elif "value" in request.parameters:
                    on = str(request.parameters.get("value")).lower() == "on"
                session.captions = on
                return _ok(
                    action,
                    "Sous-titres " + ("actives" if on else "desactives") + ".",
                    request_id=request_id,
                    events=[FusionEventKind.CAPTIONS_CHANGED.value],
                )

            if action == "setTranslation":
                lang = str(
                    request.parameters.get("language")
                    or request.parameters.get("value")
                    or "en-US"
                )
                enabled = request.parameters.get("enabled", True)
                if str(request.parameters.get("value") or "").lower() == "off":
                    enabled = False
                session.translation = bool(enabled)
                if enabled:
                    session.language = lang
                return _ok(
                    action,
                    f"Traduction {'-> ' + lang if enabled else 'desactivee'}.",
                    request_id=request_id,
                    events=[FusionEventKind.TRANSLATION_CHANGED.value],
                )

            if action == "setLanguage":
                lang = str(request.parameters.get("value") or "en-US")
                session.language = lang
                return _ok(action, f"Langue -> {lang}.", request_id=request_id)

            if action == "createTask":
                text = str(request.parameters.get("text") or "")
                session.tasks.append(text)
                return _ok(action, "Tache creee.", request_id=request_id)

            if action in {"addNote", "createNote"}:
                text = str(request.parameters.get("text") or "")
                session.notes.append(text)
                return _ok(
                    action,
                    "Note ajoutee.",
                    request_id=request_id,
                    events=[FusionEventKind.NOTE_ADDED.value],
                )

            if action == "requestSummary":
                return _ok(
                    action,
                    "Resume prepare.",
                    request_id=request_id,
                    result={
                        "participants": list(session.participants),
                        "rooms": list(session.rooms),
                        "tasks": list(session.tasks),
                    },
                    events=[FusionEventKind.SUMMARY_READY.value],
                )

            if action == "scheduleFusion":
                return _ok(
                    action,
                    "Fusion planifiee (Scheduler generique).",
                    request_id=request_id,
                    affected={"scheduled": True},
                )

            if action == "cancelScheduledFusion":
                return _ok(
                    action,
                    "Planification Fusion annulee.",
                    request_id=request_id,
                )

            if action == "rememberFusionFact":
                return _ok(
                    action,
                    "Fait memorise via MemoryEngine.",
                    request_id=request_id,
                )

            return _fail(
                action,
                f"Action inconnue : {action}",
                code="unknown_action",
                retryable=False,
                request_id=request_id,
            )

    def execute_plan(
        self,
        plan: FusionPlanModel,
        *,
        user_id: str = "local",
        context: FusionSessionSnapshot | None = None,
        batches: list[list[FusionPlanStepModel]] | None = None,
        max_retries: int = 1,
        get_batches: Callable[[FusionPlanModel], list[list[FusionPlanStepModel]]]
        | None = None,
    ) -> FusionPlanModel:
        self.clear_cancel(plan.plan_id)
        self.seed_from_snapshot(user_id, context)
        plan.state = FusionPlanState.RUNNING
        plan.progress = []
        plan.results = list(plan.results or [])

        if batches is None:
            if get_batches is not None:
                batches = get_batches(plan)
            else:
                batches = [[s] for s in plan.steps]

        total = max(len(plan.steps), 1)
        step_index = 0
        cancelled = False

        for batch in batches:
            if self.is_cancelled(plan.plan_id):
                cancelled = True
                break
            for step in batch:
                if self.is_cancelled(plan.plan_id):
                    cancelled = True
                    break
                step_index += 1
                progress = FusionActionProgress(
                    plan_id=plan.plan_id,
                    step_index=step_index,
                    step_total=len(plan.steps),
                    step_id=step.step_id,
                    action=step.action,
                    label=step.label,
                    status=FusionExecutionStatus.RUNNING,
                    message=f"Etape {step_index}/{len(plan.steps)} — {step.label}",
                )
                plan.progress.append(progress.to_dict())

                req = FusionActionRequest(
                    action=step.action,
                    fusion_id=(context.fusion_id if context else None),
                    room_id=step.room,
                    target=step.participant,
                    target_ids=[step.participant] if step.participant else [],
                    parameters={
                        "room": step.room,
                        "value": step.value,
                        **(step.parameters or {}),
                    },
                    request_id=f"{plan.plan_id}_{step.step_id}",
                    context=context,
                    actor_id=user_id,
                )
                result = self.execute_request(
                    req, user_id=user_id, max_retries=max_retries
                )
                result.agent = step.agent.value if step.agent else result.agent
                plan.results.append(result)
                plan.history.append(
                    {
                        "action": step.action,
                        "success": result.success,
                        "message": result.message,
                        "step_id": step.step_id,
                    }
                )
                progress.status = (
                    FusionExecutionStatus.SUCCESS
                    if result.success
                    else FusionExecutionStatus.FAILED
                )
                progress.message = (
                    f"Etape {step_index}/{len(plan.steps)} — {step.label} "
                    f"{'OK' if result.success else 'FAIL'}"
                )
                plan.progress[-1] = progress.to_dict()

                if result.success:
                    if step.action == "createRoom" and step.room:
                        plan.last_room = step.room
                    if step.action == "moveParticipant" and step.room:
                        plan.last_room = step.room
                else:
                    break
            else:
                continue
            break

        ok = sum(1 for r in plan.results if r.success)
        fail = sum(1 for r in plan.results if not r.success)

        if cancelled:
            plan.state = FusionPlanState.CANCELLED
            plan.message = self._partial_message(plan) + " (annule)"
            self._emit(
                FusionEventKind.ACTION_CANCELLED.value,
                {"plan_id": plan.plan_id},
            )
        elif fail and ok:
            plan.state = FusionPlanState.PARTIAL
            plan.message = self._partial_message(plan)
            plan.rollback_proposal = self._rollback_proposal(plan)
        elif fail and not ok:
            plan.state = FusionPlanState.FAILED
            plan.message = self._partial_message(plan)
        else:
            plan.state = FusionPlanState.COMPLETED
            plan.message = self._partial_message(plan) if total else "OK"

        session = self.get_session(user_id)
        if context is not None:
            context.fusion_id = session.fusion_id
            context.participants = list(session.participants)
            context.rooms = list(session.rooms)
            context.stage_primary = session.stage_primary
            context.captions_active = session.captions
            context.translation_active = session.translation
            context.active_activity = session.active_activity

        return plan

    def _partial_message(self, plan: FusionPlanModel) -> str:
        lines: list[str] = []
        for step, result in zip(plan.steps, plan.results):
            mark = "OK" if result.success else "FAIL"
            extra = ""
            if not result.success:
                extra = f" — {result.reason or result.error or result.message}"
            lines.append(f"{step.label} [{mark}]{extra}")
        if len(plan.results) < len(plan.steps):
            for step in plan.steps[len(plan.results) :]:
                lines.append(f"{step.label} [SKIP]")
        return " | ".join(lines) if lines else plan.message

    def _rollback_proposal(self, plan: FusionPlanModel) -> str | None:
        labels = []
        for step, result in zip(plan.steps, plan.results):
            if result.success and step.action in {"createFusion", "createRoom"}:
                labels.append(step.label)
        if not labels:
            return None
        joined = ", ".join(labels)
        return (
            f"{joined} ont reussi. Une etape suivante a echoue. "
            "Veux-tu que je conserve ces creations ou que j'annule ?"
        )

    def explain_denial(
        self,
        *,
        action: str | None,
        context: FusionSessionSnapshot | None,
        last_reason: str | None = None,
    ) -> str:
        if last_reason:
            return last_reason
        if action and context:
            denied = self.safety.check(action, context)
            if denied:
                return denied.message
        role = context.local_role if context else "participant"
        if action == "addToStage":
            return (
                f"Impossible d'ajouter au Stage : permission insuffisante "
                f"(role actuel : {role}) ou participant absent."
            )
        return "Action refusee selon les permissions ou preconditions de session."


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ok(
    action: str,
    message: str,
    *,
    request_id: str | None = None,
    affected: dict[str, Any] | None = None,
    events: list[str] | None = None,
    result: dict[str, Any] | None = None,
) -> FusionActionResultModel:
    return FusionActionResultModel(
        success=True,
        action=action,
        message=message,
        request_id=request_id,
        affected=affected or {},
        events=events or [],
        result=result or {},
        status=FusionExecutionStatus.SUCCESS.value,
    )


def _fail(
    action: str,
    message: str,
    *,
    code: str | None = None,
    retryable: bool = False,
    request_id: str | None = None,
    explanation: str | None = None,
) -> FusionActionResultModel:
    return FusionActionResultModel(
        success=False,
        action=action,
        message=message,
        error=message,
        reason=message,
        code=code,
        retryable=retryable,
        request_id=request_id,
        explanation=explanation or message,
        status=FusionExecutionStatus.FAILED.value,
    )


def _match_name(name: str, roster: list[str]) -> str | None:
    q = name.strip().lower()
    for p in roster:
        if p.lower() == q:
            return p
    matches = [p for p in roster if q in p.lower()]
    if len(matches) == 1:
        return matches[0]
    return None


def _room_exists(room: str, rooms: list[str]) -> bool:
    r = room.strip().lower()
    return any(x.lower() == r or r in x.lower() for x in rooms)
