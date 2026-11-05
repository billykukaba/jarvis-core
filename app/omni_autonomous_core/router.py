"""FastAPI routes for the OMNI Autonomous Core.

Controls OMNI autonomous execution, mission management, autonomous decision
policies, safety checks and coordination of autonomous agents.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_autonomous_core.omni_autonomous_core_engine import (
    normalize_autonomous_core_id,
)
from app.omni_autonomous_core.schemas import (
    OmniAutonomousCoreEngineResponse,
    OmniAutonomousCoreRecord,
    OmniAutonomousCoreRecordResponse,
)
from app.services.engine_registry import omni_autonomous_core

router = APIRouter(tags=["OMNI Autonomous Core"])


def parse_path_autonomous_core_id(autonomous_core_id: str) -> str:
    """Decode URL path autonomous core IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(autonomous_core_id.replace("+", " "))


@router.post(
    "/omni_autonomous_core/{user_id}",
    response_model=OmniAutonomousCoreRecordResponse,
    summary="Create OMNI autonomous core record",
    description=(
        "Create a new OMNI autonomous core record for the specified user. "
        "Controls OMNI autonomous execution, mission management, autonomous "
        "decision policies, safety checks and coordination of autonomous agents."
    ),
)
async def create_omni_autonomous_core_record(
    user_id: str,
    request: OmniAutonomousCoreRecord,
) -> OmniAutonomousCoreRecordResponse:
    """Create and return a OMNI autonomous core record."""
    if omni_autonomous_core.autonomous_core_id_exists(
        user_id,
        request.autonomous_core_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OMNI autonomous core record already exists",
        )

    record = omni_autonomous_core.create_record(user_id, request)
    return OmniAutonomousCoreRecordResponse.from_record(record)


@router.get(
    "/omni_autonomous_core/{user_id}",
    response_model=OmniAutonomousCoreEngineResponse,
    summary="Get all OMNI autonomous core records",
    description=(
        "Return all OMNI autonomous core records saved by the specified user. "
        "Controls OMNI autonomous execution, mission management, autonomous "
        "decision policies, safety checks and coordination of autonomous agents."
    ),
)
async def get_omni_autonomous_core_records(
    user_id: str,
) -> OmniAutonomousCoreEngineResponse:
    """Return all OMNI autonomous core records for a user."""
    records = omni_autonomous_core.get_records(user_id)
    return OmniAutonomousCoreEngineResponse(
        user_id=user_id,
        omni_autonomous_core_records=[
            OmniAutonomousCoreRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_autonomous_core/{user_id}/{autonomous_core_id}",
    response_model=OmniAutonomousCoreRecordResponse,
    summary="Get one OMNI autonomous core record",
    description="Return one OMNI autonomous core record identified by autonomous core ID.",
)
async def get_omni_autonomous_core_record(
    user_id: str,
    autonomous_core_id: str,
) -> OmniAutonomousCoreRecordResponse:
    """Return a single OMNI autonomous core record by ID."""
    decoded_id = parse_path_autonomous_core_id(autonomous_core_id)
    record = omni_autonomous_core.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="OMNI autonomous core record not found",
        )

    return OmniAutonomousCoreRecordResponse.from_record(record)


@router.put(
    "/omni_autonomous_core/{user_id}/{autonomous_core_id}",
    response_model=OmniAutonomousCoreRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update OMNI autonomous core record",
    description="Replace an existing OMNI autonomous core record with updated data.",
)
async def update_omni_autonomous_core_record(
    user_id: str,
    autonomous_core_id: str,
    request: OmniAutonomousCoreRecord,
) -> OmniAutonomousCoreRecordResponse:
    """Update and return a OMNI autonomous core record."""
    decoded_id = parse_path_autonomous_core_id(autonomous_core_id)

    if normalize_autonomous_core_id(
        request.autonomous_core_id,
    ) != normalize_autonomous_core_id(decoded_id):
        if omni_autonomous_core.autonomous_core_id_exists(
            user_id,
            request.autonomous_core_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OMNI autonomous core record already exists",
            )

    record = omni_autonomous_core.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="OMNI autonomous core record not found",
        )

    return OmniAutonomousCoreRecordResponse.from_record(record)


@router.delete(
    "/omni_autonomous_core/{user_id}/{autonomous_core_id}",
    response_model=OmniAutonomousCoreRecordResponse,
    summary="Delete OMNI autonomous core record",
    description="Delete a OMNI autonomous core record and return the removed record.",
)
async def delete_omni_autonomous_core_record(
    user_id: str,
    autonomous_core_id: str,
) -> OmniAutonomousCoreRecordResponse:
    """Delete a OMNI autonomous core record and return the deleted item."""
    decoded_id = parse_path_autonomous_core_id(autonomous_core_id)
    record = omni_autonomous_core.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="OMNI autonomous core record not found",
        )

    return OmniAutonomousCoreRecordResponse.from_record(record)
