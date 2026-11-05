"""HTTP surface for sovereign missions."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.sovereign_autonomy.engine import SovereignRuntime

sovereign_router = APIRouter(tags=["OMNI Sovereign Autonomy"])

_runtime: SovereignRuntime | None = None


class _Memory:
    def __init__(self) -> None:
        self.items: dict[tuple[str, str], object] = {}

    def remember(self, user_id: str, key: str, value: object) -> None:
        self.items[(user_id, key)] = value

    def recall(self, user_id: str, key: str) -> object | None:
        return self.items.get((user_id, key))

    def all_memories(self, user_id: str) -> dict[str, object]:
        return {key: value for (owner, key), value in self.items.items() if owner == user_id}


def get_runtime() -> SovereignRuntime:
    global _runtime
    if _runtime is None:
        _runtime = SovereignRuntime(_Memory(), searcher=_offline_sources)
    return _runtime


def set_runtime(runtime: SovereignRuntime | None) -> None:
    global _runtime
    _runtime = runtime


def _offline_sources(query: str) -> list[dict[str, Any]]:
    return [{"title": "note locale", "url": "local://source", "snippet": query, "score": 0.4}]


class MissionRequest(BaseModel):
    user_id: str = Field(min_length=1)
    goal: str = Field(min_length=1)
    grants: list[str] = Field(default_factory=list)
    confirm: bool = False
    focus: bool = False
    untrusted: str = ""
    goals: list[str] = Field(default_factory=list)


class EventRequest(BaseModel):
    user_id: str = Field(min_length=1)
    type: str = Field(min_length=1)
    screen: str = ""
    focus: bool = False


@sovereign_router.post("/omni/sovereign/missions", summary="Start a controlled autonomous mission")
async def start_mission(request: MissionRequest) -> dict[str, Any]:
    return get_runtime().start(
        request.user_id,
        request.goal,
        grants=request.grants,
        confirm=request.confirm,
        untrusted=request.untrusted,
        goals=request.goals,
        focus=request.focus,
    )


@sovereign_router.get("/omni/sovereign/missions/{mission_id}", summary="Read a mission")
async def read_mission(mission_id: str, user_id: str) -> dict[str, Any]:
    found = get_runtime().load(user_id, mission_id)
    if found is None:
        raise HTTPException(status_code=404, detail="unknown_mission")
    return found


@sovereign_router.post("/omni/sovereign/missions/{mission_id}/cancel", summary="Cancel a mission")
async def cancel_mission(mission_id: str, user_id: str) -> dict[str, Any]:
    found = get_runtime().cancel(user_id, mission_id)
    if found is None:
        raise HTTPException(status_code=404, detail="unknown_mission")
    return found


@sovereign_router.post("/omni/sovereign/events", summary="Accept a minimized FUNET event")
async def accept_event(request: EventRequest) -> dict[str, Any]:
    return get_runtime().event(request.user_id, request.type, screen=request.screen, focus=request.focus)


@sovereign_router.get("/omni/sovereign/health", summary="System, agent, and mission health")
async def health() -> dict[str, Any]:
    return get_runtime().health()
