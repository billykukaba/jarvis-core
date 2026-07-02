"""FastAPI routes for the General AI Core.

Central intelligence layer that coordinates reasoning, memory, context, agents,
goals and autonomous decision-making inside Jarvis.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.general_ai_core.general_ai_core_engine import normalize_core_id
from app.general_ai_core.schemas import (
    GeneralAICoreEngineResponse,
    GeneralAICoreRecord,
    GeneralAICoreRecordResponse,
)
from app.services.engine_registry import general_ai_core

# Router exposed to FastAPI as general_ai_core_router in main.py.
general_ai_core_router = APIRouter(tags=["General AI Core"])


def parse_path_core_id(core_id: str) -> str:
    """Decode URL path core IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(core_id.replace("+", " "))


@general_ai_core_router.post(
    "/general_ai_core/{user_id}",
    response_model=GeneralAICoreRecordResponse,
    summary="Create general AI core record",
    description=(
        "Create a new general AI core record for the specified user. "
        "Central intelligence layer that coordinates reasoning, memory, context, "
        "agents, goals and autonomous decision-making inside Jarvis."
    ),
)
async def create_general_ai_core_record(
    user_id: str,
    request: GeneralAICoreRecord,
) -> GeneralAICoreRecordResponse:
    """Create and return a general AI core record."""
    if general_ai_core.core_id_exists(user_id, request.core_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="General AI core record already exists",
        )

    record = general_ai_core.create_record(user_id, request)
    return GeneralAICoreRecordResponse.from_record(record)


@general_ai_core_router.get(
    "/general_ai_core/{user_id}",
    response_model=GeneralAICoreEngineResponse,
    summary="Get all general AI core records",
    description=(
        "Return all general AI core records saved by the specified user. "
        "Central intelligence layer that coordinates reasoning, memory, context, "
        "agents, goals and autonomous decision-making inside Jarvis."
    ),
)
async def get_general_ai_core_records(
    user_id: str,
) -> GeneralAICoreEngineResponse:
    """Return all general AI core records for a user."""
    records = general_ai_core.get_records(user_id)
    return GeneralAICoreEngineResponse(
        user_id=user_id,
        general_ai_core_records=[
            GeneralAICoreRecordResponse.from_record(record) for record in records
        ],
    )


@general_ai_core_router.get(
    "/general_ai_core/{user_id}/{core_id}",
    response_model=GeneralAICoreRecordResponse,
    summary="Get one general AI core record",
    description="Return one general AI core record identified by core ID.",
)
async def get_general_ai_core_record(
    user_id: str,
    core_id: str,
) -> GeneralAICoreRecordResponse:
    """Return a single general AI core record by ID."""
    decoded_id = parse_path_core_id(core_id)
    record = general_ai_core.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="General AI core record not found",
        )

    return GeneralAICoreRecordResponse.from_record(record)


@general_ai_core_router.put(
    "/general_ai_core/{user_id}/{core_id}",
    response_model=GeneralAICoreRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update general AI core record",
    description="Replace an existing general AI core record with updated data.",
)
async def update_general_ai_core_record(
    user_id: str,
    core_id: str,
    request: GeneralAICoreRecord,
) -> GeneralAICoreRecordResponse:
    """Update and return a general AI core record."""
    decoded_id = parse_path_core_id(core_id)

    if normalize_core_id(request.core_id) != normalize_core_id(decoded_id):
        if general_ai_core.core_id_exists(user_id, request.core_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="General AI core record already exists",
            )

    record = general_ai_core.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="General AI core record not found",
        )

    return GeneralAICoreRecordResponse.from_record(record)


@general_ai_core_router.delete(
    "/general_ai_core/{user_id}/{core_id}",
    response_model=GeneralAICoreRecordResponse,
    summary="Delete general AI core record",
    description="Delete a general AI core record and return the removed record.",
)
async def delete_general_ai_core_record(
    user_id: str,
    core_id: str,
) -> GeneralAICoreRecordResponse:
    """Delete a general AI core record and return the deleted item."""
    decoded_id = parse_path_core_id(core_id)
    record = general_ai_core.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="General AI core record not found",
        )

    return GeneralAICoreRecordResponse.from_record(record)
