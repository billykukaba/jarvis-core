"""Shared task lifecycle for OMNI agents.

Agents decide their own results. This module records the outcome, blocks
forbidden tools and missing permissions, and does not execute an action
when a task is only approved or cancelled.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import uuid4


class AgentState(Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"


def _task_id() -> str:
    return f"task_{uuid4().hex}"


def _default_permissions() -> list[str]:
    return ["READ", "SUGGEST", "PREPARE"]


@dataclass
class AgentTask:
    agent_id: str
    objective: str
    task_id: str = field(default_factory=_task_id)
    mission_id: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    constraints: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=_default_permissions)
    available_tools: list[str] = field(default_factory=list)
    available_memory: list[dict[str, Any]] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    deadline: str = ""
    priority: str = "normal"
    timeout_ms: int = 30000
    sensitive: bool = False
    force_error: bool = False
    force_timeout: bool = False


@dataclass
class ToolPolicy:
    allowed: list[str] = field(default_factory=list)
    optional: list[str] = field(default_factory=list)
    forbidden: list[str] = field(default_factory=list)

    def permits(self, name: str) -> bool:
        if name in self.forbidden:
            return False
        return name in self.allowed or name in self.optional


@dataclass
class AgentOutput:
    task_id: str
    mission_id: str
    agent_id: str
    status: str
    result: dict[str, Any]
    confidence: float
    evidence: list[Any]
    artifacts: list[Any]
    errors: list[Any]
    side_effects: list[Any]
    recommendations: list[Any]
    next_actions: list[Any]
    state_history: list[str]
    dependencies: list[str] = field(default_factory=list)
    absolute_certainty: bool = False
    system_identity: str = "OMNI"

    def as_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "mission_id": self.mission_id,
            "agent_id": self.agent_id,
            "status": self.status,
            "result": self.result,
            "confidence": self.confidence,
            "evidence": list(self.evidence),
            "artifacts": list(self.artifacts),
            "errors": list(self.errors),
            "side_effects": list(self.side_effects),
            "recommendations": list(self.recommendations),
            "next_actions": list(self.next_actions),
            "state_history": list(self.state_history),
            "dependencies": list(self.dependencies),
            "absolute_certainty": False,
            "system_identity": "OMNI",
        }


class SpecializedAgent:
    agent_id = ""
    name = ""
    category = ""

    def __init__(self) -> None:
        self.tools = ToolPolicy()

    def permission_block(self, task: AgentTask) -> str:
        if not task.permissions:
            return "permission_denied"
        return ""

    def descriptor(self) -> dict[str, Any]:
        tools = self.tools
        body = {
            "agent_id": self.agent_id,
            "name": self.name,
            "version": "1",
            "system_identity": "OMNI",
            "tools_allowed": list(tools.allowed),
            "tools_forbidden": list(tools.forbidden),
        }
        if self.category:
            body["category"] = self.category
        return body

    def handle(self, task: AgentTask) -> dict[str, Any]:
        return {
            "result": {"reason": "not_implemented", "authorized": False},
            "confidence": 0.0,
            "evidence": [],
            "errors": ["not_implemented"],
            "side_effects": [],
        }


class AgentRuntime:
    def __init__(self) -> None:
        self._tasks: dict[str, AgentOutput] = {}
        self._cancelled: set[str] = set()
        self._agent_states: dict[str, str] = {}

    def agent_state(self, agent_id: str) -> str:
        return self._agent_states.get(agent_id, AgentState.IDLE.value)

    def status(self, task_id: str) -> AgentOutput | None:
        return self._tasks.get(task_id)

    def cancel(self, task_id: str) -> dict[str, Any]:
        self._cancelled.add(task_id)
        if task_id not in self._tasks:
            return {
                "task_id": task_id,
                "status": AgentState.CANCELLED.value,
                "pending": True,
                "executed": False,
            }
        return {
            "task_id": task_id,
            "status": AgentState.CANCELLED.value,
            "pending": False,
            "executed": False,
        }

    def approve(self, task_id: str) -> dict[str, Any]:
        return {"task_id": task_id, "approved": True, "executed": False}

    def run(self, agent: SpecializedAgent, task: AgentTask) -> AgentOutput:
        if task.task_id in self._cancelled:
            return self._finish(
                agent,
                task,
                AgentState.CANCELLED,
                result={"authorized": False},
                side_effects=["cancelled"],
                history=[AgentState.CANCELLED.value],
            )
        if task.force_timeout:
            return self._finish(
                agent,
                task,
                AgentState.FAILED,
                errors=["timeout"],
                history=[AgentState.FAILED.value],
            )
        if task.force_error:
            return self._finish(
                agent,
                task,
                AgentState.FAILED,
                errors=["forced_error"],
                history=[AgentState.FAILED.value],
            )
        if not str(task.objective or "").strip():
            return self._finish(
                agent,
                task,
                AgentState.FAILED,
                errors=["empty_objective"],
                history=[AgentState.FAILED.value],
            )
        reason = agent.permission_block(task)
        if reason:
            return self._finish(
                agent,
                task,
                AgentState.BLOCKED,
                result={"reason": reason, "authorized": False},
                history=[AgentState.BLOCKED.value],
            )
        denied = [name for name in task.available_tools if not agent.tools.permits(name)]
        if denied:
            return self._finish(
                agent,
                task,
                AgentState.BLOCKED,
                result={"reason": "tool_forbidden", "authorized": False, "tools": denied},
                errors=["tool_forbidden"],
                history=[AgentState.BLOCKED.value],
            )
        payload = agent.handle(task)
        if not isinstance(payload, dict):
            payload = {}
        return self._finish(
            agent,
            task,
            AgentState.COMPLETED,
            result=dict(payload.get("result") or {}),
            confidence=float(payload.get("confidence") or 0.0),
            evidence=list(payload.get("evidence") or []),
            artifacts=list(payload.get("artifacts") or []),
            errors=list(payload.get("errors") or []),
            side_effects=list(payload.get("side_effects") or []),
            recommendations=list(payload.get("recommendations") or []),
            next_actions=list(payload.get("next_actions") or []),
            history=[AgentState.RUNNING.value, AgentState.COMPLETED.value],
        )

    def _finish(
        self,
        agent: SpecializedAgent,
        task: AgentTask,
        state: AgentState,
        *,
        result: dict[str, Any] | None = None,
        confidence: float = 0.0,
        evidence: list[Any] | None = None,
        artifacts: list[Any] | None = None,
        errors: list[Any] | None = None,
        side_effects: list[Any] | None = None,
        recommendations: list[Any] | None = None,
        next_actions: list[Any] | None = None,
        history: list[str] | None = None,
    ) -> AgentOutput:
        output = AgentOutput(
            task_id=task.task_id,
            mission_id=task.mission_id,
            agent_id=task.agent_id,
            status=state.value,
            result=result or {},
            confidence=confidence,
            evidence=evidence or [],
            artifacts=artifacts or [],
            errors=errors or [],
            side_effects=side_effects or [],
            recommendations=recommendations or [],
            next_actions=next_actions or [],
            state_history=list(history or [state.value]),
            dependencies=list(task.dependencies),
        )
        self._tasks[task.task_id] = output
        if state != AgentState.CANCELLED or task.agent_id:
            self._agent_states[agent.agent_id] = state.value
        return output
