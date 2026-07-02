"""FastAPI routes for the Infinite Memory Engine.

Stores and manages long-term persistent memories, important facts, user history,
projects, goals, entities and retrieval strategies so Jarvis can remember
critical information permanently.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.infinite_memory_engine.infinite_memory_engine_engine import (
    normalize_infinite_memory_id,
)
from app.infinite_memory_engine.schemas import (
    InfiniteMemoryEngineResponse,
    InfiniteMemoryRecord,
    InfiniteMemoryRecordResponse,
)
from app.services.engine_registry import infinite_memory_engine

# Router exposed to FastAPI as infinite_memory_engine_router in main.py.
infinite_memory_engine_router = APIRouter(tags=["Infinite Memory Engine"])


def parse_path_infinite_memory_id(infinite_memory_id: str) -> str:
    """Decode URL path infinite memory IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(infinite_memory_id.replace("+", " "))


@infinite_memory_engine_router.post(
    "/infinite_memory_engine/{user_id}",
    response_model=InfiniteMemoryRecordResponse,
    summary="Create infinite memory record",
    description=(
        "Create a new infinite memory record for the specified user. "
        "Stores and manages long-term persistent memories, important facts, user "
        "history, projects, goals, entities and retrieval strategies so Jarvis "
        "can remember critical information permanently."
    ),
)
async def create_infinite_memory_record(
    user_id: str,
    request: InfiniteMemoryRecord,
) -> InfiniteMemoryRecordResponse:
    """Create and return an infinite memory record."""
    if infinite_memory_engine.infinite_memory_id_exists(
        user_id,
        request.infinite_memory_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Infinite memory record already exists",
        )

    record = infinite_memory_engine.create_record(user_id, request)
    return InfiniteMemoryRecordResponse.from_record(record)


@infinite_memory_engine_router.get(
    "/infinite_memory_engine/{user_id}",
    response_model=InfiniteMemoryEngineResponse,
    summary="Get all infinite memory records",
    description=(
        "Return all infinite memory records saved by the specified user. "
        "Stores and manages long-term persistent memories, important facts, user "
        "history, projects, goals, entities and retrieval strategies so Jarvis "
        "can remember critical information permanently."
    ),
)
async def get_infinite_memory_records(
    user_id: str,
) -> InfiniteMemoryEngineResponse:
    """Return all infinite memory records for a user."""
    records = infinite_memory_engine.get_records(user_id)
    return InfiniteMemoryEngineResponse(
        user_id=user_id,
        infinite_memory_records=[
            InfiniteMemoryRecordResponse.from_record(record)
            for record in records
        ],
    )


@infinite_memory_engine_router.get(
    "/infinite_memory_engine/{user_id}/{infinite_memory_id}",
    response_model=InfiniteMemoryRecordResponse,
    summary="Get one infinite memory record",
    description="Return one infinite memory record identified by infinite memory ID.",
)
async def get_infinite_memory_record(
    user_id: str,
    infinite_memory_id: str,
) -> InfiniteMemoryRecordResponse:
    """Return a single infinite memory record by ID."""
    decoded_id = parse_path_infinite_memory_id(infinite_memory_id)
    record = infinite_memory_engine.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Infinite memory record not found",
        )

    return InfiniteMemoryRecordResponse.from_record(record)


@infinite_memory_engine_router.put(
    "/infinite_memory_engine/{user_id}/{infinite_memory_id}",
    response_model=InfiniteMemoryRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update infinite memory record",
    description="Replace an existing infinite memory record with updated data.",
)
async def update_infinite_memory_record(
    user_id: str,
    infinite_memory_id: str,
    request: InfiniteMemoryRecord,
) -> InfiniteMemoryRecordResponse:
    """Update and return an infinite memory record."""
    decoded_id = parse_path_infinite_memory_id(infinite_memory_id)

    if normalize_infinite_memory_id(
        request.infinite_memory_id,
    ) != normalize_infinite_memory_id(decoded_id):
        if infinite_memory_engine.infinite_memory_id_exists(
            user_id,
            request.infinite_memory_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Infinite memory record already exists",
            )

    record = infinite_memory_engine.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Infinite memory record not found",
        )

    return InfiniteMemoryRecordResponse.from_record(record)


@infinite_memory_engine_router.delete(
    "/infinite_memory_engine/{user_id}/{infinite_memory_id}",
    response_model=InfiniteMemoryRecordResponse,
    summary="Delete infinite memory record",
    description="Delete an infinite memory record and return the removed record.",
)
async def delete_infinite_memory_record(
    user_id: str,
    infinite_memory_id: str,
) -> InfiniteMemoryRecordResponse:
    """Delete an infinite memory record and return the deleted item."""
    decoded_id = parse_path_infinite_memory_id(infinite_memory_id)
    record = infinite_memory_engine.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Infinite memory record not found",
        )

    return InfiniteMemoryRecordResponse.from_record(record)
