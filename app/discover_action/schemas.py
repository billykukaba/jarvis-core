"""Contracts for Discover product intelligence (OMNI Core).

Stdlib dataclasses. Reuses ContentPreview / Recommendation / Memory / Context
via adapters — not duplicated engines.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class DiscoverAgentKind(str, Enum):
    ORCHESTRATOR = "discover_orchestrator"
    INTENT = "discover_intent"
    CONTEXT = "discover_context"
    TREND = "discover_trend"
    TREND_ANALYSIS = "discover_trend_analysis"
    RANKING = "discover_ranking"
    SEARCH = "discover_search"
    CONTENT = "discover_content"
    CONTENT_INSIGHT = "discover_content_insight"
    RECOMMENDATION = "discover_recommendation"
    CATEGORY = "discover_category"
    PREFERENCE = "discover_preference"
    FEEDBACK = "discover_feedback"
    SAFETY_QUALITY = "discover_safety_quality"
    MEMORY_SUMMARY = "discover_memory_summary"


class DiscoverIntentKind(str, Enum):
    OPEN_TRENDS = "OPEN_TRENDS"
    OPEN_RANKINGS = "OPEN_RANKINGS"
    OPEN_DISCOVER_SETTINGS = "OPEN_DISCOVER_SETTINGS"
    SEARCH_DISCOVER = "SEARCH_DISCOVER"
    OPEN_CONTENT = "OPEN_CONTENT"
    FILTER_CONTENT = "FILTER_CONTENT"
    FOLLOW_TOPIC = "FOLLOW_TOPIC"
    UNFOLLOW_TOPIC = "UNFOLLOW_TOPIC"
    REQUEST_TREND_ANALYSIS = "REQUEST_TREND_ANALYSIS"
    REQUEST_CONTENT_INSIGHT = "REQUEST_CONTENT_INSIGHT"
    REQUEST_RECOMMENDATION = "REQUEST_RECOMMENDATION"
    EXPLAIN_RECOMMENDATION = "EXPLAIN_RECOMMENDATION"
    CHANGE_DISCOVER_PREFERENCE = "CHANGE_DISCOVER_PREFERENCE"
    REQUEST_SUMMARY = "REQUEST_SUMMARY"
    REMEMBER = "REMEMBER"
    GIVE_FEEDBACK = "GIVE_FEEDBACK"
    SCHEDULE_AUTOMATION = "SCHEDULE_AUTOMATION"
    REPORT_CONTENT = "REPORT_CONTENT"
    MULTI_STEP = "MULTI_STEP"
    CONFIRM = "CONFIRM"
    CANCEL = "CANCEL"
    FOLLOW_UP = "FOLLOW_UP"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"


class DiscoverSection(str, Enum):
    TRENDS = "trends"
    RANKINGS = "rankings"
    SETTINGS = "settings"
    CONTENT = "content"


class DiscoverResultStatus(str, Enum):
    SUCCESS = "SUCCESS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"
    AMBIGUOUS = "AMBIGUOUS"
    DENIED = "DENIED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    READY = "READY"
    UNKNOWN = "UNKNOWN"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class DiscoverDataAvailability(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNKNOWN = "UNKNOWN"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class DiscoverPlanState(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    WAITING_FOR_CONFIRMATION = "waiting_for_confirmation"
    RUNNING = "running"
    PARTIAL = "partial"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class DiscoverExecutionStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"
    AMBIGUOUS = "AMBIGUOUS"
    DENIED = "DENIED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class DiscoverEventKind(str, Enum):
    DISCOVER_OPENED = "discover_opened"
    TREND_OPENED = "trend_opened"
    TREND_SELECTED = "trend_selected"
    TREND_CHANGED = "TrendChanged"
    RANKING_OPENED = "ranking_opened"
    CONTENT_OPENED = "content_opened"
    CONTENT_INSIGHT_REQUESTED = "content_insight_requested"
    CONTENT_INSIGHT_READY = "ContentInsightReady"
    RECOMMENDATION_REQUESTED = "recommendation_requested"
    RECOMMENDATION_UPDATED = "RecommendationUpdated"
    SEARCH_PERFORMED = "search_performed"
    DISCOVER_SEARCH_COMPLETED = "DiscoverSearchCompleted"
    PREFERENCE_CHANGED = "preference_changed"
    DISCOVER_PREFERENCE_CHANGED = "DiscoverPreferenceChanged"
    FEEDBACK_RECEIVED = "feedback_received"
    CATEGORY_CHANGED = "CategoryChanged"
    SUMMARY_READY = "SummaryReady"
    PERMISSION_DENIED = "PermissionDenied"
    AUTOMATION_SCHEDULED = "AutomationScheduled"
    DISCOVER_ACTION_COMPLETED = "discover_action_completed"
    DISCOVER_ACTION_FAILED = "discover_action_failed"


@dataclass
class DiscoverSessionSnapshot:
    """Discover surface context — not a second Memory store."""

    surface: str = "discover"
    section: str = DiscoverSection.TRENDS.value
    user_id: str = "local"
    content_id: str | None = None
    publication_id: str | None = None
    author_id: str | None = None
    trend_id: str | None = None
    topic_title: str | None = None
    category: str | None = None
    filters: list[str] = field(default_factory=list)
    search_query: str | None = None
    active_author: str | None = None
    active_ranking: str | None = None
    ranking_period: str | None = None
    language: str = "FR"
    caption: str = ""
    content_type: str = "publication"
    preferences: dict[str, Any] = field(default_factory=dict)
    allowed_categories: list[str] = field(default_factory=list)
    blocked_categories: list[str] = field(default_factory=list)
    recent_topics: list[str] = field(default_factory=list)
    conversation_context_id: str | None = None
    omni_enabled: bool = True  # technical flag: OMNI intelligence enabled
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DiscoverIntentModel:
    kind: DiscoverIntentKind
    confidence: float = 0.0
    slots: dict[str, Any] = field(default_factory=dict)
    candidates: list[str] = field(default_factory=list)
    raw: str = ""
    agent: str = DiscoverAgentKind.INTENT.value


@dataclass
class DiscoverPlanStepModel:
    step_id: str
    action: str
    agent: DiscoverAgentKind
    label: str
    target: str | None = None
    value: str | None = None
    parameters: dict[str, Any] = field(default_factory=dict)
    depends_on: list[str] = field(default_factory=list)
    parallel_group: str | None = None
    status: str = DiscoverExecutionStatus.PENDING.value
    error: str | None = None


@dataclass
class DiscoverAgentResult:
    success: bool
    action: str
    message: str
    agent: str | None = None
    code: str | None = None
    status: str | None = None
    availability: str = DiscoverDataAvailability.AVAILABLE.value
    measured_facts: list[str] = field(default_factory=list)
    interpretations: list[str] = field(default_factory=list)
    uncertainty: list[str] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    result: dict[str, Any] = field(default_factory=dict)
    needs_clarification: bool = False
    needs_confirmation: bool = False
    permission_denied: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DiscoverPlanModel:
    plan_id: str
    state: DiscoverPlanState = DiscoverPlanState.READY
    steps: list[DiscoverPlanStepModel] = field(default_factory=list)
    require_confirmation: bool = False
    confirmation_prompt: str | None = None
    results: list[DiscoverAgentResult] = field(default_factory=list)
    message: str = ""
    clarification: str | None = None
    intent: DiscoverIntentModel | None = None
    events: list[str] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DiscoverPlanRequest:
    text: str
    user_id: str = "local"
    context: DiscoverSessionSnapshot | None = None
    pending_plan_id: str | None = None
    confirm: bool | None = None
    pending_ambiguity_id: str | None = None
    selected_candidate: str | None = None
    execute: bool = False
    surface: str = "discover"


DiscoverIntentRequest = DiscoverPlanRequest


@dataclass
class DiscoverError:
    code: str
    message: str
    retryable: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DiscoverOrchestrationResult:
    status: DiscoverResultStatus
    message: str
    intent: DiscoverIntentModel | None = None
    context: DiscoverSessionSnapshot | None = None
    plan: DiscoverPlanModel | None = None
    clarification: str | None = None
    confirmation_prompt: str | None = None
    events: list[str] = field(default_factory=list)
    observation: dict[str, Any] = field(default_factory=dict)
    error: DiscoverError | None = None
    progress: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DiscoverEventDispatchRequest:
    user_id: str = "local"
    event: str = ""
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class DiscoverEventDispatchResponse:
    acknowledged: bool = True
    event: str = ""
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
