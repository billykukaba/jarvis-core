"""HTTP API for the OMNI agent ecosystem."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agent_ecosystem.orchestrator import AgentOrchestrator, duckduckgo_search
from app.agent_ecosystem.runtime import AgentTask

agent_ecosystem_router = APIRouter(tags=["OMNI Agent Ecosystem"])

_orchestrator: AgentOrchestrator | None = None


def get_orchestrator() -> AgentOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator(duckduckgo_search)
    return _orchestrator


def set_orchestrator(orchestrator: AgentOrchestrator | None) -> None:
    global _orchestrator
    _orchestrator = orchestrator


class TaskRequest(BaseModel):
    agent_id: str = Field(min_length=1)
    objective: str = Field(min_length=1)
    mission_id: str = ""
    context: dict[str, Any] = Field(default_factory=dict)
    constraints: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=lambda: ["READ", "SUGGEST", "PREPARE"])
    available_tools: list[str] = Field(default_factory=list)
    available_memory: list[dict[str, Any]] = Field(default_factory=list)
    deadline: str = ""
    priority: str = "normal"
    timeout_ms: int = 30000
    sensitive: bool = False
    force_timeout: bool = False


class ScenarioRequest(BaseModel):
    mission_id: str = "scenario"
    statements: list[dict[str, Any]] = Field(default_factory=list)
    numbers: list[float] = Field(default_factory=list)
    queries: list[str] = Field(default_factory=list)


@agent_ecosystem_router.get("/agent_ecosystem/agents", summary="Discover OMNI agents")
async def list_agents() -> dict[str, Any]:
    return {"agents": get_orchestrator().catalog()}


@agent_ecosystem_router.get("/agent_ecosystem/agents/{agent_id}", summary="Agent status")
async def agent_status(agent_id: str) -> dict[str, Any]:
    agent = get_orchestrator().get(agent_id)
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="unknown_agent")
    descriptor = agent.descriptor()
    descriptor["state"] = get_orchestrator().runtime.agent_state(agent_id)
    return descriptor


@agent_ecosystem_router.post("/agent_ecosystem/tasks", summary="Create and run an agent task")
async def create_task(request: TaskRequest) -> dict[str, Any]:
    task = AgentTask(
        agent_id=request.agent_id,
        objective=request.objective,
        mission_id=request.mission_id,
        context=request.context,
        constraints=request.constraints,
        permissions=request.permissions,
        available_tools=request.available_tools,
        available_memory=request.available_memory,
        deadline=request.deadline,
        priority=request.priority,
        timeout_ms=request.timeout_ms,
        sensitive=request.sensitive,
        force_timeout=request.force_timeout,
    )
    if request.context.get("queries"):
        task.context["queries"] = request.context["queries"]
    return get_orchestrator().submit(task).as_dict()


@agent_ecosystem_router.get("/agent_ecosystem/tasks/{task_id}", summary="Retrieve a task result")
async def task_status(task_id: str) -> dict[str, Any]:
    found = get_orchestrator().runtime.status(task_id)
    if found is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="unknown_task")
    return found.as_dict()


@agent_ecosystem_router.post("/agent_ecosystem/tasks/{task_id}/cancel", summary="Cancel a task")
async def cancel_task(task_id: str) -> dict[str, Any]:
    return get_orchestrator().runtime.cancel(task_id)


@agent_ecosystem_router.post(
    "/agent_ecosystem/tasks/{task_id}/approve",
    summary="Record approval without executing a new action",
)
async def approve_task(task_id: str) -> dict[str, Any]:
    return get_orchestrator().runtime.approve(task_id)


@agent_ecosystem_router.post(
    "/agent_ecosystem/scenarios/{scenario_id}",
    summary="Run a supervised multi-agent scenario",
)
async def run_scenario(scenario_id: str, request: ScenarioRequest) -> dict[str, Any]:
    result = get_orchestrator().scenario(
        scenario_id,
        {
            "mission_id": request.mission_id,
            "statements": request.statements,
            "numbers": request.numbers,
            "queries": request.queries,
        },
    )
    if result.get("error") == "unknown_scenario":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="unknown_scenario")
    return result
