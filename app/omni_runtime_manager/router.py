"""FastAPI routes for the OMNI Runtime Manager.

Manages OMNI runtime execution state, active modules, running services,
errors, uptime and system stability.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_runtime_manager.omni_runtime_manager_engine import (
    normalize_runtime_id,
)
from app.omni_runtime_manager.schemas import (
    OmniRuntimeManagerEngineResponse,
    OmniRuntimeManagerRecord,
    OmniRuntimeManagerRecordResponse,
)
from app.services.engine_registry import omni_runtime_manager

router = APIRouter(tags=["OMNI Runtime Manager"])


def parse_path_runtime_id(runtime_id: str) -> str:
    """Decode URL path runtime IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(runtime_id.replace("+", " "))


@router.post(
    "/omni_runtime_manager/{user_id}",
    response_model=OmniRuntimeManagerRecordResponse,
    summary="Create runtime manager record",
    description=(
        "Create a new OMNI runtime manager record for the specified user. "
        "Manages OMNI runtime execution state, active modules, running services, "
        "errors, uptime and system stability."
    ),
)
async def create_omni_runtime_manager_record(
    user_id: str,
    request: OmniRuntimeManagerRecord,
) -> OmniRuntimeManagerRecordResponse:
    """Create and return a runtime manager record."""
    if omni_runtime_manager.runtime_id_exists(user_id, request.runtime_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Runtime manager record already exists",
        )

    record = omni_runtime_manager.create_record(user_id, request)
    return OmniRuntimeManagerRecordResponse.from_record(record)


@router.get(
    "/omni_runtime_manager/{user_id}",
    response_model=OmniRuntimeManagerEngineResponse,
    summary="Get all runtime manager records",
    description=(
        "Return all OMNI runtime manager records saved by the specified user. "
        "Manages OMNI runtime execution state, active modules, running services, "
        "errors, uptime and system stability."
    ),
)
async def get_omni_runtime_manager_records(
    user_id: str,
) -> OmniRuntimeManagerEngineResponse:
    """Return all runtime manager records for a user."""
    records = omni_runtime_manager.get_records(user_id)
    return OmniRuntimeManagerEngineResponse(
        user_id=user_id,
        omni_runtime_manager_records=[
            OmniRuntimeManagerRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_runtime_manager/{user_id}/{runtime_id}",
    response_model=OmniRuntimeManagerRecordResponse,
    summary="Get one runtime manager record",
    description="Return one runtime manager record identified by runtime ID.",
)
async def get_omni_runtime_manager_record(
    user_id: str,
    runtime_id: str,
) -> OmniRuntimeManagerRecordResponse:
    """Return a single runtime manager record by ID."""
    decoded_id = parse_path_runtime_id(runtime_id)
    record = omni_runtime_manager.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Runtime manager record not found",
        )

    return OmniRuntimeManagerRecordResponse.from_record(record)


@router.put(
    "/omni_runtime_manager/{user_id}/{runtime_id}",
    response_model=OmniRuntimeManagerRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update runtime manager record",
    description="Replace an existing runtime manager record with updated data.",
)
async def update_omni_runtime_manager_record(
    user_id: str,
    runtime_id: str,
    request: OmniRuntimeManagerRecord,
) -> OmniRuntimeManagerRecordResponse:
    """Update and return a runtime manager record."""
    decoded_id = parse_path_runtime_id(runtime_id)

    if normalize_runtime_id(request.runtime_id) != normalize_runtime_id(decoded_id):
        if omni_runtime_manager.runtime_id_exists(user_id, request.runtime_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Runtime manager record already exists",
            )

    record = omni_runtime_manager.update_record(user_id, decoded_id, request)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Runtime manager record not found",
        )

    return OmniRuntimeManagerRecordResponse.from_record(record)


@router.delete(
    "/omni_runtime_manager/{user_id}/{runtime_id}",
    response_model=OmniRuntimeManagerRecordResponse,
    summary="Delete runtime manager record",
    description="Delete a runtime manager record and return the removed record.",
)
async def delete_omni_runtime_manager_record(
    user_id: str,
    runtime_id: str,
) -> OmniRuntimeManagerRecordResponse:
    """Delete a runtime manager record and return the deleted item."""
    decoded_id = parse_path_runtime_id(runtime_id)
    record = omni_runtime_manager.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Runtime manager record not found",
        )

    return OmniRuntimeManagerRecordResponse.from_record(record)
