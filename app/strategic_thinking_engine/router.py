"""FastAPI routes for the Strategic Thinking Engine.

Supports long-term reasoning, strategy selection, risk analysis and expected
outcome planning for Jarvis.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.services.engine_registry import strategic_thinking_engine
from app.strategic_thinking_engine.schemas import (
    StrategicThinkingEngineResponse,
    StrategicThinkingRecord,
    StrategicThinkingRecordResponse,
)
from app.strategic_thinking_engine.strategic_thinking_engine_engine import (
    normalize_strategy_id,
)

# Router exposed to FastAPI as strategic_thinking_engine_router in main.py.
strategic_thinking_engine_router = APIRouter(tags=["Strategic Thinking Engine"])


def parse_path_strategy_id(strategy_id: str) -> str:
    """Decode URL path strategy IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(strategy_id.replace("+", " "))


@strategic_thinking_engine_router.post(
    "/strategic_thinking_engine/{user_id}",
    response_model=StrategicThinkingRecordResponse,
    summary="Create strategic thinking record",
    description=(
        "Create a new strategic thinking record for the specified user. "
        "Supports long-term reasoning, strategy selection, risk analysis and "
        "expected outcome planning for Jarvis."
    ),
)
async def create_strategic_thinking_record(
    user_id: str,
    request: StrategicThinkingRecord,
) -> StrategicThinkingRecordResponse:
    """Create and return a strategic thinking record."""
    if strategic_thinking_engine.strategy_id_exists(user_id, request.strategy_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Strategic thinking record already exists",
        )

    record = strategic_thinking_engine.create_record(user_id, request)
    return StrategicThinkingRecordResponse.from_record(record)


@strategic_thinking_engine_router.get(
    "/strategic_thinking_engine/{user_id}",
    response_model=StrategicThinkingEngineResponse,
    summary="Get all strategic thinking records",
    description=(
        "Return all strategic thinking records saved by the specified user. "
        "Supports long-term reasoning, strategy selection, risk analysis and "
        "expected outcome planning for Jarvis."
    ),
)
async def get_strategic_thinking_records(
    user_id: str,
) -> StrategicThinkingEngineResponse:
    """Return all strategic thinking records for a user."""
    records = strategic_thinking_engine.get_records(user_id)
    return StrategicThinkingEngineResponse(
        user_id=user_id,
        strategic_thinking_records=[
            StrategicThinkingRecordResponse.from_record(record) for record in records
        ],
    )


@strategic_thinking_engine_router.get(
    "/strategic_thinking_engine/{user_id}/{strategy_id}",
    response_model=StrategicThinkingRecordResponse,
    summary="Get one strategic thinking record",
    description="Return one strategic thinking record identified by strategy ID.",
)
async def get_strategic_thinking_record(
    user_id: str,
    strategy_id: str,
) -> StrategicThinkingRecordResponse:
    """Return a single strategic thinking record by ID."""
    decoded_id = parse_path_strategy_id(strategy_id)
    record = strategic_thinking_engine.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategic thinking record not found",
        )

    return StrategicThinkingRecordResponse.from_record(record)


@strategic_thinking_engine_router.put(
    "/strategic_thinking_engine/{user_id}/{strategy_id}",
    response_model=StrategicThinkingRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update strategic thinking record",
    description="Replace an existing strategic thinking record with updated data.",
)
async def update_strategic_thinking_record(
    user_id: str,
    strategy_id: str,
    request: StrategicThinkingRecord,
) -> StrategicThinkingRecordResponse:
    """Update and return a strategic thinking record."""
    decoded_id = parse_path_strategy_id(strategy_id)

    if normalize_strategy_id(request.strategy_id) != normalize_strategy_id(decoded_id):
        if strategic_thinking_engine.strategy_id_exists(user_id, request.strategy_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Strategic thinking record already exists",
            )

    record = strategic_thinking_engine.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategic thinking record not found",
        )

    return StrategicThinkingRecordResponse.from_record(record)


@strategic_thinking_engine_router.delete(
    "/strategic_thinking_engine/{user_id}/{strategy_id}",
    response_model=StrategicThinkingRecordResponse,
    summary="Delete strategic thinking record",
    description="Delete a strategic thinking record and return the removed record.",
)
async def delete_strategic_thinking_record(
    user_id: str,
    strategy_id: str,
) -> StrategicThinkingRecordResponse:
    """Delete a strategic thinking record and return the deleted item."""
    decoded_id = parse_path_strategy_id(strategy_id)
    record = strategic_thinking_engine.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategic thinking record not found",
        )

    return StrategicThinkingRecordResponse.from_record(record)
