"""Creative API. Routes follow the OMNI creative job contract."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from app.creative_intelligence.capabilities import creative_capability_specs
from app.creative_intelligence.engine import CreativeStudio
from app.creative_intelligence.schemas import JobRequest, ProjectRequest, RevisionRequest

creative_router = APIRouter(tags=["OMNI Creative Intelligence"])

_studio: CreativeStudio | None = None


def get_studio() -> CreativeStudio:
    global _studio
    if _studio is None:
        _studio = CreativeStudio()
    return _studio


def set_studio(studio: CreativeStudio | None) -> None:
    global _studio
    _studio = studio


def _missing(exc: KeyError) -> HTTPException:
    return HTTPException(status_code=404, detail="not_found")


@creative_router.get("/omni/creative/capabilities", summary="Creative capabilities")
async def capabilities() -> dict[str, Any]:
    return {
        "capabilities": [
            {"id": item[0], "name": item[1], "provider": item[2], "model_installed": False}
            for item in creative_capability_specs()
        ]
    }


@creative_router.post("/omni/creative/projects", summary="Create a creative project")
async def create_project(request: ProjectRequest) -> dict[str, Any]:
    return get_studio().create_project(
        user_id=request.user_id,
        brief=request.brief,
        characters=request.characters,
        bpm=request.bpm,
        device=request.device,
    )


@creative_router.get("/omni/creative/projects/{project_id}", summary="Read a creative project")
async def read_project(project_id: str) -> dict[str, Any]:
    found = get_studio().get_project(project_id)
    if found is None:
        raise HTTPException(status_code=404, detail="unknown_project")
    return found


@creative_router.post("/omni/creative/projects/{project_id}/revise", summary="Revise one part of a project")
async def revise_project(project_id: str, request: RevisionRequest) -> dict[str, Any]:
    try:
        return get_studio().revise(project_id, request.command, request.shot_id)
    except KeyError as exc:
        raise _missing(exc) from exc


@creative_router.post("/omni/creative/jobs", summary="Queue a generation job")
async def create_job(request: JobRequest) -> dict[str, Any]:
    try:
        return get_studio().enqueue(request.project_id, auto_run=request.auto_run)
    except KeyError as exc:
        raise _missing(exc) from exc


@creative_router.get("/omni/creative/jobs/{job_id}", summary="Job status")
async def read_job(job_id: str) -> dict[str, Any]:
    job = get_studio().jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="unknown_job")
    return {key: value for key, value in job.items() if not key.startswith("_")}


@creative_router.post("/omni/creative/jobs/{job_id}/cancel", summary="Cancel a queued job")
async def cancel_job(job_id: str) -> dict[str, Any]:
    try:
        return get_studio().cancel(job_id)
    except KeyError as exc:
        raise _missing(exc) from exc


@creative_router.post("/omni/creative/jobs/{job_id}/retry", summary="Retry a job")
async def retry_job(job_id: str) -> dict[str, Any]:
    try:
        return get_studio().retry(job_id)
    except KeyError as exc:
        raise _missing(exc) from exc


@creative_router.post("/omni/creative/jobs/{job_id}/pause", summary="Pause a queued job")
async def pause_job(job_id: str) -> dict[str, Any]:
    try:
        return get_studio().pause(job_id)
    except KeyError as exc:
        raise _missing(exc) from exc


@creative_router.post("/omni/creative/jobs/{job_id}/resume", summary="Resume a paused job")
async def resume_job(job_id: str) -> dict[str, Any]:
    try:
        return get_studio().resume(job_id)
    except KeyError as exc:
        raise _missing(exc) from exc
