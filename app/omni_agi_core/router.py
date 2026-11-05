"""FastAPI routes for the OMNI AGI Core.

Central AGI intelligence responsible for coordinating reasoning, memory,
planning, learning, decision making and autonomous behavior inside OMNI.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_agi_core.omni_agi_core_engine import normalize_agi_core_id
from app.omni_agi_core.schemas import (
    OmniAGICoreEngineResponse,
    OmniAGICoreRecord,
    OmniAGICoreRecordResponse,
)
from app.services.engine_registry import omni_agi_core

router = APIRouter(tags=["OMNI AGI Core"])


def parse_path_agi_core_id(agi_core_id: str) -> str:
    """Decode URL path AGI core IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(agi_core_id.replace("+", " "))


@router.post(
    "/omni_agi_core/{user_id}",
    response_model=OmniAGICoreRecordResponse,
    summary="Create OMNI AGI core record",
    description=(
        "Create a new OMNI AGI core record for the specified user. "
        "Central AGI intelligence responsible for coordinating reasoning, "
        "memory, planning, learning, decision making and autonomous behavior "
        "inside OMNI."
    ),
)
async def create_omni_agi_core_record(
    user_id: str,
    request: OmniAGICoreRecord,
) -> OmniAGICoreRecordResponse:
    """Create and return a OMNI AGI core record."""
    if omni_agi_core.agi_core_id_exists(user_id, request.agi_core_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="AGI core already exists",
        )

    record = omni_agi_core.create_record(user_id, request)
    return OmniAGICoreRecordResponse.from_record(record)


@router.get(
    "/omni_agi_core/{user_id}",
    response_model=OmniAGICoreEngineResponse,
    summary="Get all OMNI AGI core records",
    description=(
        "Return all OMNI AGI core records saved by the specified user. "
        "Central AGI intelligence responsible for coordinating reasoning, "
        "memory, planning, learning, decision making and autonomous behavior "
        "inside OMNI."
    ),
)
async def get_omni_agi_core_records(
    user_id: str,
) -> OmniAGICoreEngineResponse:
    """Return all OMNI AGI core records for a user."""
    records = omni_agi_core.get_records(user_id)
    return OmniAGICoreEngineResponse(
        user_id=user_id,
        agi_core_records=[
            OmniAGICoreRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_agi_core/{user_id}/{agi_core_id}",
    response_model=OmniAGICoreRecordResponse,
    summary="Get one OMNI AGI core record",
    description="Return one OMNI AGI core record identified by AGI core ID.",
)
async def get_omni_agi_core_record(
    user_id: str,
    agi_core_id: str,
) -> OmniAGICoreRecordResponse:
    """Return a single OMNI AGI core record by ID."""
    decoded_id = parse_path_agi_core_id(agi_core_id)
    record = omni_agi_core.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI core not found",
        )

    return OmniAGICoreRecordResponse.from_record(record)


@router.put(
    "/omni_agi_core/{user_id}/{agi_core_id}",
    response_model=OmniAGICoreRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update OMNI AGI core record",
    description="Replace an existing OMNI AGI core record with updated data.",
)
async def update_omni_agi_core_record(
    user_id: str,
    agi_core_id: str,
    request: OmniAGICoreRecord,
) -> OmniAGICoreRecordResponse:
    """Update and return a OMNI AGI core record."""
    decoded_id = parse_path_agi_core_id(agi_core_id)

    if normalize_agi_core_id(request.agi_core_id) != normalize_agi_core_id(
        decoded_id,
    ):
        if omni_agi_core.agi_core_id_exists(user_id, request.agi_core_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="AGI core already exists",
            )

    record = omni_agi_core.update_record(user_id, decoded_id, request)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI core not found",
        )

    return OmniAGICoreRecordResponse.from_record(record)


@router.delete(
    "/omni_agi_core/{user_id}/{agi_core_id}",
    response_model=OmniAGICoreRecordResponse,
    summary="Delete OMNI AGI core record",
    description="Delete a OMNI AGI core record and return the removed record.",
)
async def delete_omni_agi_core_record(
    user_id: str,
    agi_core_id: str,
) -> OmniAGICoreRecordResponse:
    """Delete a OMNI AGI core record and return the deleted item."""
    decoded_id = parse_path_agi_core_id(agi_core_id)
    record = omni_agi_core.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AGI core not found",
        )

    return OmniAGICoreRecordResponse.from_record(record)
