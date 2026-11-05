"""Shared values for the cognitive super-core.

Enum values match the literals already sent by callers. Data objects expose
only the fields those callers pass. AgentResultContract is imported and never
constructed; it has no observed fields.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4


class MemoryStatus(Enum):
    UNKNOWN = "UNKNOWN"
    POSSIBLE = "POSSIBLE"
    CONFIRMED = "CONFIRMED"
    OUTDATED = "OUTDATED"
    CONFLICTING = "CONFLICTING"


class EpistemicKind(Enum):
    FACT = "FACT"
    HYPOTHESIS = "HYPOTHESIS"
    OBSERVATION = "OBSERVATION"


class MissionState(Enum):
    CREATED = "CREATED"
    PLANNED = "PLANNED"
    RUNNING = "RUNNING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    WAITING = "WAITING"
    CANCELLED = "CANCELLED"


class PermissionLevel(Enum):
    READ = "READ"
    SUGGEST = "SUGGEST"
    PREPARE = "PREPARE"
    SENSITIVE_EXECUTE = "SENSITIVE_EXECUTE"


class EvaluationVerdict(Enum):
    FAIL = "FAIL"
    REVIEW = "REVIEW"
    WARN = "WARN"
    PASS = "PASS"


@dataclass
class AgentRequestContract:
    contract_id: str
    mission_id: str
    agent_id: str
    context: dict[str, Any]
    constraints: list[str]
    authorized_data: list[str]
    authorized_tools: list[str]
    budget: str
    priority: str
    deadline: str
    permissions: list[str]
    status: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "mission_id": self.mission_id,
            "agent_id": self.agent_id,
            "context": dict(self.context),
            "constraints": list(self.constraints),
            "authorized_data": list(self.authorized_data),
            "authorized_tools": list(self.authorized_tools),
            "budget": self.budget,
            "priority": self.priority,
            "deadline": self.deadline,
            "permissions": list(self.permissions),
            "status": self.status,
        }


class AgentResultContract:
    """Imported by the orchestration kernel. No caller constructs it."""


@dataclass
class TaskNode:
    task_id: str
    name: str
    status: str
    parallel_group: str = ""
    depends_on: list[str] = field(default_factory=list)
    timeout_ms: int | None = None
    retries: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "status": self.status,
            "parallel_group": self.parallel_group,
            "depends_on": list(self.depends_on),
            "timeout_ms": self.timeout_ms,
            "retries": self.retries,
        }


@dataclass
class TraceEvent:
    correlation_id: str
    mission_id: str
    component: str
    action: str
    status: str
    timestamp: str
    confidence: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "correlation_id": self.correlation_id,
            "mission_id": self.mission_id,
            "component": self.component,
            "action": self.action,
            "status": self.status,
            "timestamp": self.timestamp,
            "confidence": self.confidence,
        }


def clamp_confidence(value: float) -> float:
    number = float(value)
    if number < 0.0:
        return 0.0
    if number > 1.0:
        return 1.0
    return number


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
