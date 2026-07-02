"""FastAPI routes for the Jarvis Runtime Manager.

Manages Jarvis runtime execution state, active modules, running services,
errors, uptime and system stability.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_runtime_manager.jarvis_runtime_manager_engine import (
    normalize_runtime_id,
)
from app.jarvis_runtime_manager.schemas import (
    JarvisRuntimeManagerEngineResponse,
    JarvisRuntimeManagerRecord,
    JarvisRuntimeManagerRecordResponse,
)
from app.services.engine_registry import jarvis_runtime_manager

router = APIRouter(tags=["Jarvis Runtime Manager"])


def parse_path_runtime_id(runtime_id: str) -> str:
    """Decode URL path runtime IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(runtime_id.replace("+", " "))


@router.post(
    "/jarvis_runtime_manager/{user_id}",
    response_model=JarvisRuntimeManagerRecordResponse,
    summary="Create runtime manager record",
    description=(
        "Create a new Jarvis runtime manager record for the specified user. "
        "Manages Jarvis runtime execution state, active modules, running services, "
        "errors, uptime and system stability."
    ),
)
async def create_jarvis_runtime_manager_record(
    user_id: str,
    request: JarvisRuntimeManagerRecord,
) -> JarvisRuntimeManagerRecordResponse:
    """Create and return a runtime manager record."""
    if jarvis_runtime_manager.runtime_id_exists(user_id, request.runtime_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Runtime manager record already exists",
        )

    record = jarvis_runtime_manager.create_record(user_id, request)
    return JarvisRuntimeManagerRecordResponse.from_record(record)


@router.get(
    "/jarvis_runtime_manager/{user_id}",
    response_model=JarvisRuntimeManagerEngineResponse,
    summary="Get all runtime manager records",
    description=(
        "Return all Jarvis runtime manager records saved by the specified user. "
        "Manages Jarvis runtime execution state, active modules, running services, "
        "errors, uptime and system stability."
    ),
)
async def get_jarvis_runtime_manager_records(
    user_id: str,
) -> JarvisRuntimeManagerEngineResponse:
    """Return all runtime manager records for a user."""
    records = jarvis_runtime_manager.get_records(user_id)
    return JarvisRuntimeManagerEngineResponse(
        user_id=user_id,
        jarvis_runtime_manager_records=[
            JarvisRuntimeManagerRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_runtime_manager/{user_id}/{runtime_id}",
    response_model=JarvisRuntimeManagerRecordResponse,
    summary="Get one runtime manager record",
    description="Return one runtime manager record identified by runtime ID.",
)
async def get_jarvis_runtime_manager_record(
    user_id: str,
    runtime_id: str,
) -> JarvisRuntimeManagerRecordResponse:
    """Return a single runtime manager record by ID."""
    decoded_id = parse_path_runtime_id(runtime_id)
    record = jarvis_runtime_manager.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Runtime manager record not found",
        )

    return JarvisRuntimeManagerRecordResponse.from_record(record)


@router.put(
    "/jarvis_runtime_manager/{user_id}/{runtime_id}",
    response_model=JarvisRuntimeManagerRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update runtime manager record",
    description="Replace an existing runtime manager record with updated data.",
)
async def update_jarvis_runtime_manager_record(
    user_id: str,
    runtime_id: str,
    request: JarvisRuntimeManagerRecord,
) -> JarvisRuntimeManagerRecordResponse:
    """Update and return a runtime manager record."""
    decoded_id = parse_path_runtime_id(runtime_id)

    if normalize_runtime_id(request.runtime_id) != normalize_runtime_id(decoded_id):
        if jarvis_runtime_manager.runtime_id_exists(user_id, request.runtime_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Runtime manager record already exists",
            )

    record = jarvis_runtime_manager.update_record(user_id, decoded_id, request)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Runtime manager record not found",
        )

    return JarvisRuntimeManagerRecordResponse.from_record(record)


@router.delete(
    "/jarvis_runtime_manager/{user_id}/{runtime_id}",
    response_model=JarvisRuntimeManagerRecordResponse,
    summary="Delete runtime manager record",
    description="Delete a runtime manager record and return the removed record.",
)
async def delete_jarvis_runtime_manager_record(
    user_id: str,
    runtime_id: str,
) -> JarvisRuntimeManagerRecordResponse:
    """Delete a runtime manager record and return the deleted item."""
    decoded_id = parse_path_runtime_id(runtime_id)
    record = jarvis_runtime_manager.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Runtime manager record not found",
        )

    return JarvisRuntimeManagerRecordResponse.from_record(record)
