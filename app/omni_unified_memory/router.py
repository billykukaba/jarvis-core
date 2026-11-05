"""FastAPI routes for the OMNI Unified Memory.

Unifies short-term memory, long-term memory, context, history, projects, goals
and knowledge into a single memory layer for OMNI.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_unified_memory.omni_unified_memory_engine import (
    normalize_unified_memory_id,
)
from app.omni_unified_memory.schemas import (
    OmniUnifiedMemoryEngineResponse,
    OmniUnifiedMemoryRecord,
    OmniUnifiedMemoryRecordResponse,
)
from app.services.engine_registry import omni_unified_memory

# Router exposed to FastAPI as omni_unified_memory_router in main.py.
omni_unified_memory_router = APIRouter(tags=["OMNI Unified Memory"])


def parse_path_unified_memory_id(unified_memory_id: str) -> str:
    """Decode URL path unified memory IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(unified_memory_id.replace("+", " "))


@omni_unified_memory_router.post(
    "/omni_unified_memory/{user_id}",
    response_model=OmniUnifiedMemoryRecordResponse,
    summary="Create unified memory record",
    description=(
        "Create a new unified memory record for the specified user. "
        "Unifies short-term memory, long-term memory, context, history, projects, "
        "goals and knowledge into a single memory layer for OMNI."
    ),
)
async def create_omni_unified_memory_record(
    user_id: str,
    request: OmniUnifiedMemoryRecord,
) -> OmniUnifiedMemoryRecordResponse:
    """Create and return a unified memory record."""
    if omni_unified_memory.unified_memory_id_exists(
        user_id,
        request.unified_memory_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unified memory record already exists",
        )

    record = omni_unified_memory.create_record(user_id, request)
    return OmniUnifiedMemoryRecordResponse.from_record(record)


@omni_unified_memory_router.get(
    "/omni_unified_memory/{user_id}",
    response_model=OmniUnifiedMemoryEngineResponse,
    summary="Get all unified memory records",
    description=(
        "Return all unified memory records saved by the specified user. "
        "Unifies short-term memory, long-term memory, context, history, projects, "
        "goals and knowledge into a single memory layer for OMNI."
    ),
)
async def get_omni_unified_memory_records(
    user_id: str,
) -> OmniUnifiedMemoryEngineResponse:
    """Return all unified memory records for a user."""
    records = omni_unified_memory.get_records(user_id)
    return OmniUnifiedMemoryEngineResponse(
        user_id=user_id,
        omni_unified_memory_records=[
            OmniUnifiedMemoryRecordResponse.from_record(record)
            for record in records
        ],
    )


@omni_unified_memory_router.get(
    "/omni_unified_memory/{user_id}/{unified_memory_id}",
    response_model=OmniUnifiedMemoryRecordResponse,
    summary="Get one unified memory record",
    description="Return one unified memory record identified by unified memory ID.",
)
async def get_omni_unified_memory_record(
    user_id: str,
    unified_memory_id: str,
) -> OmniUnifiedMemoryRecordResponse:
    """Return a single unified memory record by ID."""
    decoded_id = parse_path_unified_memory_id(unified_memory_id)
    record = omni_unified_memory.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified memory record not found",
        )

    return OmniUnifiedMemoryRecordResponse.from_record(record)


@omni_unified_memory_router.put(
    "/omni_unified_memory/{user_id}/{unified_memory_id}",
    response_model=OmniUnifiedMemoryRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update unified memory record",
    description="Replace an existing unified memory record with updated data.",
)
async def update_omni_unified_memory_record(
    user_id: str,
    unified_memory_id: str,
    request: OmniUnifiedMemoryRecord,
) -> OmniUnifiedMemoryRecordResponse:
    """Update and return a unified memory record."""
    decoded_id = parse_path_unified_memory_id(unified_memory_id)

    if normalize_unified_memory_id(
        request.unified_memory_id,
    ) != normalize_unified_memory_id(decoded_id):
        if omni_unified_memory.unified_memory_id_exists(
            user_id,
            request.unified_memory_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unified memory record already exists",
            )

    record = omni_unified_memory.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified memory record not found",
        )

    return OmniUnifiedMemoryRecordResponse.from_record(record)


@omni_unified_memory_router.delete(
    "/omni_unified_memory/{user_id}/{unified_memory_id}",
    response_model=OmniUnifiedMemoryRecordResponse,
    summary="Delete unified memory record",
    description="Delete a unified memory record and return the removed record.",
)
async def delete_omni_unified_memory_record(
    user_id: str,
    unified_memory_id: str,
) -> OmniUnifiedMemoryRecordResponse:
    """Delete a unified memory record and return the deleted item."""
    decoded_id = parse_path_unified_memory_id(unified_memory_id)
    record = omni_unified_memory.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified memory record not found",
        )

    return OmniUnifiedMemoryRecordResponse.from_record(record)
