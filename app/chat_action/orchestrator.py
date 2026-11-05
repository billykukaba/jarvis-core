"""ChatOrchestrator — multi-agent Chat intelligence (OMNI Core).

Pipeline:
  Intent → Context → Safety → specialized agents → Plan → Action Layer → Result

Phase 2: execute=True runs ChatActionLayer. Automation reuses SchedulerEngine.

Not a ChatSuperAgent: coordinates specialized agents only.
ChatOrchestratorAgent = this coordinator (agent #1).
"""

from __future__ import annotations

import logging
import uuid
from threading import Lock
from typing import Any

from app.chat_action.action_layer import ChatActionLayer
from app.chat_action.agents import (
    ChatCallAgent,
    ChatContactAgent,
    ChatContextAgent,
    ChatConversationAgent,
    ChatGroupAgent,
    ChatIntentAgent,
    ChatInvitationAgent,
    ChatMediaAgent,
    ChatMemorySummaryAgent,
    ChatMessageAgent,
    ChatNotificationAgent,
    ChatPrivacySafetyAgent,
    ChatSearchAgent,
    ChatStatusAgent,
    ChatStatusCounterAgent,
    _norm,
)
from app.chat_action.automation import ChatAutomationAgent
from app.chat_action.permissions import ChatPermissionGate
from app.chat_action.schemas import (
    ChatAgentKind,
    ChatAgentResult,
    ChatError,
    ChatEventDispatchRequest,
    ChatEventDispatchResponse,
    ChatEventKind,
    ChatIntentKind,
    ChatOrchestrationResult,
    ChatPlanModel,
    ChatPlanRequest,
    ChatPlanState,
    ChatPlanStepModel,
    ChatResultStatus,
    ChatSessionSnapshot,
    ChatStatusCountResult,
)
from app.chat_action.session_store import ChatSessionStore

logger = logging.getLogger("omni.chat.orchestrator")


def _kind_sets_last_contact(kind: ChatIntentKind) -> bool:
    return kind in {
        ChatIntentKind.OPEN_CONVERSATION,
        ChatIntentKind.SEND_MESSAGE,
        ChatIntentKind.REPLY_MESSAGE,
        ChatIntentKind.FOLLOW_UP,
        ChatIntentKind.START_CALL,
        ChatIntentKind.START_VIDEO_CALL,
        ChatIntentKind.SEND_MEDIA,
    }


class ChatOrchestrator:
    """Coordinates Chat specialized agents (ChatOrchestratorAgent)."""

    kind = ChatAgentKind.ORCHESTRATOR

    def __init__(
        self,
        memory_engine: Any | None = None,
        conversation_intelligence_engine: Any | None = None,
        context_engine: Any | None = None,
        contact_engine: Any | None = None,
        notification_engine: Any | None = None,
        scheduler_engine: Any | None = None,
    ) -> None:
        self._lock = Lock()
        self._plans: dict[str, ChatPlanModel] = {}
        self._pending_ambiguity: dict[str, dict[str, Any]] = {}
        self._last_contact: dict[str, str] = {}
        self._last_conversation: dict[str, str] = {}
        self._history: dict[str, list[dict[str, Any]]] = {}

        self.session_store = ChatSessionStore()

        self.intent_agent = ChatIntentAgent()
        self.context_agent = ChatContextAgent(context_engine)
        self.conversation_agent = ChatConversationAgent(
            conversation_intelligence_engine
        )
        self.message_agent = ChatMessageAgent()
        self.search_agent = ChatSearchAgent()
        self.media_agent = ChatMediaAgent()
        self.group_agent = ChatGroupAgent()
        self.contact_agent = ChatContactAgent(contact_engine)
        self.status_agent = ChatStatusAgent()
        self.status_counter = ChatStatusCounterAgent()
        self.invitation_agent = ChatInvitationAgent()
        self.call_agent = ChatCallAgent()
        self.notification_agent = ChatNotificationAgent(notification_engine)
        self.privacy = ChatPrivacySafetyAgent()
        self.permission_gate = ChatPermissionGate(self.privacy)
        self.memory_summary = ChatMemorySummaryAgent(
            memory_engine=memory_engine,
            conversation_intelligence_engine=conversation_intelligence_engine,
            session_store=self.session_store,
        )
        self.automation = ChatAutomationAgent(scheduler_engine)
        self.action_layer = ChatActionLayer(safety=self.privacy)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def handle(self, request: ChatPlanRequest) -> ChatOrchestrationResult:
        observation: dict[str, Any] = {
            "pipeline": ["orchestrator"],
            "phase": "2_action",
        }

        if request.selected_candidate and request.pending_ambiguity_id:
            return self._resolve_ambiguity(request, observation)

        # Automation shortcut (SchedulerEngine) — before chat intent fan-out
        if self.automation.is_automation_utterance(request.text):
            auto = self.automation.schedule(
                user_id=request.user_id, text=request.text
            )
            observation["pipeline"].append("automation")
            return ChatOrchestrationResult(
                status=(
                    ChatResultStatus.SUCCESS
                    if auto.success
                    else ChatResultStatus.FAILED
                ),
                message=auto.message,
                observation=observation,
                events=list(auto.events or []),
            )

        last_contact = request.last_contact or self._last_contact.get(request.user_id)

        intent = self.intent_agent.resolve(
            request.text,
            has_pending_confirmation=bool(request.pending_plan_id),
            last_contact=last_contact,
        )
        observation["pipeline"].append("intent")
        observation["intent"] = intent.kind.value

        if intent.kind == ChatIntentKind.CONFIRM and request.pending_plan_id:
            return self._confirm_plan(request, observation)
        if intent.kind == ChatIntentKind.CANCEL:
            return ChatOrchestrationResult(
                status=ChatResultStatus.CANCELLED,
                message="Action annulée.",
                intent=intent,
                observation=observation,
            )

        context = self.context_agent.build(
            request.context,
            user_id=request.user_id,
            session_store=self.session_store,
        )
        # Restore conversation focus from session if omitted
        if not context.conversation_id:
            focus = self.session_store.get_user_focus(request.user_id)
            if focus:
                context.conversation_id = focus
        observation["pipeline"].append("context")

        continuity = self.conversation_agent.analyze_continuity(
            context, request.text
        )
        observation["pipeline"].append("conversation")
        observation["continuity"] = continuity

        pronouns = self.context_agent.resolve_pronouns(context, last_contact)
        observation["pronouns"] = pronouns

        # Ambiguity / contact resolution for named contacts
        contact_names = list(intent.slots.get("contacts") or [])
        if not contact_names and intent.slots.get("members"):
            contact_names = list(intent.slots.get("members") or [])
        resolved_contact: str | None = last_contact
        known = list(
            dict.fromkeys(
                list(context.known_contacts)
                + list(context.participants)
                + (["Neville", "Aiko", "Billy", "John Smith", "John Doe"])
            )
        )

        if contact_names:
            primary = contact_names[0]
            resolved = self.contact_agent.resolve(primary, known=known)
            observation["pipeline"].append("contact")
            if resolved.needs_clarification and resolved.result.get("candidates"):
                amb_id = str(uuid.uuid4())
                with self._lock:
                    self._pending_ambiguity[amb_id] = {
                        "intent": intent,
                        "context": context,
                        "candidates": resolved.result["candidates"],
                        "text": request.text,
                    }
                return ChatOrchestrationResult(
                    status=ChatResultStatus.AMBIGUOUS,
                    message=resolved.message,
                    intent=intent,
                    context=context,
                    clarification=resolved.message,
                    observation={
                        **observation,
                        "pending_ambiguity_id": amb_id,
                        "candidates": resolved.result["candidates"],
                    },
                )
            resolved_contact = resolved.result.get("contact") or primary

        plan = self._build_plan(
            intent=intent,
            context=context,
            resolved_contact=resolved_contact,
            pronouns=pronouns,
            observation=observation,
        )

        # Safety on first actionable step
        if plan.steps:
            denied = self.privacy.check(plan.steps[0].action, context)
            observation["pipeline"].append("privacy_safety")
            if denied is not None:
                return ChatOrchestrationResult(
                    status=ChatResultStatus.DENIED,
                    message=denied.message,
                    intent=intent,
                    context=context,
                    plan=plan,
                    observation=observation,
                    events=[ChatEventKind.PERMISSION_DENIED.value],
                    error=ChatError(
                        code="permission",
                        message=denied.message,
                        retryable=False,
                    ),
                )

        # Track conversational follow-up — prefer resolved interlocutor, never verbs
        if resolved_contact and _norm(resolved_contact) not in {
            "envoie",
            "reponds",
            "réponds",
            "ouvre",
            "appelle",
        }:
            with self._lock:
                self._last_contact[request.user_id] = resolved_contact
            plan.last_contact = resolved_contact
        elif _kind_sets_last_contact(intent.kind) and intent.slots.get("contacts"):
            c = intent.slots["contacts"][0]
            with self._lock:
                self._last_contact[request.user_id] = c
            plan.last_contact = c
        if context.conversation_id:
            self.session_store.set_user_focus(
                request.user_id, context.conversation_id
            )
            self.session_store.update_follow_up(
                context.conversation_id,
                contact=resolved_contact,
                media_ref=context.selected_media_ref,
                message_id=context.selected_message_id,
            )
            with self._lock:
                self._last_conversation[request.user_id] = context.conversation_id

        with self._lock:
            self._plans[plan.plan_id] = plan

        # Status counter from context metadata (same source contract as FUNET)
        statuses = list((context.metadata or {}).get("statuses") or [])
        if statuses:
            self.action_layer.seed_statuses(request.user_id, statuses)
        count_info = self.status_counter.compute(
            self.action_layer.get_session(request.user_id).statuses or statuses
        )
        plan.status_count = count_info["status_count"]
        observation["pipeline"].append("status_counter")
        observation["status_count"] = count_info["status_count"]

        # Soft-run session summary when not executing Action Layer yet
        if intent.kind == ChatIntentKind.REQUEST_SUMMARY and not request.execute:
            summary = self.memory_summary.build_summary(context, request.text)
            plan.results.append(summary)
            plan.events.append(ChatEventKind.SUMMARY_READY.value)
            observation["pipeline"].append("memory_summary")

        status = ChatResultStatus.READY
        if plan.require_confirmation:
            status = ChatResultStatus.NEEDS_CONFIRMATION
        if intent.kind == ChatIntentKind.UNKNOWN:
            status = ChatResultStatus.FAILED

        progress: list[dict[str, Any]] = []
        if (
            request.execute
            and status == ChatResultStatus.READY
            and plan.steps
            and not plan.require_confirmation
        ):
            observation["pipeline"].append("action_layer")
            plan = self.action_layer.execute_plan(
                plan, user_id=request.user_id, context=context
            )
            progress = list(plan.history or [])
            if plan.state == ChatPlanState.COMPLETED:
                status = ChatResultStatus.SUCCESS
            elif plan.state == ChatPlanState.PARTIAL:
                status = ChatResultStatus.PARTIAL_SUCCESS
            elif plan.state == ChatPlanState.WAITING_FOR_CONFIRMATION:
                status = ChatResultStatus.NEEDS_CONFIRMATION
            elif plan.state == ChatPlanState.CANCELLED:
                status = ChatResultStatus.CANCELLED
            else:
                status = ChatResultStatus.FAILED
            # Refresh counter after status actions
            count_info = self.status_counter.compute(
                self.action_layer.get_session(request.user_id).statuses
            )
            plan.status_count = count_info["status_count"]

        with self._lock:
            self._plans[plan.plan_id] = plan

        return ChatOrchestrationResult(
            status=status,
            message=plan.message or self._default_message(intent, plan),
            intent=intent,
            context=context,
            plan=plan,
            confirmation_prompt=plan.confirmation_prompt,
            events=list(plan.events),
            observation=observation,
            status_count=plan.status_count,
            progress=progress,
        )

    def status_count_for(
        self, statuses: list[dict[str, Any]] | None
    ) -> ChatStatusCountResult:
        info = self.status_counter.compute(statuses)
        return ChatStatusCountResult(
            status_count=info["status_count"],
            unread_ids=list(info["unread_ids"]),
            display=info["display"],
            hidden=info["hidden"],
        )

    def mark_status_read(
        self, user_id: str, status_id: str, statuses: list[dict[str, Any]] | None = None
    ) -> ChatStatusCountResult:
        if statuses is not None:
            self.action_layer.seed_statuses(user_id, statuses)
        session = self.action_layer.get_session(user_id)
        info = self.status_counter.after_viewed(session.statuses, status_id)
        self.action_layer.emit(
            ChatEventKind.STATUS_COUNT_CHANGED.value,
            {"status_count": info["status_count"], "status_id": status_id},
        )
        return ChatStatusCountResult(
            status_count=info["status_count"],
            unread_ids=list(info["unread_ids"]),
            display=info["display"],
            hidden=info["hidden"],
        )

    def plan_from_utterance(self, request: ChatPlanRequest) -> ChatOrchestrationResult:
        req = ChatPlanRequest(
            text=request.text,
            user_id=request.user_id,
            context=request.context,
            last_contact=request.last_contact,
            execute=False,
            surface=request.surface,
        )
        return self.handle(req)

    def resolve_intent(self, text: str, *, last_contact: str | None = None) -> dict:
        intent = self.intent_agent.resolve(text, last_contact=last_contact)
        from dataclasses import asdict

        return asdict(intent)

    def dispatch_event(
        self, request: ChatEventDispatchRequest
    ) -> ChatEventDispatchResponse:
        """Acknowledge Chat events — reuses in-module dispatch (no second EventBus)."""
        event = request.event
        side: list[str] = []
        if request.conversation_id and event:
            self.session_store.add_fact(
                request.conversation_id,
                kind="event",
                text=event,
                metadata=dict(request.payload or {}),
            )
            side.append("session_timeline")
        if event == ChatEventKind.NOTIFICATION_RAISED.value:
            self.notification_agent.describe(
                str((request.payload or {}).get("kind", "message"))
            )
            side.append("notification_agent")
        return ChatEventDispatchResponse(
            acknowledged=True,
            event=event,
            message=f"Événement {event} enregistré (session).",
            side_effects=side,
        )

    # ------------------------------------------------------------------
    # Plan builders
    # ------------------------------------------------------------------

    def _build_plan(
        self,
        *,
        intent,
        context: ChatSessionSnapshot,
        resolved_contact: str | None,
        pronouns: dict[str, Any],
        observation: dict[str, Any],
    ) -> ChatPlanModel:
        plan_id = str(uuid.uuid4())
        steps: list[ChatPlanStepModel] = []
        events: list[str] = []
        message = ""
        require_confirmation = False
        confirmation_prompt = None

        kind = intent.kind

        if kind == ChatIntentKind.MULTI_STEP:
            observation["pipeline"].append("multi_agent")
            query = intent.slots.get("utterance") or ""
            hint = intent.slots.get("media_hint") or "media"
            steps.append(self.search_agent.plan(query, media_only=True))
            steps.append(
                self.media_agent.plan_prepare(
                    media_ref=context.selected_media_ref, hint=hint
                )
            )
            contact = resolved_contact
            if intent.slots.get("contacts"):
                # Prefer last name in utterance as recipient (e.g. Aiko)
                names = intent.slots["contacts"]
                contact = names[-1] if names else contact
            steps.append(
                self.message_agent.plan_send(
                    contact=contact, body="", media=True
                )
            )
            events.extend(
                [
                    ChatEventKind.SEARCH_COMPLETED.value,
                    ChatEventKind.MEDIA_PREPARED.value,
                    ChatEventKind.MESSAGE_SENT.value,
                ]
            )
            message = (
                f"Plan multi-agents : rechercher le média, le préparer, "
                f"puis l'envoyer à {contact or 'destinataire'}."
            )

        elif kind in {
            ChatIntentKind.SEND_MESSAGE,
            ChatIntentKind.FOLLOW_UP,
        }:
            body = intent.slots.get("body") or ""
            contact = resolved_contact or pronouns.get("lui")
            steps.append(
                self.message_agent.plan_send(contact=contact, body=body)
            )
            events.append(ChatEventKind.MESSAGE_SENT.value)
            message = f"Prêt à envoyer un message" + (
                f" à {contact}." if contact else "."
            )
            observation["pipeline"].append("message")

        elif kind == ChatIntentKind.REPLY_MESSAGE:
            steps.append(
                self.message_agent.plan_reply(
                    body=intent.slots.get("body") or "",
                    message_id=context.selected_message_id,
                )
            )
            events.append(ChatEventKind.MESSAGE_SENT.value)
            message = "Prêt à répondre au message."
            observation["pipeline"].append("message")

        elif kind == ChatIntentKind.EDIT_MESSAGE:
            steps.append(
                self.message_agent.plan_mutate("editMessage", "Modifier le message")
            )
            events.append(ChatEventKind.MESSAGE_EDITED.value)
        elif kind == ChatIntentKind.DELETE_MESSAGE:
            steps.append(
                self.message_agent.plan_mutate(
                    "deleteMessage", "Supprimer le message"
                )
            )
            require_confirmation = True
            confirmation_prompt = "Confirmer la suppression du message ?"
            events.append(ChatEventKind.MESSAGE_DELETED.value)
        elif kind == ChatIntentKind.FORWARD_MESSAGE:
            steps.append(
                self.message_agent.plan_mutate(
                    "forwardMessage", "Transférer le message"
                )
            )
        elif kind == ChatIntentKind.PIN_MESSAGE:
            steps.append(
                self.message_agent.plan_mutate("pinMessage", "Épingler le message")
            )
        elif kind == ChatIntentKind.REACT_MESSAGE:
            steps.append(
                self.message_agent.plan_mutate("reactMessage", "Réagir au message")
            )

        elif kind == ChatIntentKind.SEARCH_CHAT:
            steps.append(
                self.search_agent.plan(intent.slots.get("query") or intent.raw)
            )
            events.append(ChatEventKind.SEARCH_COMPLETED.value)
            message = "Recherche Chat préparée."
            observation["pipeline"].append("search")

        elif kind == ChatIntentKind.SEND_MEDIA:
            steps.append(
                self.media_agent.plan_prepare(
                    media_ref=context.selected_media_ref, hint="media"
                )
            )
            steps.append(
                self.message_agent.plan_send(
                    contact=resolved_contact, body="", media=True
                )
            )
            events.extend(
                [
                    ChatEventKind.MEDIA_PREPARED.value,
                    ChatEventKind.MESSAGE_SENT.value,
                ]
            )
            observation["pipeline"].extend(["media", "message"])

        elif kind == ChatIntentKind.OPEN_CONVERSATION:
            steps.append(
                ChatPlanStepModel(
                    step_id=str(uuid.uuid4())[:8],
                    action="openConversation",
                    agent=ChatAgentKind.CONTEXT,
                    label="Ouvrir la conversation"
                    + (f" avec {resolved_contact}" if resolved_contact else ""),
                    target=resolved_contact,
                )
            )
            events.append(ChatEventKind.CONVERSATION_OPENED.value)
            message = "Ouverture de conversation préparée."

        elif kind == ChatIntentKind.CREATE_GROUP:
            title = intent.slots.get("title") or "Nouveau groupe"
            members = list(intent.slots.get("members") or [])
            steps.extend(self.group_agent.plan_create(title=title, members=members))
            events.append(ChatEventKind.GROUP_CREATED.value)
            observation["pipeline"].append("group")
            message = f"Création du groupe « {title} » préparée."

        elif kind == ChatIntentKind.ADD_MEMBER:
            steps.extend(
                self.group_agent.plan_member(
                    "addMember", list(intent.slots.get("members") or [])
                )
            )
            events.append(ChatEventKind.PARTICIPANT_ADDED.value)
        elif kind == ChatIntentKind.REMOVE_MEMBER:
            steps.extend(
                self.group_agent.plan_member(
                    "removeMember", list(intent.slots.get("members") or [])
                )
            )
            require_confirmation = True
            confirmation_prompt = "Confirmer le retrait du membre ?"
            events.append(ChatEventKind.PARTICIPANT_REMOVED.value)

        elif kind in {
            ChatIntentKind.OPEN_STATUS,
            ChatIntentKind.REPLY_STATUS,
            ChatIntentKind.CREATE_STATUS,
        }:
            steps.append(self.status_agent.plan(kind))
            events.append(ChatEventKind.STATUS_OPENED.value)
            observation["pipeline"].append("status")

        elif kind in {
            ChatIntentKind.MANAGE_INVITATION,
            ChatIntentKind.ACCEPT_INVITATION,
            ChatIntentKind.DECLINE_INVITATION,
        }:
            steps.append(self.invitation_agent.plan(kind))
            if kind == ChatIntentKind.ACCEPT_INVITATION:
                events.append(ChatEventKind.INVITATION_ACCEPTED.value)
            elif kind == ChatIntentKind.DECLINE_INVITATION:
                events.append(ChatEventKind.INVITATION_DECLINED.value)
            else:
                events.append(ChatEventKind.INVITATION_RECEIVED.value)
            observation["pipeline"].append("invitation")

        elif kind in {
            ChatIntentKind.START_CALL,
            ChatIntentKind.START_VIDEO_CALL,
            ChatIntentKind.END_CALL,
        }:
            steps.append(
                self.call_agent.plan(kind, contact=resolved_contact)
            )
            events.append(
                ChatEventKind.CALL_ENDED.value
                if kind == ChatIntentKind.END_CALL
                else ChatEventKind.CALL_STARTED.value
            )
            observation["pipeline"].append("call")

        elif kind == ChatIntentKind.QUERY_NOTIFICATIONS:
            steps.append(self.notification_agent.plan_query())
            events.append(ChatEventKind.NOTIFICATION_RAISED.value)
            observation["pipeline"].append("notification")

        elif kind == ChatIntentKind.REQUEST_SUMMARY:
            steps.append(
                self.memory_summary.plan_summary(context.conversation_id)
            )
            observation["pipeline"].append("memory_summary")

        elif kind == ChatIntentKind.REMEMBER:
            steps.append(
                ChatPlanStepModel(
                    step_id=str(uuid.uuid4())[:8],
                    action="rememberPersistent",
                    agent=ChatAgentKind.MEMORY_SUMMARY,
                    label="Mémoriser explicitement",
                    parameters={"visibility": "PERSISTENT"},
                )
            )
            require_confirmation = True
            confirmation_prompt = "Confirmer l'enregistrement en mémoire permanente ?"

        elif kind == ChatIntentKind.BLOCK_CONTACT:
            steps.append(
                ChatPlanStepModel(
                    step_id=str(uuid.uuid4())[:8],
                    action="blockContact",
                    agent=ChatAgentKind.PRIVACY_SAFETY,
                    label="Bloquer le contact",
                    target=resolved_contact,
                )
            )
            require_confirmation = True
            confirmation_prompt = f"Confirmer le blocage de {resolved_contact} ?"

        elif kind == ChatIntentKind.REPORT_CONTENT:
            steps.append(
                ChatPlanStepModel(
                    step_id=str(uuid.uuid4())[:8],
                    action="reportContent",
                    agent=ChatAgentKind.PRIVACY_SAFETY,
                    label="Signaler le contenu",
                )
            )
            require_confirmation = True
            confirmation_prompt = "Confirmer le signalement ?"

        else:
            message = "Je n'ai pas compris l'intention Chat."
            return ChatPlanModel(
                plan_id=plan_id,
                state=ChatPlanState.FAILED,
                steps=[],
                message=message,
                intent=intent,
            )

        return ChatPlanModel(
            plan_id=plan_id,
            state=(
                ChatPlanState.WAITING_FOR_CONFIRMATION
                if require_confirmation
                else ChatPlanState.READY
            ),
            steps=steps,
            require_confirmation=require_confirmation,
            confirmation_prompt=confirmation_prompt,
            message=message or self._default_message(intent, None),
            intent=intent,
            events=events,
            last_contact=resolved_contact,
        )

    def _default_message(self, intent, plan: ChatPlanModel | None) -> str:
        if plan and plan.message:
            return plan.message
        return f"Plan Chat prêt ({intent.kind.value})."

    def _confirm_plan(
        self, request: ChatPlanRequest, observation: dict[str, Any]
    ) -> ChatOrchestrationResult:
        with self._lock:
            plan = self._plans.get(request.pending_plan_id or "")
        if not plan:
            return ChatOrchestrationResult(
                status=ChatResultStatus.FAILED,
                message="Aucun plan en attente.",
                observation={
                    **observation,
                    "pending_plan_id": request.pending_plan_id,
                },
                error=ChatError(code="no_pending_plan", message="Plan introuvable"),
            )
        if request.confirm is False:
            plan.state = ChatPlanState.CANCELLED
            return ChatOrchestrationResult(
                status=ChatResultStatus.CANCELLED,
                message="Plan annulé.",
                plan=plan,
                observation=observation,
            )
        plan.state = ChatPlanState.READY
        plan.require_confirmation = False
        # Persist explicit remember only after confirmation
        if plan.intent and plan.intent.kind == ChatIntentKind.REMEMBER:
            mem = self.memory_summary.remember_explicit(
                user_id=request.user_id,
                text=plan.intent.raw or plan.message,
                conversation_id=(
                    request.context.conversation_id if request.context else None
                ),
            )
            plan.results.append(mem)
            observation["pipeline"].append("memory_summary")
        # Execute remaining steps when confirm + execute
        if request.execute and plan.steps:
            plan = self.action_layer.execute_plan(
                plan, user_id=request.user_id, context=request.context
            )
            status = (
                ChatResultStatus.SUCCESS
                if plan.state == ChatPlanState.COMPLETED
                else ChatResultStatus.PARTIAL_SUCCESS
            )
        else:
            status = ChatResultStatus.READY
        return ChatOrchestrationResult(
            status=status,
            message="Plan confirmé.",
            plan=plan,
            intent=plan.intent,
            observation=observation,
            progress=list(plan.history or []),
            status_count=plan.status_count,
        )

    def _resolve_ambiguity(
        self, request: ChatPlanRequest, observation: dict[str, Any]
    ) -> ChatOrchestrationResult:
        pending = self._pending_ambiguity.pop(request.pending_ambiguity_id or "", None)
        if not pending:
            return ChatOrchestrationResult(
                status=ChatResultStatus.FAILED,
                message="Ambiguïté expirée.",
                observation=observation,
            )
        chosen = request.selected_candidate or ""
        with self._lock:
            self._last_contact[request.user_id] = chosen
        # Re-run with clarified contact
        return self.handle(
            ChatPlanRequest(
                text=pending["text"],
                user_id=request.user_id,
                context=pending.get("context") or request.context,
                last_contact=chosen,
                execute=False,
                surface=request.surface,
            )
        )
