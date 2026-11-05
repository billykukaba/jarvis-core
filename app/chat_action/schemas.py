"""Contracts for Chat product intelligence (OMNI Core).

Stdlib dataclasses — no pydantic required for engine/tests.
Distinct from app/chat (OMNI-user reply engine).
Reuses generic Memory / Context / ConversationIntelligence via adapters.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class ChatAgentKind(str, Enum):
    ORCHESTRATOR = "chat_orchestrator"
    INTENT = "chat_intent"
    CONTEXT = "chat_context"
    CONVERSATION = "chat_conversation"
    MESSAGE = "chat_message"
    SEARCH = "chat_search"
    MEDIA = "chat_media"
    GROUP = "chat_group"
    CONTACT = "chat_contact"
    STATUS = "chat_status"
    STATUS_COUNTER = "chat_status_counter"
    INVITATION = "chat_invitation"
    CALL = "chat_call"
    NOTIFICATION = "chat_notification"
    PRIVACY_SAFETY = "chat_privacy_safety"
    MEMORY_SUMMARY = "chat_memory_summary"


class ChatIntentKind(str, Enum):
    SEND_MESSAGE = "SEND_MESSAGE"
    REPLY_MESSAGE = "REPLY_MESSAGE"
    EDIT_MESSAGE = "EDIT_MESSAGE"
    DELETE_MESSAGE = "DELETE_MESSAGE"
    FORWARD_MESSAGE = "FORWARD_MESSAGE"
    PIN_MESSAGE = "PIN_MESSAGE"
    REACT_MESSAGE = "REACT_MESSAGE"
    SEARCH_CHAT = "SEARCH_CHAT"
    OPEN_CONVERSATION = "OPEN_CONVERSATION"
    CREATE_GROUP = "CREATE_GROUP"
    ADD_MEMBER = "ADD_MEMBER"
    REMOVE_MEMBER = "REMOVE_MEMBER"
    RENAME_GROUP = "RENAME_GROUP"
    SEND_MEDIA = "SEND_MEDIA"
    OPEN_STATUS = "OPEN_STATUS"
    REPLY_STATUS = "REPLY_STATUS"
    CREATE_STATUS = "CREATE_STATUS"
    MANAGE_INVITATION = "MANAGE_INVITATION"
    ACCEPT_INVITATION = "ACCEPT_INVITATION"
    DECLINE_INVITATION = "DECLINE_INVITATION"
    START_CALL = "START_CALL"
    START_VIDEO_CALL = "START_VIDEO_CALL"
    END_CALL = "END_CALL"
    REQUEST_SUMMARY = "REQUEST_SUMMARY"
    REMEMBER = "REMEMBER"
    QUERY_NOTIFICATIONS = "QUERY_NOTIFICATIONS"
    BLOCK_CONTACT = "BLOCK_CONTACT"
    REPORT_CONTENT = "REPORT_CONTENT"
    CONFIRM = "CONFIRM"
    CANCEL = "CANCEL"
    FOLLOW_UP = "FOLLOW_UP"
    MULTI_STEP = "MULTI_STEP"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"


class ChatResultStatus(str, Enum):
    SUCCESS = "SUCCESS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"
    AMBIGUOUS = "AMBIGUOUS"
    DENIED = "DENIED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    READY = "READY"
    PENDING = "PENDING"
    RUNNING = "RUNNING"


class ChatExecutionStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"
    AMBIGUOUS = "AMBIGUOUS"
    DENIED = "DENIED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ChatPlanState(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    WAITING_FOR_CONFIRMATION = "waiting_for_confirmation"
    RUNNING = "running"
    PARTIAL = "partial"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class ChatEventKind(str, Enum):
    MESSAGE_CREATED = "MessageCreated"
    MESSAGE_SENT = "MessageSent"
    MESSAGE_EDITED = "MessageEdited"
    MESSAGE_DELETED = "MessageDeleted"
    CONVERSATION_OPENED = "ConversationOpened"
    GROUP_CREATED = "GroupCreated"
    PARTICIPANT_ADDED = "ParticipantAdded"
    PARTICIPANT_REMOVED = "ParticipantRemoved"
    STATUS_OPENED = "StatusOpened"
    STATUS_REPLIED = "StatusReplied"
    INVITATION_RECEIVED = "InvitationReceived"
    INVITATION_ACCEPTED = "InvitationAccepted"
    INVITATION_DECLINED = "InvitationDeclined"
    CALL_STARTED = "CallStarted"
    CALL_ENDED = "CallEnded"
    SEARCH_COMPLETED = "SearchCompleted"
    SUMMARY_READY = "SummaryReady"
    MEDIA_PREPARED = "MediaPrepared"
    NOTIFICATION_RAISED = "NotificationRaised"
    PERMISSION_DENIED = "PermissionDenied"
    STATUS_VIEWED = "StatusViewed"
    STATUS_COUNT_CHANGED = "StatusCountChanged"
    CHAT_MESSAGE_SENT = "ChatMessageSent"
    CHAT_MESSAGE_RECEIVED = "ChatMessageReceived"
    CHAT_CONVERSATION_OPENED = "ChatConversationOpened"
    CHAT_STATUS_VIEWED = "ChatStatusViewed"
    CHAT_STATUS_COUNT_CHANGED = "ChatStatusCountChanged"
    CHAT_INVITATION_RECEIVED = "ChatInvitationReceived"
    CHAT_INVITATION_ACCEPTED = "ChatInvitationAccepted"
    CHAT_GROUP_CREATED = "ChatGroupCreated"
    CHAT_CALL_STARTED = "ChatCallStarted"
    CHAT_CALL_ENDED = "ChatCallEnded"
    CHAT_SUMMARY_READY = "ChatSummaryReady"
    AUTOMATION_SCHEDULED = "ChatAutomationScheduled"


@dataclass
class ChatSessionSnapshot:
    """Conversation context only — not a second global memory store."""

    conversation_id: str | None = None
    title: str | None = None
    local_user: str | None = None
    local_role: str = "member"  # owner | admin | member
    is_group: bool = False
    participants: list[str] = field(default_factory=list)
    participant_ids: list[str] = field(default_factory=list)
    selected_message_id: str | None = None
    selected_media_ref: str | None = None
    selected_status_id: str | None = None
    current_search: str | None = None
    recent_messages: list[str] = field(default_factory=list)
    known_contacts: list[str] = field(default_factory=list)
    pending_invitations: list[str] = field(default_factory=list)
    omni_enabled: bool = True  # technical flag: OMNI intelligence enabled
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatIntentModel:
    kind: ChatIntentKind
    confidence: float = 0.0
    slots: dict[str, Any] = field(default_factory=dict)
    candidates: list[str] = field(default_factory=list)
    raw: str = ""
    agent: str = ChatAgentKind.INTENT.value


@dataclass
class ChatAgentRequest:
    action: str
    conversation_id: str | None = None
    actor: str | None = None
    target: str | None = None
    target_ids: list[str] = field(default_factory=list)
    parameters: dict[str, Any] = field(default_factory=dict)
    context: ChatSessionSnapshot | None = None
    request_id: str | None = None


@dataclass
class ChatAgentResult:
    success: bool
    action: str
    message: str
    error: str | None = None
    reason: str | None = None
    permission_denied: bool = False
    needs_confirmation: bool = False
    needs_clarification: bool = False
    affected: dict[str, Any] = field(default_factory=dict)
    agent: str | None = None
    code: str | None = None
    status: str | None = None
    events: list[str] = field(default_factory=list)
    result: dict[str, Any] = field(default_factory=dict)
    retryable: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChatPlanStepModel:
    step_id: str
    action: str
    agent: ChatAgentKind
    label: str
    target: str | None = None
    value: str | None = None
    depends_on: list[str] = field(default_factory=list)
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatPlanModel:
    plan_id: str
    state: ChatPlanState = ChatPlanState.READY
    steps: list[ChatPlanStepModel] = field(default_factory=list)
    require_confirmation: bool = False
    confirmation_prompt: str | None = None
    results: list[ChatAgentResult] = field(default_factory=list)
    message: str = ""
    clarification: str | None = None
    intent: ChatIntentModel | None = None
    events: list[str] = field(default_factory=list)
    last_contact: str | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    progress: list[dict[str, Any]] = field(default_factory=list)
    status_count: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChatPlanRequest:
    """Alias conceptual: ChatIntentRequest + context."""

    text: str
    user_id: str = "local"
    context: ChatSessionSnapshot | None = None
    last_contact: str | None = None
    pending_plan_id: str | None = None
    confirm: bool | None = None
    pending_ambiguity_id: str | None = None
    selected_candidate: str | None = None
    execute: bool = False  # Phase 1: planning only by default
    surface: str = "chat"


# Backward-compatible alias name from the brief
ChatIntentRequest = ChatPlanRequest


@dataclass
class ChatConfirmationRequest:
    plan_id: str
    confirm: bool
    user_id: str = "local"


@dataclass
class ChatError:
    code: str
    message: str
    retryable: bool = False
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChatOrchestrationResult:
    status: ChatResultStatus
    message: str
    intent: ChatIntentModel | None = None
    context: ChatSessionSnapshot | None = None
    plan: ChatPlanModel | None = None
    clarification: str | None = None
    confirmation_prompt: str | None = None
    events: list[str] = field(default_factory=list)
    observation: dict[str, Any] = field(default_factory=dict)
    error: ChatError | None = None
    status_count: int | None = None
    progress: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChatAutomationCreateRequest:
    text: str
    user_id: str = "local"
    context: ChatSessionSnapshot | None = None
    session_only: bool = True


@dataclass
class ChatStatusCountRequest:
    user_id: str = "local"
    statuses: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ChatStatusCountResult:
    status_count: int
    unread_ids: list[str] = field(default_factory=list)
    display: str = "0"
    hidden: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ChatEventDispatchRequest:
    user_id: str = "local"
    event: str = ""
    conversation_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatEventDispatchResponse:
    acknowledged: bool = True
    event: str = ""
    message: str = ""
    side_effects: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
