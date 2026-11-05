"""FusionOrchestrator — multi-agent Fusion intelligence (OMNI Core).

Pipeline:
  Intent → Context → Safety → specialized agents → Plan → Result

Does not execute FUNET UI. FUNET consumes structured plans via bridge.
Not a FusionSuperAgent: coordinates specialized agents only.
"""

from __future__ import annotations

import logging
import uuid
from threading import Lock
from typing import Any

from app.fusion_action.agents import (
    FusionActivityAgent,
    FusionAutomationAgent,
    FusionCollaborationAgent,
    FusionCommunicationAgent,
    FusionContextAgent,
    FusionIntentAgent,
    FusionMediaAgent,
    FusionMemoryAgent,
    FusionParticipantAgent,
    FusionRoomAgent,
    FusionSafetyPermissionAgent,
    FusionStageAgent,
    FusionSummaryAgent,
)
from app.fusion_action.action_layer import FusionActionLayer
from app.fusion_action.permissions import FusionPermissionGate
from app.fusion_action.recap import FusionRecapBuilder, RecapLevel
from app.fusion_action.session_store import FusionSessionStore
from app.fusion_action.universal_context import FusionUniversalContextBuilder
from app.fusion_action.schemas import (
    FusionActionRequest,
    FusionActionResultModel,
    FusionAutomationCreateRequest,
    FusionAutomationLifecycle,
    FusionAutomationRule,
    FusionAutomationTriggerType,
    FusionEventDispatchRequest,
    FusionEventDispatchResponse,
    FusionEventKind,
    FusionExplainRequest,
    FusionExplainResponse,
    FusionIntentKind,
    FusionOrchestrationResult,
    FusionPlanModel,
    FusionPlanRequest,
    FusionPlanState,
    FusionPlanStepModel,
    FusionResultStatus,
    FusionSessionSnapshot,
)

logger = logging.getLogger("omni.fusion.orchestrator")


class FusionOrchestrator:
    """Coordinates the 14 Fusion specialized agents."""

    def __init__(
        self,
        autonomous_action_engine: Any | None = None,
        memory_engine: Any | None = None,
        conversation_intelligence_engine: Any | None = None,
        scheduler_engine: Any | None = None,
        context_engine: Any | None = None,
    ) -> None:
        self._lock = Lock()
        self._plans: dict[str, FusionPlanModel] = {}
        self._automations: dict[str, list[FusionAutomationRule]] = {}
        self._history: dict[str, list[dict[str, Any]]] = {}
        self._pending_ambiguity: dict[str, dict[str, Any]] = {}
        self._last_room: dict[str, str] = {}
        self._last_denial: dict[str, str] = {}
        self._autonomous = autonomous_action_engine
        self._scheduler = scheduler_engine
        self.session_store = FusionSessionStore()
        self.universal_context = FusionUniversalContextBuilder(context_engine)

        self.intent_agent = FusionIntentAgent()
        self.context_agent = FusionContextAgent()
        self.participant = FusionParticipantAgent()
        self.room = FusionRoomAgent()
        self.stage = FusionStageAgent()
        self.media = FusionMediaAgent()
        self.activity = FusionActivityAgent()
        self.communication = FusionCommunicationAgent()
        self.collaboration = FusionCollaborationAgent()
        self.memory = FusionMemoryAgent(
            memory_engine, session_store=self.session_store
        )
        self.automation = FusionAutomationAgent()
        self.summary = FusionSummaryAgent(
            conversation_intelligence_engine, session_store=self.session_store
        )
        self.safety = FusionSafetyPermissionAgent()
        self.permission_gate = FusionPermissionGate(self.safety)
        self.action_layer = FusionActionLayer(safety=self.safety)
        self.recap_builder = FusionRecapBuilder(self.session_store)
        self._last_recap: dict[str, dict[str, Any]] = {}
        self._active_surface: dict[str, str] = {}
        self._active_fusion_id: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Public orchestration
    # ------------------------------------------------------------------

    def handle(self, request: FusionPlanRequest) -> FusionOrchestrationResult:
        observation: dict[str, Any] = {"pipeline": []}

        # Conversational last_room (session follow-up)
        effective_last_room = request.last_room or self._last_room.get(request.user_id)

        # Resolve pending ambiguity selection
        if request.selected_candidate and request.pending_ambiguity_id:
            return self._resolve_ambiguity(request, observation)

        intent = self.intent_agent.resolve(
            request.text,
            has_pending_confirmation=bool(request.pending_plan_id),
            last_room=effective_last_room,
        )
        observation["pipeline"].append("intent")
        observation["intent"] = intent.kind.value

        context = self.context_agent.build(
            request.context, user_id=request.user_id
        )
        # Universal context enrichment (ContextEngine adapter — no new engine)
        surface = request.surface or self._active_surface.get(
            request.user_id, "fusion"
        )
        context = self.universal_context.enrich_plan_context(
            context, user_id=request.user_id, surface=surface
        )
        with self._lock:
            self._active_surface[request.user_id] = surface
            if context.fusion_id:
                self._active_fusion_id[request.user_id] = context.fusion_id
        observation["pipeline"].append("context")
        observation["surface"] = surface

        # Privacy leak probe — always deny cross-user private memory
        if intent.kind == FusionIntentKind.QUERY_PRIVATE_LEAK:
            from app.fusion_action.privacy import deny_private_leak_message

            observation["pipeline"].append("privacy")
            target = intent.slots.get("target")
            msg = deny_private_leak_message()
            return FusionOrchestrationResult(
                status=FusionResultStatus.DENIED,
                message=msg,
                intent=intent,
                context=context,
                explanation=msg,
                observation=observation,
            )

        # Recap / memory queries
        if intent.kind in {
            FusionIntentKind.REQUEST_SUMMARY,
            FusionIntentKind.QUERY_TASKS,
            FusionIntentKind.QUERY_DECISIONS,
            FusionIntentKind.QUERY_OPEN_QUESTIONS,
            FusionIntentKind.EXPORT_RECAP,
            FusionIntentKind.DELETE_RECAP,
        }:
            return self._handle_recap_query(
                request, intent, context, observation
            )

        # Confirm / Cancel pending plan
        if intent.kind == FusionIntentKind.CANCEL and request.pending_plan_id:
            plan = self._get_plan(request.pending_plan_id)
            if plan:
                if plan.state == FusionPlanState.RUNNING:
                    self.action_layer.request_cancel(plan.plan_id)
                plan.state = FusionPlanState.CANCELLED
                plan.message = "Plan annulé."
                observation["pipeline"].append("cancel")
                return FusionOrchestrationResult(
                    status=FusionResultStatus.CANCELLED,
                    message=plan.message,
                    intent=intent,
                    context=context,
                    plan=plan,
                    observation=observation,
                )

        if intent.kind == FusionIntentKind.CONFIRM and request.pending_plan_id:
            plan = self._get_plan(request.pending_plan_id)
            if plan:
                plan.state = FusionPlanState.READY
                plan.require_confirmation = False
                plan.message = "Confirmation reçue — plan prêt à exécuter."
                observation["pipeline"].append("confirm")
                if request.execute:
                    return self._execute_and_wrap(
                        plan, request, intent, context, observation
                    )
                return FusionOrchestrationResult(
                    status=FusionResultStatus.READY,
                    message=plan.message,
                    intent=intent,
                    context=context,
                    plan=plan,
                    observation=observation,
                )

        if request.confirm is False and request.pending_plan_id:
            return self.handle(
                FusionPlanRequest(
                    text="annule",
                    user_id=request.user_id,
                    context=context,
                    pending_plan_id=request.pending_plan_id,
                    execute=request.execute,
                )
            )

        if request.confirm is True and request.pending_plan_id:
            return self.handle(
                FusionPlanRequest(
                    text="oui",
                    user_id=request.user_id,
                    context=context,
                    pending_plan_id=request.pending_plan_id,
                    execute=request.execute,
                )
            )

        # Signals from communication layer
        events = self.communication.detect_signals(request.text)

        # Automation intents
        if intent.kind == FusionIntentKind.SCHEDULE_AUTOMATION:
            rule = self.create_automation_from_utterance(
                FusionAutomationCreateRequest(
                    text=request.text,
                    user_id=request.user_id,
                    context=context,
                )
            )
            observation["pipeline"].append("automation")
            if rule is None:
                return FusionOrchestrationResult(
                    status=FusionResultStatus.FAILED,
                    message="Impossible de parser cette automation.",
                    intent=intent,
                    context=context,
                    observation=observation,
                )
            plan = FusionPlanModel(
                plan_id=self._id("auto_ack"),
                state=FusionPlanState.COMPLETED,
                message=(
                    f"Automation créée ({rule.trigger_type}:{rule.trigger} → "
                    f"{rule.action}) "
                    f"[{rule.lifecycle.value}, session_only={rule.session_only}]."
                ),
                intent=intent,
                events=events + [FusionEventKind.AUTOMATION_CREATED.value],
            )
            return FusionOrchestrationResult(
                status=FusionResultStatus.SUCCESS,
                message=plan.message,
                intent=intent,
                context=context,
                plan=plan,
                events=plan.events,
                observation=observation,
            )

        # Memory (adapter — no new store)
        if intent.kind == FusionIntentKind.REMEMBER:
            text = str(intent.slots.get("text") or request.text)
            # Explicit user request → PERSISTENT via MemoryEngine (not auto session dump)
            ok = self.memory.remember(
                user_id=request.user_id,
                fusion_id=context.fusion_id,
                kind="decision",
                text=text,
                visibility="PERSISTENT",
                explicit_persistent=True,
            )
            observation["pipeline"].append("memory")
            plan = FusionPlanModel(
                plan_id=self._id("mem"),
                state=FusionPlanState.COMPLETED if ok else FusionPlanState.FAILED,
                steps=[self.memory.build_remember_step(text, "mem0")],
                message="Souvenir enregistré." if ok else "Mémoire indisponible.",
                intent=intent,
            )
            self._store_plan(request.user_id, plan)
            return FusionOrchestrationResult(
                status=FusionResultStatus.SUCCESS if ok else FusionResultStatus.FAILED,
                message=plan.message,
                intent=intent,
                context=context,
                plan=plan,
                observation=observation,
            )

        # Ambiguity for participants
        ambiguous = self._check_participant_ambiguity(intent, context)
        if ambiguous is not None:
            observation["pipeline"].append("ambiguity")
            amb_id = self._id("amb")
            with self._lock:
                self._pending_ambiguity[amb_id] = {
                    "intent": intent,
                    "context": context,
                    "user_id": request.user_id,
                }
            plan = FusionPlanModel(
                plan_id=amb_id,
                state=FusionPlanState.FAILED,
                clarification=ambiguous,
                message="Clarification nécessaire.",
                intent=intent,
            )
            return FusionOrchestrationResult(
                status=FusionResultStatus.AMBIGUOUS,
                message=plan.message,
                intent=intent,
                context=context,
                plan=plan,
                clarification=ambiguous,
                observation=observation,
            )

        # Clarifications for missing slots
        clarify = self._missing_slot_clarification(intent)
        if clarify:
            observation["pipeline"].append("clarify")
            plan = FusionPlanModel(
                plan_id=self._id("clarify"),
                state=FusionPlanState.FAILED,
                clarification=clarify,
                message="Clarification nécessaire.",
                intent=intent,
            )
            return FusionOrchestrationResult(
                status=FusionResultStatus.AMBIGUOUS,
                message=plan.message,
                intent=intent,
                context=context,
                plan=plan,
                clarification=clarify,
                observation=observation,
            )

        # Build plan from intent via specialized agents
        observation["pipeline"].append("plan")
        plan = self._build_plan(intent, context, events)
        plan.intent = intent
        plan.events = list(events)

        # Safety gate
        observation["pipeline"].append("safety")
        for step in plan.steps:
            denied = self.safety.check(step.action, context)
            if denied:
                plan.state = FusionPlanState.FAILED
                plan.message = denied.message
                plan.results.append(denied)
                self._last_denial[request.user_id] = denied.message
                self._store_plan(request.user_id, plan)
                logger.info(
                    "fusion_denied plan=%s action=%s role=%s",
                    plan.plan_id,
                    step.action,
                    context.local_role,
                )
                return FusionOrchestrationResult(
                    status=FusionResultStatus.DENIED,
                    message=denied.message,
                    intent=intent,
                    context=context,
                    plan=plan,
                    events=events,
                    explanation=denied.message,
                    observation=observation,
                )

        if plan.require_confirmation:
            plan.state = FusionPlanState.WAITING_FOR_CONFIRMATION
            self._store_plan(request.user_id, plan)
            return FusionOrchestrationResult(
                status=FusionResultStatus.NEEDS_CONFIRMATION,
                message=plan.message or "Confirmation requise.",
                intent=intent,
                context=context,
                plan=plan,
                confirmation_prompt=plan.confirmation_prompt,
                events=events,
                observation=observation,
            )

        if not plan.steps and intent.kind == FusionIntentKind.UNKNOWN:
            plan.message = (
                "Fusion Orchestrator prêt — Intent, Context, Action Layer, "
                "Automation, Safety."
            )
            plan.state = FusionPlanState.READY
            return FusionOrchestrationResult(
                status=FusionResultStatus.READY,
                message=plan.message,
                intent=intent,
                context=context,
                plan=plan,
                observation=observation,
            )

        self._store_plan(request.user_id, plan)
        logger.info(
            "fusion_plan plan=%s intent=%s steps=%s",
            plan.plan_id,
            intent.kind.value,
            [s.action for s in plan.steps],
        )

        if request.execute and plan.steps:
            return self._execute_and_wrap(
                plan, request, intent, context, observation
            )

        return FusionOrchestrationResult(
            status=FusionResultStatus.READY,
            message=plan.message or "Plan prêt.",
            intent=intent,
            context=context,
            plan=plan,
            events=events,
            observation=observation,
        )

    def _execute_and_wrap(
        self,
        plan: FusionPlanModel,
        request: FusionPlanRequest,
        intent,
        context: FusionSessionSnapshot,
        observation: dict[str, Any],
    ) -> FusionOrchestrationResult:
        observation["pipeline"].append("action_layer")
        executed = self.action_layer.execute_plan(
            plan,
            user_id=request.user_id,
            context=context,
            max_retries=request.max_retries,
            get_batches=self.get_execution_batches,
        )
        if executed.last_room:
            with self._lock:
                self._last_room[request.user_id] = executed.last_room
        self._store_plan(request.user_id, executed)

        if executed.state == FusionPlanState.COMPLETED:
            status = FusionResultStatus.SUCCESS
        elif executed.state == FusionPlanState.PARTIAL:
            status = FusionResultStatus.PARTIAL_SUCCESS
        elif executed.state == FusionPlanState.CANCELLED:
            status = FusionResultStatus.CANCELLED
        elif executed.state == FusionPlanState.FAILED:
            status = FusionResultStatus.FAILED
        else:
            status = FusionResultStatus.READY

        return FusionOrchestrationResult(
            status=status,
            message=executed.message,
            intent=intent,
            context=context,
            plan=executed,
            events=list(executed.events),
            progress=list(executed.progress),
            observation=observation,
        )

    def explain(self, request: FusionExplainRequest) -> FusionExplainResponse:
        reason = request.last_denial_reason or self._last_denial.get(request.user_id)
        action = request.action
        if not action and request.text:
            intent = self.intent_agent.resolve(request.text)
            mapping = {
                FusionIntentKind.ADD_TO_STAGE: "addToStage",
                FusionIntentKind.CREATE_ROOM: "createRoom",
                FusionIntentKind.MOVE_PARTICIPANT: "moveParticipant",
                FusionIntentKind.CLOSE_ROOM: "closeRoom",
            }
            action = mapping.get(intent.kind)
        explanation = self.action_layer.explain_denial(
            action=action,
            context=request.context,
            last_reason=reason,
        )
        return FusionExplainResponse(explanation=explanation, action=action)

    def _handle_recap_query(
        self,
        request: FusionPlanRequest,
        intent,
        context: FusionSessionSnapshot,
        observation: dict[str, Any],
    ) -> FusionOrchestrationResult:
        observation["pipeline"].append("recap")
        role = context.local_role or "participant"
        fid = context.fusion_id or "session"
        level = str((intent.slots or {}).get("level") or "STANDARD")

        if intent.kind == FusionIntentKind.EXPORT_RECAP:
            check = self.permission_gate.check(
                "exportRecap", context, requester_id=request.user_id
            )
            if not check.allowed:
                return FusionOrchestrationResult(
                    status=FusionResultStatus.DENIED,
                    message=check.reason,
                    intent=intent,
                    context=context,
                    explanation=check.reason,
                    observation=observation,
                )

        if intent.kind == FusionIntentKind.DELETE_RECAP:
            check = self.permission_gate.check(
                "deleteRecap", context, requester_id=request.user_id
            )
            if not check.allowed:
                return FusionOrchestrationResult(
                    status=FusionResultStatus.DENIED,
                    message=check.reason,
                    intent=intent,
                    context=context,
                    explanation=check.reason,
                    observation=observation,
                )
            self.session_store.clear_session(fid)
            self._last_recap.pop(request.user_id, None)
            return FusionOrchestrationResult(
                status=FusionResultStatus.SUCCESS,
                message="Recap supprimé (session).",
                intent=intent,
                context=context,
                observation=observation,
            )

        # Audience may only get QUICK filtered recap
        if role.lower() == "audience" and level != "QUICK":
            level = "QUICK"

        try:
            lvl = RecapLevel(level)
        except ValueError:
            lvl = RecapLevel.STANDARD

        recap = self.recap_builder.build(
            level=lvl,
            context=context,
            requester_id=request.user_id,
            role=role,
            fusion_id=fid,
        )
        recap_dict = recap.to_dict()

        if intent.kind == FusionIntentKind.QUERY_TASKS:
            scope = (intent.slots or {}).get("scope", "self")
            if scope == "self":
                # Filter by requester display name if known
                name = context.local_user or request.user_id
                tasks = self.recap_builder.filter_tasks_for_user(recap, name)
                # Also include unassigned? No — only explicit assignee match
                recap_dict["tasks"] = [t.to_dict() for t in tasks]
                recap_dict["message"] = f"{len(tasks)} tâche(s) pour {name}."
            else:
                names = list((intent.slots or {}).get("participants") or [])
                if not names:
                    return FusionOrchestrationResult(
                        status=FusionResultStatus.AMBIGUOUS,
                        message="De qui veux-tu les tâches ?",
                        intent=intent,
                        context=context,
                        clarification="De qui veux-tu les tâches ?",
                        observation=observation,
                    )
                # Shared tasks only — no private
                tasks = self.recap_builder.filter_tasks_for_user(recap, names[0])
                recap_dict["tasks"] = [t.to_dict() for t in tasks]
                recap_dict["message"] = (
                    f"{len(tasks)} tâche(s) partagée(s) pour {names[0]}."
                )

        if intent.kind == FusionIntentKind.QUERY_DECISIONS:
            recap_dict["message"] = (
                f"{len(recap.decisions)} décision(s)."
                if recap.decisions
                else "Aucune décision enregistrée."
            )

        if intent.kind == FusionIntentKind.QUERY_OPEN_QUESTIONS:
            recap_dict["message"] = (
                f"{len(recap.questions)} question(s) ouverte(s)."
                if recap.questions
                else "Aucune question ouverte."
            )

        # Persist summary draft via CI (not auto LTM)
        summary_text = recap_dict.get("message") or "Fusion recap"
        self.summary.store_intelligence(request.user_id, summary_text)
        with self._lock:
            self._last_recap[request.user_id] = recap_dict

        plan = FusionPlanModel(
            plan_id=self._id("recap"),
            state=FusionPlanState.COMPLETED,
            steps=[self.summary.build_summary("sum0", level=level)],
            message=recap_dict.get("message") or "Recap prêt.",
            intent=intent,
            events=[FusionEventKind.SUMMARY_READY.value],
        )
        return FusionOrchestrationResult(
            status=FusionResultStatus.SUCCESS,
            message=plan.message,
            intent=intent,
            context=context,
            plan=plan,
            recap=recap_dict,
            events=plan.events,
            observation=observation,
        )

    def build_recap(
        self,
        *,
        context: FusionSessionSnapshot | None,
        user_id: str = "local",
        level: str = "STANDARD",
    ) -> dict[str, Any]:
        return self.summary.draft_recap(
            context,
            level=level,
            requester_id=user_id,
            role=(context.local_role if context else "participant") or "participant",
        )

    def plan_from_utterance(self, request: FusionPlanRequest) -> FusionPlanModel:
        """Backward-compatible façade used by router / Phase 8 tests."""
        result = self.handle(request)
        if result.plan is not None:
            return result.plan
        return FusionPlanModel(
            plan_id=self._id("empty"),
            state=FusionPlanState.FAILED,
            message=result.message,
            clarification=result.clarification,
        )

    # ------------------------------------------------------------------
    # Plan building
    # ------------------------------------------------------------------

    def _build_plan(
        self,
        intent,
        context: FusionSessionSnapshot,
        events: list[str],
    ) -> FusionPlanModel:
        kind = intent.kind
        slots = intent.slots or {}

        if kind == FusionIntentKind.CREATE_FUSION:
            names = list(slots.get("participants") or [])
            steps = [
                FusionPlanStepModel(
                    step_id="cf0",
                    action="createFusion",
                    agent=self.room.kind,
                    label="Créer une Fusion",
                    parameters={"participants": names, "mode": slots.get("mode")},
                )
            ]
            for i, p in enumerate(names):
                steps.append(self.participant.build_add(p, f"ap{i}"))
            if slots.get("mode") == "video" or "stage" in (intent.raw or "").lower():
                for i, p in enumerate(names[:2]):
                    steps.append(
                        self.stage.build_add(p, f"st{i}")
                    )
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message="Plan création Fusion.",
                events=[FusionEventKind.FUSION_CREATED.value] + events,
            )

        if kind == FusionIntentKind.JOIN_FUSION:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[
                    FusionPlanStepModel(
                        step_id="jf0",
                        action="joinFusion",
                        agent=self.room.kind,
                        label="Rejoindre la Fusion",
                    )
                ],
                message="Plan rejoindre Fusion.",
            )

        if kind == FusionIntentKind.LEAVE_FUSION:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[
                    FusionPlanStepModel(
                        step_id="lf0",
                        action="leaveFusion",
                        agent=self.room.kind,
                        label="Quitter la Fusion",
                    )
                ],
                message="Plan quitter Fusion.",
            )

        if kind == FusionIntentKind.MULTI_STEP:
            if slots.get("parallel_rooms"):
                rooms = list(slots["parallel_rooms"])
                steps = [
                    self.room.build_create(r, f"c{i}", parallel_group="rooms")
                    for i, r in enumerate(rooms)
                ]
                return FusionPlanModel(
                    plan_id=self._id("plan"),
                    steps=steps,
                    message="Deux créations indépendantes (parallélisables).",
                    events=[FusionEventKind.ROOM_CREATED.value],
                )
            room = str(slots.get("create_room") or "Design")
            create = self.room.build_create(room, "c0")
            steps: list[FusionPlanStepModel] = [create]
            for i, p in enumerate(list(slots.get("participants") or [])):
                steps.append(
                    self.participant.build_move(p, room, f"m{i}", depends_on=["c0"])
                )
            if slots.get("poll"):
                last = steps[-1].step_id
                steps.append(self.activity.build_poll("p0", depends_on=[last]))
            if slots.get("stage"):
                for i, p in enumerate(list(slots.get("participants") or [])[:2]):
                    steps.append(self.stage.build_add(p, f"st{i}"))
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message="Plan multi-agent prêt.",
            )

        if kind == FusionIntentKind.CREATE_ROOM:
            room = str(slots.get("room") or "Breakout")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.room.build_create(room, "c0")],
                message=f"Plan création room « {room} ».",
                events=[FusionEventKind.ROOM_CREATED.value],
            )

        if kind == FusionIntentKind.CLOSE_ROOM:
            room = str(slots.get("room") or "?")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.room.build_close(room, "x0")],
                require_confirmation=True,
                confirmation_prompt=(
                    f"Fermer « {room} » ramènera les participants en Main Room. Confirmer ?"
                ),
                confirmation_step_id="x0",
                state=FusionPlanState.WAITING_FOR_CONFIRMATION,
                message="Confirmation requise.",
            )

        if kind == FusionIntentKind.RENAME_ROOM:
            room = str(slots.get("room") or "Breakout")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.room.build_rename(room, f"{room} 2", "rn0")],
                message="Plan renommage room.",
            )

        if kind == FusionIntentKind.MOVE_PARTICIPANT:
            names = list(slots.get("participants") or [])
            room = str(slots.get("room") or "")
            steps = [
                self.participant.build_move(p, room, f"m{i}")
                for i, p in enumerate(names)
            ]
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message="Plan déplacement.",
                events=[FusionEventKind.PARTICIPANT_MOVED.value],
            )

        if kind == FusionIntentKind.FOLLOW_UP:
            names = list(slots.get("participants") or [])
            room = str(slots.get("room") or "")
            steps = [
                self.participant.build_move(p, room, f"fu_{i}")
                for i, p in enumerate(names)
            ]
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message=f"Suite : déplacer vers {room}.",
            )

        if kind == FusionIntentKind.ADD_PARTICIPANT:
            names = list(slots.get("participants") or [])
            steps = [self.participant.build_add(p, f"ap{i}") for i, p in enumerate(names)]
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message="Plan ajout participant.",
                events=[FusionEventKind.PARTICIPANT_ADDED.value],
            )

        if kind == FusionIntentKind.REMOVE_PARTICIPANT:
            names = list(slots.get("participants") or [])
            steps = [
                self.participant.build_remove(p, f"rp{i}") for i, p in enumerate(names)
            ]
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                require_confirmation=True,
                confirmation_prompt="Retirer ce participant ? Confirmer ?",
                confirmation_step_id=steps[0].step_id if steps else None,
                state=FusionPlanState.WAITING_FOR_CONFIRMATION,
                message="Confirmation requise.",
            )

        if kind == FusionIntentKind.MUTE_PARTICIPANT:
            names = list(slots.get("participants") or [])
            steps = [
                self.participant.build_mute(p, f"mu{i}") for i, p in enumerate(names)
            ]
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message="Plan mute.",
            )

        if kind == FusionIntentKind.ADD_TO_STAGE:
            names = list(slots.get("participants") or [])
            steps = [self.stage.build_add(p, f"st{i}") for i, p in enumerate(names)]
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message="Plan Stage.",
                events=[FusionEventKind.STAGE_CHANGED.value],
            )

        if kind == FusionIntentKind.REMOVE_FROM_STAGE:
            names = list(slots.get("participants") or [])
            steps = [
                self.stage.build_remove(p, f"rst{i}") for i, p in enumerate(names)
            ]
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=steps,
                message="Plan retirer Stage.",
                events=[FusionEventKind.STAGE_CHANGED.value],
            )

        if kind == FusionIntentKind.CREATE_POLL:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[
                    self.activity.build_poll(
                        "p0", question=slots.get("question")
                    )
                ],
                message="Plan activité.",
                events=[FusionEventKind.POLL_CREATED.value],
            )

        if kind == FusionIntentKind.START_WATCH:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.activity.build_watch("w0")],
                message="Plan Watch Together.",
                events=[FusionEventKind.ACTIVITY_STARTED.value],
            )

        if kind == FusionIntentKind.START_LISTEN:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.activity.build_listen("l0")],
                message="Plan Listen Together.",
                events=[FusionEventKind.ACTIVITY_STARTED.value],
            )

        if kind == FusionIntentKind.STOP_ACTIVITY:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.activity.build_stop("sa0")],
                message="Plan stop activité.",
            )

        if kind == FusionIntentKind.SHARE_SCREEN:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.media.build_share_screen("ms0")],
                message="Plan partage écran.",
                events=[FusionEventKind.MEDIA_SHARED.value],
            )

        if kind == FusionIntentKind.SHARE_CONTENT:
            mt = str(slots.get("media_type") or "file")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.media.build_share_content(mt, "mc0")],
                message="Plan partage contenu.",
                events=[FusionEventKind.MEDIA_SHARED.value],
            )

        if kind == FusionIntentKind.STOP_SHARING:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.media.build_stop("ss0")],
                message="Plan stop partage.",
            )

        if kind == FusionIntentKind.ENABLE_CAPTIONS:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.communication.build_captions(True, "cap0")],
                message="Plan captions.",
                events=[FusionEventKind.CAPTIONS_CHANGED.value],
            )

        if kind == FusionIntentKind.DISABLE_CAPTIONS:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.communication.build_captions(False, "cap0")],
                message="Plan captions off.",
                events=[FusionEventKind.CAPTIONS_CHANGED.value],
            )

        if kind == FusionIntentKind.SET_TRANSLATION:
            lang = str(slots.get("language") or "en-US")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.communication.build_translation(True, lang, "tr0")],
                message="Plan traduction.",
                events=[FusionEventKind.TRANSLATION_CHANGED.value],
            )

        if kind == FusionIntentKind.SET_LANGUAGE:
            lang = str(slots.get("language") or "en-US")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.communication.build_language(lang, "lang0")],
                message="Plan langue.",
            )

        if kind == FusionIntentKind.CREATE_TASK:
            text = str(slots.get("text") or "")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.collaboration.build_task(text, "tk0")],
                message="Plan tâche.",
                events=[FusionEventKind.TASK_DETECTED.value],
            )

        if kind == FusionIntentKind.ADD_NOTE:
            text = str(slots.get("text") or "")
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.collaboration.build_note(text, "nt0")],
                message="Plan note.",
                events=[FusionEventKind.NOTE_ADDED.value],
            )

        if kind == FusionIntentKind.REQUEST_SUMMARY:
            level = str(slots.get("level") or "STANDARD")
            recap = self.summary.draft_recap(
                context,
                level=level,
                requester_id=context.local_user or "local",
                role=context.local_role or "participant",
            )
            self.summary.store_intelligence(
                context.local_user or "local",
                f"Fusion recap ({level}): {recap.get('participant_count', 0)} participants",
            )
            if context.fusion_id:
                self.memory.remember_summary(
                    context.local_user or "local",
                    context.fusion_id,
                    str(recap.get("message") or recap),
                )
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[self.summary.build_summary("sum0", level=level)],
                message=str(recap.get("message") or "Plan résumé."),
                events=[FusionEventKind.SUMMARY_READY.value],
            )

        if kind == FusionIntentKind.SCHEDULE_FUSION:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[
                    FusionPlanStepModel(
                        step_id="sf0",
                        action="scheduleFusion",
                        agent=self.automation.kind,
                        label="Planifier une Fusion",
                        parameters=dict(slots),
                    )
                ],
                message="Plan schedule Fusion.",
            )

        if kind == FusionIntentKind.CANCEL_SCHEDULED_FUSION:
            return FusionPlanModel(
                plan_id=self._id("plan"),
                steps=[
                    FusionPlanStepModel(
                        step_id="csf0",
                        action="cancelScheduledFusion",
                        agent=self.automation.kind,
                        label="Annuler Fusion planifiée",
                    )
                ],
                message="Plan cancel schedule.",
            )

        return FusionPlanModel(
            plan_id=self._id("generic"),
            state=FusionPlanState.READY,
            message="Aucun plan spécifique.",
            intent=intent,
        )

    def _missing_slot_clarification(self, intent) -> str | None:
        slots = intent.slots or {}
        kind = intent.kind
        if kind == FusionIntentKind.MOVE_PARTICIPANT:
            names = list(slots.get("participants") or [])
            room = slots.get("room")
            if not names:
                return "Qui dois-je déplacer ?"
            if not room:
                return f"Dans quelle salle dois-je déplacer {names[0]} ?"
        if kind == FusionIntentKind.FOLLOW_UP:
            names = list(slots.get("participants") or [])
            if not names:
                return "Qui dois-je déplacer ?"
        if kind == FusionIntentKind.ADD_TO_STAGE:
            if not list(slots.get("participants") or []):
                return "Qui dois-je ajouter au Stage ?"
        if kind == FusionIntentKind.ADD_PARTICIPANT:
            if not list(slots.get("participants") or []):
                return "Qui dois-je ajouter ?"
        return None

    def _check_participant_ambiguity(
        self, intent, context: FusionSessionSnapshot
    ) -> str | None:
        names = list((intent.slots or {}).get("participants") or [])
        if not names or not context.participants:
            return None
        roster = list(context.participants)
        for name in names:
            resolved, matches = self.participant.resolve_or_ambiguous(name, roster)
            if matches and resolved is None:
                choices = ", ".join(matches)
                return f"Lequel veux-tu ? {choices}"
        # rewrite slots with resolved names
        resolved_names: list[str] = []
        for name in names:
            resolved, _ = self.participant.resolve_or_ambiguous(name, roster)
            resolved_names.append(resolved or name)
        intent.slots["participants"] = resolved_names
        return None

    def _resolve_ambiguity(
        self, request: FusionPlanRequest, observation: dict[str, Any]
    ) -> FusionOrchestrationResult:
        with self._lock:
            pending = self._pending_ambiguity.pop(
                request.pending_ambiguity_id or "", None
            )
        if not pending:
            return FusionOrchestrationResult(
                status=FusionResultStatus.FAILED,
                message="Ambiguïté expirée.",
                observation=observation,
            )
        intent = pending["intent"]
        intent.slots["participants"] = [request.selected_candidate]
        context = pending["context"]
        observation["pipeline"].append("ambiguity_resolved")
        return self.handle(
            FusionPlanRequest(
                text=intent.raw or request.text,
                user_id=pending["user_id"],
                context=context,
            )
        )

    # ------------------------------------------------------------------
    # Results / batches / automations (Phase 8 compatible)
    # ------------------------------------------------------------------

    def record_step_result(
        self,
        user_id: str,
        plan_id: str,
        result: FusionActionResultModel,
    ) -> FusionPlanModel | None:
        with self._lock:
            plan = self._plans.get(plan_id)
            if not plan:
                return None
            plan.results.append(result)
            entry = {
                "action": result.action,
                "success": result.success,
                "agent": result.agent,
                "message": result.message,
            }
            plan.history.append(entry)
            self._history.setdefault(user_id, []).append(entry)
            ok = sum(1 for r in plan.results if r.success)
            fail = len(plan.results) - ok
            if fail and ok:
                plan.state = FusionPlanState.PARTIAL
            elif fail and not ok:
                plan.state = FusionPlanState.FAILED
            elif len(plan.results) >= len(plan.steps):
                plan.state = FusionPlanState.COMPLETED
            plan.message = f"{ok} réussi(s), {fail} échec(s)." if fail else "OK"
            return plan

    def get_execution_batches(
        self, plan: FusionPlanModel
    ) -> list[list[FusionPlanStepModel]]:
        done: set[str] = set()
        remaining = list(plan.steps)
        batches: list[list[FusionPlanStepModel]] = []
        while remaining:
            ready = [s for s in remaining if all(d in done for d in s.depends_on)]
            if not ready:
                ready = [remaining[0]]
            groups: dict[str | None, list[FusionPlanStepModel]] = {}
            for s in ready:
                groups.setdefault(s.parallel_group, []).append(s)
            if None in groups and len(groups) == 1:
                batch = [groups[None][0]]
            elif any(k is not None for k in groups):
                batch = next(v for k, v in groups.items() if k is not None)
            else:
                batch = [groups[None][0]]
            batches.append(batch)
            for s in batch:
                done.add(s.step_id)
                remaining = [x for x in remaining if x.step_id != s.step_id]
        return batches

    def create_automation_from_utterance(
        self,
        request: FusionAutomationCreateRequest,
    ) -> FusionAutomationRule | None:
        from app.fusion_action.agents import _norm as eng_norm

        n = eng_norm(request.text)
        ctx = request.context
        role = (ctx.local_role if ctx else "host") or "host"
        fusion_id = ctx.fusion_id if ctx else None
        rule: FusionAutomationRule | None = None

        if ("fin" in n or "termine" in n or "ending" in n) and (
            "resume" in n or "résume" in request.text.lower() or "summary" in n
        ):
            rule = FusionAutomationRule(
                automation_id=self._id("auto"),
                trigger="FusionEnded",
                action="requestSummary",
                session_only=True if request.session_only else request.session_only,
                created_by_role=role,
                source_utterance=request.text,
                trigger_type=FusionAutomationTriggerType.SESSION_TRIGGER.value,
                fusion_id=fusion_id,
            )
        elif ("commence" in n or "debut" in n or "start" in n) and (
            "sous titre" in n or "caption" in n
        ):
            rule = FusionAutomationRule(
                automation_id=self._id("auto"),
                trigger="FusionStarted",
                action="setCaptions",
                parameters={"enabled": True},
                session_only=True,
                created_by_role=role,
                source_utterance=request.text,
                trigger_type=FusionAutomationTriggerType.EVENT_TRIGGER.value,
                fusion_id=fusion_id,
            )
        elif (
            ("breakout" in n or "salle" in n)
            and ("termine" in n or "ferme" in n or "fin" in n)
            and ("main" in n or "ramene" in n or "ramène" in request.text.lower())
        ):
            rule = FusionAutomationRule(
                automation_id=self._id("auto"),
                trigger="RoomClosed",
                action="leaveBreakoutToMain",
                session_only=True,
                created_by_role=role,
                source_utterance=request.text,
                trigger_type=FusionAutomationTriggerType.EVENT_TRIGGER.value,
                fusion_id=fusion_id,
            )
        elif ("quand" in n or "lorsque" in n) and (
            "rejoins" in n or "joins" in n or "arrive" in n
        ):
            rule = FusionAutomationRule(
                automation_id=self._id("auto"),
                trigger="ParticipantJoined",
                action="notifyUser",
                session_only=True,
                created_by_role=role,
                source_utterance=request.text,
                trigger_type=FusionAutomationTriggerType.CONDITION_TRIGGER.value,
                fusion_id=fusion_id,
            )
        elif "chaque semaine" in n or "chaque lundi" in n:
            rule = FusionAutomationRule(
                automation_id=self._id("auto"),
                trigger="WeeklySchedule",
                action="createFusion",
                session_only=False,
                created_by_role=role,
                source_utterance=request.text,
                trigger_type=FusionAutomationTriggerType.TIME_TRIGGER.value,
            )
        elif "rappelle" in n or "demain" in n:
            rule = FusionAutomationRule(
                automation_id=self._id("auto"),
                trigger="Reminder",
                action="notifyUser",
                session_only=False,
                created_by_role=role,
                source_utterance=request.text,
                trigger_type=FusionAutomationTriggerType.TIME_TRIGGER.value,
            )

        if rule is None:
            return None

        with self._lock:
            self._automations.setdefault(request.user_id, []).append(rule)

        if self._autonomous is not None and not rule.session_only:
            self._try_persist_autonomous(request.user_id, rule)

        if (
            self._scheduler is not None
            and rule.trigger_type == FusionAutomationTriggerType.TIME_TRIGGER.value
        ):
            self._try_schedule(request.user_id, rule)

        return rule

    def _try_schedule(self, user_id: str, rule: FusionAutomationRule) -> None:
        try:
            from app.modules.scheduler.schemas import Schedule

            self._scheduler.create_schedule(
                user_id,
                Schedule(
                    task_title=f"fusion_{rule.automation_id}",
                    schedule=rule.trigger,
                    reminder=True,
                ),
            )
        except Exception:
            return

    def dispatch_event(
        self, request: FusionEventDispatchRequest
    ) -> FusionEventDispatchResponse:
        with self._lock:
            rules = list(self._automations.get(request.user_id, []))

        triggered: list[FusionAutomationRule] = []
        actions: list[FusionActionRequest] = []
        for rule in rules:
            if rule.lifecycle not in {
                FusionAutomationLifecycle.ACTIVE,
                FusionAutomationLifecycle.CREATED,
            }:
                continue
            if rule.trigger != request.event:
                continue
            if rule.room_id and request.room_id and rule.room_id != request.room_id:
                continue
            if (
                rule.fusion_id
                and request.fusion_id
                and rule.fusion_id != request.fusion_id
                and rule.session_only
            ):
                continue
            rule.lifecycle = FusionAutomationLifecycle.TRIGGERED
            triggered.append(rule)
            actions.append(
                FusionActionRequest(
                    action=rule.action,
                    fusion_id=request.fusion_id or rule.fusion_id,
                    room_id=request.room_id or rule.room_id,
                    parameters=dict(rule.parameters),
                    confirmation_state="required"
                    if rule.requires_confirmation
                    else None,
                )
            )

        return FusionEventDispatchResponse(
            triggered=triggered,
            actions=actions,
            message=f"{len(triggered)} automation(s) déclenchée(s).",
        )

    def cancel_automation(self, user_id: str, automation_id: str) -> bool:
        with self._lock:
            for rule in self._automations.get(user_id, []):
                if rule.automation_id == automation_id:
                    rule.lifecycle = FusionAutomationLifecycle.CANCELLED
                    return True
        return False

    def list_automations(self, user_id: str) -> list[FusionAutomationRule]:
        with self._lock:
            return list(self._automations.get(user_id, []))

    def _try_persist_autonomous(self, user_id: str, rule: FusionAutomationRule) -> None:
        try:
            from datetime import datetime

            from app.autonomous_action_engine.schemas import AutonomousActionRecord

            now = datetime.utcnow().isoformat(timespec="seconds")
            self._autonomous.create_record(
                user_id,
                AutonomousActionRecord(
                    action_id=rule.automation_id,
                    action_goal=rule.source_utterance or rule.action,
                    action_type="fusion_automation",
                    target_system="funet_fusion",
                    required_tools=["fusion_action", "fusion_session_ops"],
                    execution_plan=[f"{rule.trigger} -> {rule.action}"],
                    execution_result="registered",
                    risk_level=20 if not rule.requires_confirmation else 55,
                    approval_required=rule.requires_confirmation,
                    status=rule.lifecycle.value,
                    progress_percentage=0,
                    created_at=now,
                    updated_at=now,
                ),
            )
        except Exception:
            return

    def _store_plan(self, user_id: str, plan: FusionPlanModel) -> FusionPlanModel:
        with self._lock:
            self._plans[plan.plan_id] = plan
        return plan

    def _get_plan(self, plan_id: str) -> FusionPlanModel | None:
        with self._lock:
            return self._plans.get(plan_id)

    def _id(self, prefix: str) -> str:
        return f"{prefix}_{uuid.uuid4().hex[:10]}"


# Alias requested by Phase 7 naming
FusionOrchestratorAgent = FusionOrchestrator
