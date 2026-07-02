"""FastAPI routes for the Meta Learning Engine.

Analyzes how Jarvis learns, improves learning strategies and optimizes future
adaptation.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.meta_learning_engine.meta_learning_engine_engine import (
    normalize_meta_learning_id,
)
from app.meta_learning_engine.schemas import (
    MetaLearningEngineResponse,
    MetaLearningRecord,
    MetaLearningRecordResponse,
)
from app.services.engine_registry import meta_learning_engine

# Router exposed to FastAPI as meta_learning_engine_router in main.py.
meta_learning_engine_router = APIRouter(tags=["Meta Learning Engine"])


def parse_path_meta_learning_id(meta_learning_id: str) -> str:
    """Decode URL path meta learning IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(meta_learning_id.replace("+", " "))


@meta_learning_engine_router.post(
    "/meta_learning_engine/{user_id}",
    response_model=MetaLearningRecordResponse,
    summary="Create meta learning record",
    description=(
        "Create a new meta learning record for the specified user. "
        "Analyzes how Jarvis learns, improves learning strategies and optimizes "
        "future adaptation."
    ),
)
async def create_meta_learning_record(
    user_id: str,
    request: MetaLearningRecord,
) -> MetaLearningRecordResponse:
    """Create and return a meta learning record."""
    if meta_learning_engine.meta_learning_id_exists(user_id, request.meta_learning_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Meta learning record already exists",
        )

    record = meta_learning_engine.create_record(user_id, request)
    return MetaLearningRecordResponse.from_record(record)


@meta_learning_engine_router.get(
    "/meta_learning_engine/{user_id}",
    response_model=MetaLearningEngineResponse,
    summary="Get all meta learning records",
    description=(
        "Return all meta learning records saved by the specified user. "
        "Analyzes how Jarvis learns, improves learning strategies and optimizes "
        "future adaptation."
    ),
)
async def get_meta_learning_records(
    user_id: str,
) -> MetaLearningEngineResponse:
    """Return all meta learning records for a user."""
    records = meta_learning_engine.get_records(user_id)
    return MetaLearningEngineResponse(
        user_id=user_id,
        meta_learning_records=[
            MetaLearningRecordResponse.from_record(record) for record in records
        ],
    )


@meta_learning_engine_router.get(
    "/meta_learning_engine/{user_id}/{meta_learning_id}",
    response_model=MetaLearningRecordResponse,
    summary="Get one meta learning record",
    description="Return one meta learning record identified by meta learning ID.",
)
async def get_meta_learning_record(
    user_id: str,
    meta_learning_id: str,
) -> MetaLearningRecordResponse:
    """Return a single meta learning record by ID."""
    decoded_id = parse_path_meta_learning_id(meta_learning_id)
    record = meta_learning_engine.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meta learning record not found",
        )

    return MetaLearningRecordResponse.from_record(record)


@meta_learning_engine_router.put(
    "/meta_learning_engine/{user_id}/{meta_learning_id}",
    response_model=MetaLearningRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update meta learning record",
    description="Replace an existing meta learning record with updated data.",
)
async def update_meta_learning_record(
    user_id: str,
    meta_learning_id: str,
    request: MetaLearningRecord,
) -> MetaLearningRecordResponse:
    """Update and return a meta learning record."""
    decoded_id = parse_path_meta_learning_id(meta_learning_id)

    if normalize_meta_learning_id(
        request.meta_learning_id,
    ) != normalize_meta_learning_id(decoded_id):
        if meta_learning_engine.meta_learning_id_exists(
            user_id,
            request.meta_learning_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Meta learning record already exists",
            )

    record = meta_learning_engine.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meta learning record not found",
        )

    return MetaLearningRecordResponse.from_record(record)


@meta_learning_engine_router.delete(
    "/meta_learning_engine/{user_id}/{meta_learning_id}",
    response_model=MetaLearningRecordResponse,
    summary="Delete meta learning record",
    description="Delete a meta learning record and return the removed record.",
)
async def delete_meta_learning_record(
    user_id: str,
    meta_learning_id: str,
) -> MetaLearningRecordResponse:
    """Delete a meta learning record and return the deleted item."""
    decoded_id = parse_path_meta_learning_id(meta_learning_id)
    record = meta_learning_engine.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meta learning record not found",
        )

    return MetaLearningRecordResponse.from_record(record)
