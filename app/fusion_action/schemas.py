"""Contracts for Fusion product intelligence / Action Layer (OMNI Core).

Stdlib dataclasses — no pydantic required for engine/tests.
Distinct from context_fusion_engine (cognitive).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class FusionAgentKind(str, Enum):
    ORCHESTRATOR = "fusion_orchestrator"
    INTENT = "fusion_intent"
    CONTEXT = "fusion_context"
    PARTICIPANT = "fusion_participant"
    ROOM = "fusion_room"
    STAGE = "fusion_stage"
    MEDIA = "fusion_media"
    ACTIVITY = "fusion_activity"
    COMMUNICATION = "fusion_communication"
    COLLABORATION = "fusion_collaboration"
    MEMORY = "fusion_memory"
    AUTOMATION = "fusion_automation"
    SAFETY = "fusion_safety"
    SUMMARY = "fusion_summary"


class FusionIntentKind(str, Enum):
    CREATE_FUSION = "CREATE_FUSION"
    JOIN_FUSION = "JOIN_FUSION"
    LEAVE_FUSION = "LEAVE_FUSION"
    ADD_PARTICIPANT = "ADD_PARTICIPANT"
    REMOVE_PARTICIPANT = "REMOVE_PARTICIPANT"
    MUTE_PARTICIPANT = "MUTE_PARTICIPANT"
    ADD_TO_STAGE = "ADD_TO_STAGE"
    REMOVE_FROM_STAGE = "REMOVE_FROM_STAGE"
    CREATE_ROOM = "CREATE_ROOM"
    RENAME_ROOM = "RENAME_ROOM"
    CLOSE_ROOM = "CLOSE_ROOM"
    JOIN_ROOM = "JOIN_ROOM"
    LEAVE_ROOM = "LEAVE_ROOM"
    MOVE_PARTICIPANT = "MOVE_PARTICIPANT"
    SHARE_CONTENT = "SHARE_CONTENT"
    SHARE_SCREEN = "SHARE_SCREEN"
    STOP_SHARING = "STOP_SHARING"
    CREATE_POLL = "CREATE_POLL"
    START_WATCH = "START_WATCH"
    START_LISTEN = "START_LISTEN"
    STOP_ACTIVITY = "STOP_ACTIVITY"
    ENABLE_CAPTIONS = "ENABLE_CAPTIONS"
    DISABLE_CAPTIONS = "DISABLE_CAPTIONS"
    SET_TRANSLATION = "SET_TRANSLATION"
    SET_LANGUAGE = "SET_LANGUAGE"
    CREATE_TASK = "CREATE_TASK"
    ADD_NOTE = "ADD_NOTE"
    REQUEST_SUMMARY = "REQUEST_SUMMARY"
    REMEMBER = "REMEMBER"
    SCHEDULE_AUTOMATION = "SCHEDULE_AUTOMATION"
    SCHEDULE_FUSION = "SCHEDULE_FUSION"
    CANCEL_SCHEDULED_FUSION = "CANCEL_SCHEDULED_FUSION"
    QUERY_TASKS = "QUERY_TASKS"
    QUERY_DECISIONS = "QUERY_DECISIONS"
    QUERY_OPEN_QUESTIONS = "QUERY_OPEN_QUESTIONS"
    QUERY_PRIVATE_LEAK = "QUERY_PRIVATE_LEAK"
    EXPORT_RECAP = "EXPORT_RECAP"
    DELETE_RECAP = "DELETE_RECAP"
    CONFIRM = "CONFIRM"
    CANCEL = "CANCEL"
    FOLLOW_UP = "FOLLOW_UP"
    MULTI_STEP = "MULTI_STEP"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"


class FusionResultStatus(str, Enum):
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


class FusionExecutionStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"
    AMBIGUOUS = "AMBIGUOUS"
    DENIED = "DENIED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class FusionAutomationTriggerType(str, Enum):
    TIME_TRIGGER = "TIME_TRIGGER"
    EVENT_TRIGGER = "EVENT_TRIGGER"
    CONDITION_TRIGGER = "CONDITION_TRIGGER"
    SESSION_TRIGGER = "SESSION_TRIGGER"


class FusionPlanState(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    WAITING_FOR_CONFIRMATION = "waiting_for_confirmation"
    RUNNING = "running"
    PARTIAL = "partial"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class FusionAutomationLifecycle(str, Enum):
    CREATED = "created"
    ACTIVE = "active"
    PAUSED = "paused"
    TRIGGERED = "triggered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class FusionEventKind(str, Enum):
    FUSION_CREATED = "FusionCreated"
    FUSION_STARTED = "FusionStarted"
    FUSION_ENDED = "FusionEnded"
    PARTICIPANT_ADDED = "ParticipantAdded"
    PARTICIPANT_MOVED = "ParticipantMoved"
    STAGE_CHANGED = "StageChanged"
    ROOM_CREATED = "RoomCreated"
    ROOM_CLOSED = "RoomClosed"
    ACTIVITY_STARTED = "ActivityStarted"
    POLL_CREATED = "PollCreated"
    CAPTIONS_CHANGED = "CaptionsChanged"
    TRANSLATION_CHANGED = "TranslationChanged"
    DECISION_DETECTED = "DecisionDetected"
    TASK_DETECTED = "TaskDetected"
    SUMMARY_READY = "SummaryReady"
    MEDIA_SHARED = "MediaShared"
    NOTE_ADDED = "NoteAdded"
    ACTION_STARTED = "FusionActionStarted"
    ACTION_COMPLETED = "FusionActionCompleted"
    ACTION_FAILED = "FusionActionFailed"
    ACTION_CANCELLED = "FusionActionCancelled"
    AUTOMATION_CREATED = "FusionAutomationCreated"
    AUTOMATION_TRIGGERED = "FusionAutomationTriggered"
    AUTOMATION_COMPLETED = "FusionAutomationCompleted"


@dataclass
class FusionSessionSnapshot:
    """Session context only — not a second global memory store."""

    fusion_id: str | None = None
    title: str | None = None
    local_user: str | None = None
    local_role: str = "participant"
    viewing_room_id: str = "main"
    viewing_room_name: str = "Main Room"
    participants: list[str] = field(default_factory=list)
    participant_roles: dict[str, str] = field(default_factory=dict)
    rooms: list[str] = field(default_factory=list)
    breakout_rooms: list[str] = field(default_factory=list)
    stage_primary: str | None = None
    stage_participants: list[str] = field(default_factory=list)
    active_activity: str | None = None
    shared_content: str | None = None
    captions_active: bool = False
    translation_active: bool = False
    preferred_language: str = "fr"
    recent_events: list[str] = field(default_factory=list)
    recent_messages: list[str] = field(default_factory=list)
    tasks: list[str] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)
    omni_enabled: bool = True  # technical flag: OMNI intelligence enabled in Fusion
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class FusionIntentModel:
    """Structured Fusion intent — never a bare string."""

    kind: FusionIntentKind
    confidence: float = 0.0
    slots: dict[str, Any] = field(default_factory=dict)
    candidates: list[str] = field(default_factory=list)
    raw: str = ""
    agent: str = FusionAgentKind.INTENT.value


@dataclass
class FusionActionRequest:
    action: str
    fusion_id: str | None = None
    room_id: str | None = None
    actor: str | None = None
    actor_id: str | None = None
    target: str | None = None
    target_ids: list[str] = field(default_factory=list)
    parameters: dict[str, Any] = field(default_factory=dict)
    confirmation_state: str | None = None
    confirmation: bool | None = None
    request_id: str | None = None
    context: FusionSessionSnapshot | None = None


@dataclass
class FusionActionResultModel:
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
    request_id: str | None = None
    events: list[str] = field(default_factory=list)
    explanation: str | None = None
    retryable: bool = False
    result: dict[str, Any] = field(default_factory=dict)


@dataclass
class FusionActionProgress:
    plan_id: str
    step_index: int
    step_total: int
    step_id: str
    action: str
    label: str
    status: FusionExecutionStatus
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FusionActionHistoryEntry:
    request_id: str
    actor: str | None
    action: str
    target: str | None
    timestamp: str
    status: str
    result_message: str
    fusion_id: str | None = None
    user_id: str | None = None


@dataclass
class FusionPlanStepModel:
    step_id: str
    action: str
    agent: FusionAgentKind
    label: str
    participant: str | None = None
    room: str | None = None
    value: str | None = None
    depends_on: list[str] = field(default_factory=list)
    parallel_group: str | None = None
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class FusionPlanModel:
    plan_id: str
    state: FusionPlanState = FusionPlanState.READY
    steps: list[FusionPlanStepModel] = field(default_factory=list)
    require_confirmation: bool = False
    confirmation_prompt: str | None = None
    confirmation_step_id: str | None = None
    results: list[FusionActionResultModel] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)
    message: str = ""
    clarification: str | None = None
    intent: FusionIntentModel | None = None
    events: list[str] = field(default_factory=list)
    progress: list[dict[str, Any]] = field(default_factory=list)
    rollback_proposal: str | None = None
    last_room: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FusionPlanRequest:
    text: str
    user_id: str = "local"
    context: FusionSessionSnapshot | None = None
    last_room: str | None = None
    pending_plan_id: str | None = None
    confirm: bool | None = None
    pending_ambiguity_id: str | None = None
    selected_candidate: str | None = None
    execute: bool = False
    max_retries: int = 1
    surface: str = "fusion"  # home | chat | flow | fusion | me


@dataclass
class FusionOrchestrationResult:
    """Structured result for FUNET bridge."""

    status: FusionResultStatus
    message: str
    intent: FusionIntentModel | None = None
    context: FusionSessionSnapshot | None = None
    plan: FusionPlanModel | None = None
    clarification: str | None = None
    confirmation_prompt: str | None = None
    events: list[str] = field(default_factory=list)
    observation: dict[str, Any] = field(default_factory=dict)
    progress: list[dict[str, Any]] = field(default_factory=list)
    explanation: str | None = None
    recap: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FusionAutomationRule:
    automation_id: str
    trigger: str
    action: str
    parameters: dict[str, Any] = field(default_factory=dict)
    room_id: str | None = None
    session_only: bool = True
    lifecycle: FusionAutomationLifecycle = FusionAutomationLifecycle.ACTIVE
    requires_confirmation: bool = False
    created_by_role: str = "host"
    source_utterance: str | None = None
    trigger_type: str = FusionAutomationTriggerType.EVENT_TRIGGER.value
    fusion_id: str | None = None


@dataclass
class FusionAutomationCreateRequest:
    text: str
    user_id: str = "local"
    context: FusionSessionSnapshot | None = None
    session_only: bool = True


@dataclass
class FusionEventDispatchRequest:
    user_id: str = "local"
    event: str = ""
    fusion_id: str | None = None
    room_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class FusionEventDispatchResponse:
    triggered: list[FusionAutomationRule] = field(default_factory=list)
    actions: list[FusionActionRequest] = field(default_factory=list)
    message: str = ""


@dataclass
class FusionExplainRequest:
    text: str = ""
    action: str | None = None
    user_id: str = "local"
    context: FusionSessionSnapshot | None = None
    last_denial_reason: str | None = None


@dataclass
class FusionExplainResponse:
    explanation: str
    action: str | None = None
    code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
