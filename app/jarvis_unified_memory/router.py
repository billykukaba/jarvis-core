"""FastAPI routes for the Jarvis Unified Memory.

Unifies short-term memory, long-term memory, context, history, projects, goals
and knowledge into a single memory layer for Jarvis.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_unified_memory.jarvis_unified_memory_engine import (
    normalize_unified_memory_id,
)
from app.jarvis_unified_memory.schemas import (
    JarvisUnifiedMemoryEngineResponse,
    JarvisUnifiedMemoryRecord,
    JarvisUnifiedMemoryRecordResponse,
)
from app.services.engine_registry import jarvis_unified_memory

# Router exposed to FastAPI as jarvis_unified_memory_router in main.py.
jarvis_unified_memory_router = APIRouter(tags=["Jarvis Unified Memory"])


def parse_path_unified_memory_id(unified_memory_id: str) -> str:
    """Decode URL path unified memory IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(unified_memory_id.replace("+", " "))


@jarvis_unified_memory_router.post(
    "/jarvis_unified_memory/{user_id}",
    response_model=JarvisUnifiedMemoryRecordResponse,
    summary="Create unified memory record",
    description=(
        "Create a new unified memory record for the specified user. "
        "Unifies short-term memory, long-term memory, context, history, projects, "
        "goals and knowledge into a single memory layer for Jarvis."
    ),
)
async def create_jarvis_unified_memory_record(
    user_id: str,
    request: JarvisUnifiedMemoryRecord,
) -> JarvisUnifiedMemoryRecordResponse:
    """Create and return a unified memory record."""
    if jarvis_unified_memory.unified_memory_id_exists(
        user_id,
        request.unified_memory_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unified memory record already exists",
        )

    record = jarvis_unified_memory.create_record(user_id, request)
    return JarvisUnifiedMemoryRecordResponse.from_record(record)


@jarvis_unified_memory_router.get(
    "/jarvis_unified_memory/{user_id}",
    response_model=JarvisUnifiedMemoryEngineResponse,
    summary="Get all unified memory records",
    description=(
        "Return all unified memory records saved by the specified user. "
        "Unifies short-term memory, long-term memory, context, history, projects, "
        "goals and knowledge into a single memory layer for Jarvis."
    ),
)
async def get_jarvis_unified_memory_records(
    user_id: str,
) -> JarvisUnifiedMemoryEngineResponse:
    """Return all unified memory records for a user."""
    records = jarvis_unified_memory.get_records(user_id)
    return JarvisUnifiedMemoryEngineResponse(
        user_id=user_id,
        jarvis_unified_memory_records=[
            JarvisUnifiedMemoryRecordResponse.from_record(record)
            for record in records
        ],
    )


@jarvis_unified_memory_router.get(
    "/jarvis_unified_memory/{user_id}/{unified_memory_id}",
    response_model=JarvisUnifiedMemoryRecordResponse,
    summary="Get one unified memory record",
    description="Return one unified memory record identified by unified memory ID.",
)
async def get_jarvis_unified_memory_record(
    user_id: str,
    unified_memory_id: str,
) -> JarvisUnifiedMemoryRecordResponse:
    """Return a single unified memory record by ID."""
    decoded_id = parse_path_unified_memory_id(unified_memory_id)
    record = jarvis_unified_memory.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified memory record not found",
        )

    return JarvisUnifiedMemoryRecordResponse.from_record(record)


@jarvis_unified_memory_router.put(
    "/jarvis_unified_memory/{user_id}/{unified_memory_id}",
    response_model=JarvisUnifiedMemoryRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update unified memory record",
    description="Replace an existing unified memory record with updated data.",
)
async def update_jarvis_unified_memory_record(
    user_id: str,
    unified_memory_id: str,
    request: JarvisUnifiedMemoryRecord,
) -> JarvisUnifiedMemoryRecordResponse:
    """Update and return a unified memory record."""
    decoded_id = parse_path_unified_memory_id(unified_memory_id)

    if normalize_unified_memory_id(
        request.unified_memory_id,
    ) != normalize_unified_memory_id(decoded_id):
        if jarvis_unified_memory.unified_memory_id_exists(
            user_id,
            request.unified_memory_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unified memory record already exists",
            )

    record = jarvis_unified_memory.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified memory record not found",
        )

    return JarvisUnifiedMemoryRecordResponse.from_record(record)


@jarvis_unified_memory_router.delete(
    "/jarvis_unified_memory/{user_id}/{unified_memory_id}",
    response_model=JarvisUnifiedMemoryRecordResponse,
    summary="Delete unified memory record",
    description="Delete a unified memory record and return the removed record.",
)
async def delete_jarvis_unified_memory_record(
    user_id: str,
    unified_memory_id: str,
) -> JarvisUnifiedMemoryRecordResponse:
    """Delete a unified memory record and return the deleted item."""
    decoded_id = parse_path_unified_memory_id(unified_memory_id)
    record = jarvis_unified_memory.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified memory record not found",
        )

    return JarvisUnifiedMemoryRecordResponse.from_record(record)
