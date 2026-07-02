"""FastAPI routes for the World Model Engine.

Builds and manages Jarvis understanding of environments, entities, locations,
situations and real-world context.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.services.engine_registry import world_model_engine
from app.world_model_engine.schemas import (
    WorldModelEngineResponse,
    WorldModelRecord,
    WorldModelRecordResponse,
)
from app.world_model_engine.world_model_engine_engine import normalize_world_model_id

# Router exposed to FastAPI as world_model_engine_router in main.py.
world_model_engine_router = APIRouter(tags=["World Model Engine"])


def parse_path_world_model_id(world_model_id: str) -> str:
    """Decode URL path world model IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(world_model_id.replace("+", " "))


@world_model_engine_router.post(
    "/world_model_engine/{user_id}",
    response_model=WorldModelRecordResponse,
    summary="Create world model record",
    description=(
        "Create a new world model record for the specified user. "
        "Builds and manages Jarvis understanding of environments, entities, "
        "locations, situations and real-world context."
    ),
)
async def create_world_model_record(
    user_id: str,
    request: WorldModelRecord,
) -> WorldModelRecordResponse:
    """Create and return a world model record."""
    if world_model_engine.world_model_id_exists(user_id, request.world_model_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="World model record already exists",
        )

    record = world_model_engine.create_record(user_id, request)
    return WorldModelRecordResponse.from_record(record)


@world_model_engine_router.get(
    "/world_model_engine/{user_id}",
    response_model=WorldModelEngineResponse,
    summary="Get all world model records",
    description=(
        "Return all world model records saved by the specified user. "
        "Builds and manages Jarvis understanding of environments, entities, "
        "locations, situations and real-world context."
    ),
)
async def get_world_model_records(
    user_id: str,
) -> WorldModelEngineResponse:
    """Return all world model records for a user."""
    records = world_model_engine.get_records(user_id)
    return WorldModelEngineResponse(
        user_id=user_id,
        world_model_records=[
            WorldModelRecordResponse.from_record(record) for record in records
        ],
    )


@world_model_engine_router.get(
    "/world_model_engine/{user_id}/{world_model_id}",
    response_model=WorldModelRecordResponse,
    summary="Get one world model record",
    description="Return one world model record identified by world model ID.",
)
async def get_world_model_record(
    user_id: str,
    world_model_id: str,
) -> WorldModelRecordResponse:
    """Return a single world model record by ID."""
    decoded_id = parse_path_world_model_id(world_model_id)
    record = world_model_engine.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="World model record not found",
        )

    return WorldModelRecordResponse.from_record(record)


@world_model_engine_router.put(
    "/world_model_engine/{user_id}/{world_model_id}",
    response_model=WorldModelRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update world model record",
    description="Replace an existing world model record with updated data.",
)
async def update_world_model_record(
    user_id: str,
    world_model_id: str,
    request: WorldModelRecord,
) -> WorldModelRecordResponse:
    """Update and return a world model record."""
    decoded_id = parse_path_world_model_id(world_model_id)

    if normalize_world_model_id(request.world_model_id) != normalize_world_model_id(
        decoded_id,
    ):
        if world_model_engine.world_model_id_exists(user_id, request.world_model_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="World model record already exists",
            )

    record = world_model_engine.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="World model record not found",
        )

    return WorldModelRecordResponse.from_record(record)


@world_model_engine_router.delete(
    "/world_model_engine/{user_id}/{world_model_id}",
    response_model=WorldModelRecordResponse,
    summary="Delete world model record",
    description="Delete a world model record and return the removed record.",
)
async def delete_world_model_record(
    user_id: str,
    world_model_id: str,
) -> WorldModelRecordResponse:
    """Delete a world model record and return the deleted item."""
    decoded_id = parse_path_world_model_id(world_model_id)
    record = world_model_engine.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="World model record not found",
        )

    return WorldModelRecordResponse.from_record(record)
