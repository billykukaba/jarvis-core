"""Engine entry that reuses AgentTask and AgentOutput.

A call sees only the authorized context and the caller's memories. It does
not construct a second result contract and it does not enter the kernel cycle
unless the caller asks for a comparison.
"""

from __future__ import annotations

from typing import Any

from app.agent_ecosystem.runtime import AgentOutput, AgentTask
from app.anti_latency.registry import run_agent
from app.cognitive_super_core.contracts import AgentRequestContract
from app.engines.registry import run_engine

_UNAVAILABLE = frozenset(
    {
        "model_router",
        "llm_gateway",
        "multimodal",
        "voice",
        "vision",
        "avatar",
        "creative",
        "search",
        "social",
    }
)


class _RamPort:
    def __init__(self) -> None:
        self.data: dict[str, dict[str, Any]] = {}

    def remember(self, user_id: str, key: str, value: Any) -> None:
        self.data.setdefault(user_id, {})[key] = value

    def recall(self, user_id: str, key: str) -> Any | None:
        return self.data.get(user_id, {}).get(key)

    def all_memories(self, user_id: str) -> dict[str, Any]:
        return dict(self.data.get(user_id, {}))


def serve(
    task: AgentTask,
    *,
    contract: AgentRequestContract | None = None,
    memories: list[dict[str, Any]] | None = None,
    tasks: list[dict[str, Any]] | None = None,
    satisfied: list[str] | None = None,
    compare_kernel: bool = False,
) -> dict[str, Any]:
    user_id = _user_id(task)
    allow_sensitive = "SENSITIVE_EXECUTE" in task.permissions
    visible = _visible_memories(user_id, memories or [], allow_sensitive)
    context = _authorized_context(task, contract)
    schedule = _schedule(tasks or [])
    missing = [item for item in task.dependencies if item not in set(satisfied or [])]
    output = _guard(task, missing, schedule)
    if output is None:
        output = _call_engine(task, visible, allow_sensitive)
    output.recommendations.append(
        {
            "anti_latency": schedule,
            "applied_to_kernel": False,
        }
    )
    body = output.as_dict()
    body["result"]["authorized_context"] = context
    body["result"]["visible_memories"] = visible
    body["result"]["engine_called"] = body["result"].get("engine_called", True)
    report = {
        "output": body,
        "schedule": schedule,
        "external_execution": False,
        "disk_touched": False,
    }
    if compare_kernel:
        report["kernel"] = _kernel_probe(task.objective, user_id)
    return report


def _guard(
    task: AgentTask,
    missing: list[str],
    schedule: dict[str, Any],
) -> AgentOutput | None:
    if task.task_id and task.force_timeout:
        return _output(task, "FAILED", {"engine_called": False}, errors=["timeout"])
    if task.force_error:
        return _output(task, "FAILED", {"engine_called": False}, errors=["forced_error"])
    if not str(task.objective or "").strip():
        return _output(task, "FAILED", {"engine_called": False}, errors=["empty_objective"])
    if not task.permissions:
        return _output(task, "BLOCKED", {"engine_called": False, "authorized_action": False}, errors=["permission_denied"])
    if missing:
        return _output(
            task,
            "BLOCKED",
            {"engine_called": False, "waiting_on": missing, "authorized_action": False},
            errors=["dependency_pending"],
        )
    if schedule.get("status") == "BLOCKED":
        return _output(
            task,
            "BLOCKED",
            {"engine_called": False, "reason": schedule.get("reason"), "parallel_started": False},
            errors=["dependency_cycle"],
        )
    if task.sensitive and "SENSITIVE_EXECUTE" not in task.permissions:
        return _output(
            task,
            "BLOCKED",
            {"engine_called": False, "authorized_action": False, "executed": False},
            errors=["sensitive_permission_required"],
        )
    return None


def _call_engine(task: AgentTask, visible: list[str], allow_sensitive: bool) -> AgentOutput:
    engine_id = task.agent_id
    called = run_engine(
        engine_id,
        {
            "text": task.objective,
            "action": task.objective,
            "memories": visible,
            "constraints": list(task.constraints),
            "sensitive_execute": allow_sensitive,
        },
    )
    result = dict(called["result"])
    result["engine_called"] = True
    result["executed"] = False
    errors: list[Any] = []
    if engine_id in _UNAVAILABLE or called["status"] == "NOT_CONNECTED":
        errors.append("unavailable")
        result["available"] = False
    return _output(task, called["status"], result, errors=errors)


def _schedule(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    if not tasks:
        return {"status": "COMPLETED", "parallel_started": False, "threads_started": False}
    ordered = run_agent("al_parallel", "dependency_sorter", {"tasks": tasks})
    held = run_agent("al_parallel", "permission_before_parallel", {"tasks": tasks})
    return {
        "status": ordered["status"],
        "reason": ordered["result"].get("reason", ""),
        "order": ordered["result"].get("order", []),
        "serial_permission": held["result"].get("serial_permission", []),
        "parallel": held["result"].get("parallel", []),
        "parallel_started": False,
        "threads_started": False,
        "authorized_action": False,
    }


def _authorized_context(task: AgentTask, contract: AgentRequestContract | None) -> dict[str, Any]:
    allowed = list(contract.authorized_data) if contract is not None else ["utterance", "non_sensitive_memory"]
    context: dict[str, Any] = {}
    if "utterance" in allowed:
        context["utterance"] = task.objective
    if "user_id" in allowed:
        context["user_id"] = _user_id(task)
    return context


def _visible_memories(user_id: str, memories: list[dict[str, Any]], allow_sensitive: bool) -> list[str]:
    visible: list[str] = []
    for item in memories:
        if item.get("user_id") != user_id:
            continue
        if item.get("sensitive") is True and not allow_sensitive:
            continue
        content = item.get("content")
        if isinstance(content, str) and content.strip():
            visible.append(content.strip())
    return visible


def _user_id(task: AgentTask) -> str:
    value = task.context.get("user_id")
    return value.strip() if isinstance(value, str) else ""


def _output(
    task: AgentTask,
    status: str,
    result: dict[str, Any],
    *,
    errors: list[Any] | None = None,
) -> AgentOutput:
    return AgentOutput(
        task_id=task.task_id,
        mission_id=task.mission_id,
        agent_id=task.agent_id,
        status=status,
        result=result,
        confidence=0.0,
        evidence=[],
        artifacts=[],
        errors=list(errors or []),
        side_effects=[],
        recommendations=[],
        next_actions=[],
        state_history=[status],
        dependencies=list(task.dependencies),
    )


def _kernel_probe(objective: str, user_id: str) -> dict[str, Any]:
    from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput

    result = CognitiveSuperCore(_RamPort()).run_sync(
        CycleInput(utterance=objective, user_id=user_id or "engine-integration")
    )
    return {
        "status": result.get("status"),
        "authorized_action": result.get("authorized_action"),
        "errors": result.get("errors", []),
    }
