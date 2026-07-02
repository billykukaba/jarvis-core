"""FastAPI routes for the Jarvis AGI Core.

Central AGI intelligence responsible for coordinating reasoning, memory,
planning, learning, decision making and autonomous behavior inside Jarvis.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_agi_core.jarvis_agi_core_engine import normalize_agi_core_id
from app.jarvis_agi_core.schemas import (
    JarvisAGICoreEngineResponse,
    JarvisAGICoreRecord,
    JarvisAGICoreRecordResponse,
)
from app.services.engine_registry import jarvis_agi_core

router = APIRouter(tags=["Jarvis AGI Core"])


def parse_path_agi_core_id(agi_core_id: str) -> str:
    """Decode URL path AGI core IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(agi_core_id.replace("+", " "))


@router.post(
    "/jarvis_agi_core/{user_id}",
    response_model=JarvisAGICoreRecordResponse,
    summary="Create Jarvis AGI core record",
    description=(
        "Create a new Jarvis AGI core record for the specified user. "
        "Central AGI intelligence responsible for coordinating reasoning, "
        "memory, planning, learning, decision making and autonomous behavior "
        "inside Jarvis."
    ),
)
async def create_jarvis_agi_core_record(
    user_id: str,
    request: JarvisAGICoreRecord,
) -> JarvisAGICoreRecordResponse:
    """Create and return a Jarvis AGI core record."""
    if jarvis_agi_core.agi_core_id_exists(user_id, request.agi_core_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="AGI core already exists",
        )

    record = jarvis_agi_core.create_record(user_id, request)
    return JarvisAGICoreRecordResponse.from_record(record)


@router.get(
    "/jarvis_agi_core/{user_id}",
    response_model=JarvisAGICoreEngineResponse,
    summary="Get all Jarvis AGI core records",
    description=(
        "Return all Jarvis AGI core records saved by the specified user. "
        "Central AGI intelligence responsible for coordinating reasoning, "
        "memory, planning, learning, decision making and autonomous behavior "
        "inside Jarvis."
    ),
)
async def get_jarvis_agi_core_records(
    user_id: str,
) -> JarvisAGICoreEngineResponse:
    """Return all Jarvis AGI core records for a user."""
    records = jarvis_agi_core.get_records(user_id)
    return JarvisAGICoreEngineResponse(
        user_id=user_id,
        agi_core_records=[
            JarvisAGICoreRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_agi_core/{user_id}/{agi_core_id}",
    response_model=JarvisAGICoreRecordResponse,
    summary="Get one Jarvis AGI core record",
    description="Return one Jarvis AGI core record identified by AGI core ID.",
)
async def get_jarvis_agi_core_record(
    user_id: str,
    agi_core_id: str,
) -> JarvisAGICoreRecordResponse:
    """Return a single Jarvis AGI core record by ID."""
    decoded_id = parse_path_agi_core_id(agi_core_id)
    record = jarvis_agi_core.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI core not found",
        )

    return JarvisAGICoreRecordResponse.from_record(record)


@router.put(
    "/jarvis_agi_core/{user_id}/{agi_core_id}",
    response_model=JarvisAGICoreRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update Jarvis AGI core record",
    description="Replace an existing Jarvis AGI core record with updated data.",
)
async def update_jarvis_agi_core_record(
    user_id: str,
    agi_core_id: str,
    request: JarvisAGICoreRecord,
) -> JarvisAGICoreRecordResponse:
    """Update and return a Jarvis AGI core record."""
    decoded_id = parse_path_agi_core_id(agi_core_id)

    if normalize_agi_core_id(request.agi_core_id) != normalize_agi_core_id(
        decoded_id,
    ):
        if jarvis_agi_core.agi_core_id_exists(user_id, request.agi_core_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="AGI core already exists",
            )

    record = jarvis_agi_core.update_record(user_id, decoded_id, request)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI core not found",
        )

    return JarvisAGICoreRecordResponse.from_record(record)


@router.delete(
    "/jarvis_agi_core/{user_id}/{agi_core_id}",
    response_model=JarvisAGICoreRecordResponse,
    summary="Delete Jarvis AGI core record",
    description="Delete a Jarvis AGI core record and return the removed record.",
)
async def delete_jarvis_agi_core_record(
    user_id: str,
    agi_core_id: str,
) -> JarvisAGICoreRecordResponse:
    """Delete a Jarvis AGI core record and return the deleted item."""
    decoded_id = parse_path_agi_core_id(agi_core_id)
    record = jarvis_agi_core.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI core not found",
        )

    return JarvisAGICoreRecordResponse.from_record(record)
