"""HTTP API for OMNI human perception."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from app.human_perception.contracts import ConsentState
from app.human_perception.engine import HumanPerceptionEngine, service_view
from app.human_perception.schemas import ConsentRequest, PerceptionRequest, ServiceRequest

human_perception_router = APIRouter(tags=["OMNI Human Perception"])

_engine: HumanPerceptionEngine | None = None


def get_engine() -> HumanPerceptionEngine:
    global _engine
    if _engine is None:
        _engine = HumanPerceptionEngine()
    return _engine


def set_engine(engine: HumanPerceptionEngine | None) -> None:
    global _engine
    _engine = engine


def _service(name: str, request: ServiceRequest) -> dict[str, Any]:
    return service_view(get_engine(), name, request.user_id, request.payload)


@human_perception_router.post("/human_perception/consent", summary="Set a perception consent")
async def set_consent(request: ConsentRequest) -> dict[str, Any]:
    try:
        ConsentState(request.state)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="invalid_consent_state") from exc
    return get_engine().set_consent(
        request.user_id,
        request.channel,
        request.state,
        expires_at=request.expires_at,
    )


@human_perception_router.post("/human_perception/perceive", summary="Run one perception loop")
async def perceive(request: PerceptionRequest) -> dict[str, Any]:
    return get_engine().perceive(request.user_id, request.model_dump())


@human_perception_router.get("/human_perception/state/{user_id}", summary="Read retained derived state")
async def read_state(user_id: str) -> dict[str, Any]:
    found = get_engine().state.get(user_id)
    if found is None:
        return {"user_id": user_id, "retained": False, "state": None}
    return {"user_id": user_id, "retained": True, "state": found}


@human_perception_router.delete("/human_perception/state/{user_id}", summary="Forget derived user state")
async def forget_state(user_id: str) -> dict[str, Any]:
    return get_engine().state.forget(user_id)


@human_perception_router.get("/human_perception/events", summary="Recent multimodal events without raw media")
async def list_events() -> dict[str, Any]:
    return {"events": list(get_engine().bus.events)}


def _route(name: str, path: str, summary: str):
    async def endpoint(request: ServiceRequest) -> dict[str, Any]:
        return _service(name, request)

    endpoint.__name__ = f"human_{name}"
    human_perception_router.post(path, summary=summary)(endpoint)


_route("vision", "/human_perception/vision", "Analyze supplied visual observations")
_route("screen", "/human_perception/screen", "Describe an authorized screen")
_route("speech", "/human_perception/speech", "Speech pipeline via OMNI LISTENER")
_route("stream", "/human_perception/voice/stream", "Streaming voice turn")
_route("speaker", "/human_perception/speaker", "Speaker profile with consent")
_route("vitals", "/human_perception/vitals", "Vital signal estimates")
_route("writing", "/human_perception/writing", "Writing copilot")
_route("calm", "/human_perception/calm", "Calm preparation")
_route("performance", "/human_perception/performance", "Performance mode")
_route("rehearsal", "/human_perception/rehearsal", "Rehearsal simulation")
_route("focus", "/human_perception/focus", "Focus shield policy")
