"""FastAPI routes for the AGI Orchestrator.

Coordinates all Jarvis intelligence cores, agents, memory systems, reasoning
modules and autonomous engines into a unified AGI-like architecture.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.agi_orchestrator.agi_orchestrator_engine import normalize_orchestrator_id
from app.agi_orchestrator.schemas import (
    AGIOrchestratorEngineResponse,
    AGIOrchestratorRecord,
    AGIOrchestratorRecordResponse,
)
from app.services.engine_registry import agi_orchestrator

# Router exposed to FastAPI as agi_orchestrator_router in main.py.
agi_orchestrator_router = APIRouter(tags=["AGI Orchestrator"])


def parse_path_orchestrator_id(orchestrator_id: str) -> str:
    """Decode URL path orchestrator IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(orchestrator_id.replace("+", " "))


@agi_orchestrator_router.post(
    "/agi_orchestrator/{user_id}",
    response_model=AGIOrchestratorRecordResponse,
    summary="Create AGI orchestrator record",
    description=(
        "Create a new AGI orchestrator record for the specified user. "
        "Coordinates all Jarvis intelligence cores, agents, memory systems, "
        "reasoning modules and autonomous engines into a unified AGI-like "
        "architecture."
    ),
)
async def create_agi_orchestrator_record(
    user_id: str,
    request: AGIOrchestratorRecord,
) -> AGIOrchestratorRecordResponse:
    """Create and return an AGI orchestrator record."""
    if agi_orchestrator.orchestrator_id_exists(user_id, request.orchestrator_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="AGI orchestrator record already exists",
        )

    record = agi_orchestrator.create_record(user_id, request)
    return AGIOrchestratorRecordResponse.from_record(record)


@agi_orchestrator_router.get(
    "/agi_orchestrator/{user_id}",
    response_model=AGIOrchestratorEngineResponse,
    summary="Get all AGI orchestrator records",
    description=(
        "Return all AGI orchestrator records saved by the specified user. "
        "Coordinates all Jarvis intelligence cores, agents, memory systems, "
        "reasoning modules and autonomous engines into a unified AGI-like "
        "architecture."
    ),
)
async def get_agi_orchestrator_records(
    user_id: str,
) -> AGIOrchestratorEngineResponse:
    """Return all AGI orchestrator records for a user."""
    records = agi_orchestrator.get_records(user_id)
    return AGIOrchestratorEngineResponse(
        user_id=user_id,
        agi_orchestrator_records=[
            AGIOrchestratorRecordResponse.from_record(record) for record in records
        ],
    )


@agi_orchestrator_router.get(
    "/agi_orchestrator/{user_id}/{orchestrator_id}",
    response_model=AGIOrchestratorRecordResponse,
    summary="Get one AGI orchestrator record",
    description="Return one AGI orchestrator record identified by orchestrator ID.",
)
async def get_agi_orchestrator_record(
    user_id: str,
    orchestrator_id: str,
) -> AGIOrchestratorRecordResponse:
    """Return a single AGI orchestrator record by ID."""
    decoded_id = parse_path_orchestrator_id(orchestrator_id)
    record = agi_orchestrator.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI orchestrator record not found",
        )

    return AGIOrchestratorRecordResponse.from_record(record)


@agi_orchestrator_router.put(
    "/agi_orchestrator/{user_id}/{orchestrator_id}",
    response_model=AGIOrchestratorRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update AGI orchestrator record",
    description="Replace an existing AGI orchestrator record with updated data.",
)
async def update_agi_orchestrator_record(
    user_id: str,
    orchestrator_id: str,
    request: AGIOrchestratorRecord,
) -> AGIOrchestratorRecordResponse:
    """Update and return an AGI orchestrator record."""
    decoded_id = parse_path_orchestrator_id(orchestrator_id)

    if normalize_orchestrator_id(
        request.orchestrator_id,
    ) != normalize_orchestrator_id(decoded_id):
        if agi_orchestrator.orchestrator_id_exists(user_id, request.orchestrator_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="AGI orchestrator record already exists",
            )

    record = agi_orchestrator.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI orchestrator record not found",
        )

    return AGIOrchestratorRecordResponse.from_record(record)


@agi_orchestrator_router.delete(
    "/agi_orchestrator/{user_id}/{orchestrator_id}",
    response_model=AGIOrchestratorRecordResponse,
    summary="Delete AGI orchestrator record",
    description="Delete an AGI orchestrator record and return the removed record.",
)
async def delete_agi_orchestrator_record(
    user_id: str,
    orchestrator_id: str,
) -> AGIOrchestratorRecordResponse:
    """Delete an AGI orchestrator record and return the deleted item."""
    decoded_id = parse_path_orchestrator_id(orchestrator_id)
    record = agi_orchestrator.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI orchestrator record not found",
        )

    return AGIOrchestratorRecordResponse.from_record(record)
