"""Internal specialist protocol — Agent ↔ Orchestrator only (no agent mesh).

Étape 19: one JARVIS, many specialized capabilities.
No free agent-to-agent chatter — all traffic via Unified Orchestrator.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AgentId(str, Enum):
    UNDERSTANDING = "understanding"
    INTENT = "intent"
    MEMORY = "memory"
    CONVERSATION = "conversation"
    VOICE = "voice"
    VISION = "vision"
    ACTION = "action"
    DECISION = "decision"
    PREDICTION = "prediction"
    SAFETY = "safety"
    GOAL = "goal"
    CREATOR = "creator"
    FUSION = "fusion"
    SOCIAL = "social"
    MULTILINGUAL = "multilingual"
    CORRECTION = "correction"
    # Future optional LLM — interface only, not wired to paid models
    REASONING_LLM = "reasoning_llm"


class AgentLifecycle(str, Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    DONE = "done"
    ERROR = "error"
    UNAVAILABLE = "unavailable"


class AgentStatus(str, Enum):
    OK = "ok"
    PARTIAL = "partial"
    FAILED = "failed"
    SKIPPED = "skipped"
    NEEDS_CLARIFY = "needs_clarify"
    BLOCKED = "blocked"


@dataclass
class SharedContext:
    """Minimal shared context — only what specialists need."""

    user_id: str
    session_id: str
    request_id: str
    text: str = ""
    source: str = "funet"
    funet: dict[str, Any] = field(default_factory=dict)
    intent_hint: str | None = None
    goal_hint: str | None = None
    permissions: dict[str, Any] = field(default_factory=dict)
    prior_results: dict[str, Any] = field(default_factory=dict)
    flags: dict[str, Any] = field(default_factory=dict)

    def slice_for(self, agent: AgentId) -> dict[str, Any]:
        """Return a reduced context dict for one agent (anti-bloat)."""
        base = {
            "userId": self.user_id,
            "sessionId": self.session_id,
            "requestId": self.request_id,
            "text": self.text,
            "source": self.source,
            "current_screen": self.funet.get("current_screen")
            or self.funet.get("screen"),
            "last_action": self.funet.get("last_action")
            or self.funet.get("lastAction"),
        }
        if agent in {
            AgentId.MEMORY,
            AgentId.UNDERSTANDING,
            AgentId.INTENT,
            AgentId.ACTION,
            AgentId.CONVERSATION,
        }:
            base["funet"] = {
                k: self.funet.get(k)
                for k in (
                    "current_screen",
                    "screen",
                    "last_action",
                    "lastAction",
                    "history",
                )
                if k in self.funet
            }
        if agent == AgentId.SAFETY:
            base["permissions"] = dict(self.permissions)
        if agent in {AgentId.DECISION, AgentId.PREDICTION, AgentId.GOAL}:
            base["prior"] = {
                k: self.prior_results.get(k)
                for k in ("intent", "understanding", "memory")
                if k in self.prior_results
            }
        if agent == AgentId.VISION:
            base["media"] = self.funet.get("media") or self.flags.get("media")
        return base


@dataclass
class AgentTask:
    request_id: str
    session_id: str
    agent: AgentId
    action: str
    context: dict[str, Any] = field(default_factory=dict)
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    request_id: str
    session_id: str
    agent: AgentId
    action: str
    status: AgentStatus
    result: dict[str, Any] = field(default_factory=dict)
    confidence: float | None = None
    errors: list[str] = field(default_factory=list)
    duration_ms: int = 0
    lifecycle: AgentLifecycle = AgentLifecycle.DONE

    def to_dict(self) -> dict[str, Any]:
        return {
            "requestId": self.request_id,
            "sessionId": self.session_id,
            "agent": self.agent.value,
            "action": self.action,
            "status": self.status.value,
            "result": self.result,
            "confidence": self.confidence,
            "errors": self.errors,
            "durationMs": self.duration_ms,
            "lifecycle": self.lifecycle.value,
        }


def new_ids(session_id: str | None = None) -> tuple[str, str]:
    rid = f"req_{uuid.uuid4().hex[:12]}"
    sid = session_id or f"sess_{uuid.uuid4().hex[:10]}"
    return rid, sid


def timed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


# Abstract future LLM / provider slot — not implemented, not paid.
class ReasoningProvider:
    """Optional future conversational/reasoning backend (Phase C).

    Implementations must never bypass Trust & Safety or permissions.
    """

    def available(self) -> bool:
        return False

    def reason(self, *, prompt: str, context: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError("No LLM wired in Étape 19")
