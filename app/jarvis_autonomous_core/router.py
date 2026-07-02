"""FastAPI routes for the Jarvis Autonomous Core.

Controls Jarvis autonomous execution, mission management, autonomous decision
policies, safety checks and coordination of autonomous agents.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_autonomous_core.jarvis_autonomous_core_engine import (
    normalize_autonomous_core_id,
)
from app.jarvis_autonomous_core.schemas import (
    JarvisAutonomousCoreEngineResponse,
    JarvisAutonomousCoreRecord,
    JarvisAutonomousCoreRecordResponse,
)
from app.services.engine_registry import jarvis_autonomous_core

router = APIRouter(tags=["Jarvis Autonomous Core"])


def parse_path_autonomous_core_id(autonomous_core_id: str) -> str:
    """Decode URL path autonomous core IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(autonomous_core_id.replace("+", " "))


@router.post(
    "/jarvis_autonomous_core/{user_id}",
    response_model=JarvisAutonomousCoreRecordResponse,
    summary="Create Jarvis autonomous core record",
    description=(
        "Create a new Jarvis autonomous core record for the specified user. "
        "Controls Jarvis autonomous execution, mission management, autonomous "
        "decision policies, safety checks and coordination of autonomous agents."
    ),
)
async def create_jarvis_autonomous_core_record(
    user_id: str,
    request: JarvisAutonomousCoreRecord,
) -> JarvisAutonomousCoreRecordResponse:
    """Create and return a Jarvis autonomous core record."""
    if jarvis_autonomous_core.autonomous_core_id_exists(
        user_id,
        request.autonomous_core_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Jarvis autonomous core record already exists",
        )

    record = jarvis_autonomous_core.create_record(user_id, request)
    return JarvisAutonomousCoreRecordResponse.from_record(record)


@router.get(
    "/jarvis_autonomous_core/{user_id}",
    response_model=JarvisAutonomousCoreEngineResponse,
    summary="Get all Jarvis autonomous core records",
    description=(
        "Return all Jarvis autonomous core records saved by the specified user. "
        "Controls Jarvis autonomous execution, mission management, autonomous "
        "decision policies, safety checks and coordination of autonomous agents."
    ),
)
async def get_jarvis_autonomous_core_records(
    user_id: str,
) -> JarvisAutonomousCoreEngineResponse:
    """Return all Jarvis autonomous core records for a user."""
    records = jarvis_autonomous_core.get_records(user_id)
    return JarvisAutonomousCoreEngineResponse(
        user_id=user_id,
        jarvis_autonomous_core_records=[
            JarvisAutonomousCoreRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_autonomous_core/{user_id}/{autonomous_core_id}",
    response_model=JarvisAutonomousCoreRecordResponse,
    summary="Get one Jarvis autonomous core record",
    description="Return one Jarvis autonomous core record identified by autonomous core ID.",
)
async def get_jarvis_autonomous_core_record(
    user_id: str,
    autonomous_core_id: str,
) -> JarvisAutonomousCoreRecordResponse:
    """Return a single Jarvis autonomous core record by ID."""
    decoded_id = parse_path_autonomous_core_id(autonomous_core_id)
    record = jarvis_autonomous_core.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jarvis autonomous core record not found",
        )

    return JarvisAutonomousCoreRecordResponse.from_record(record)


@router.put(
    "/jarvis_autonomous_core/{user_id}/{autonomous_core_id}",
    response_model=JarvisAutonomousCoreRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update Jarvis autonomous core record",
    description="Replace an existing Jarvis autonomous core record with updated data.",
)
async def update_jarvis_autonomous_core_record(
    user_id: str,
    autonomous_core_id: str,
    request: JarvisAutonomousCoreRecord,
) -> JarvisAutonomousCoreRecordResponse:
    """Update and return a Jarvis autonomous core record."""
    decoded_id = parse_path_autonomous_core_id(autonomous_core_id)

    if normalize_autonomous_core_id(
        request.autonomous_core_id,
    ) != normalize_autonomous_core_id(decoded_id):
        if jarvis_autonomous_core.autonomous_core_id_exists(
            user_id,
            request.autonomous_core_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Jarvis autonomous core record already exists",
            )

    record = jarvis_autonomous_core.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jarvis autonomous core record not found",
        )

    return JarvisAutonomousCoreRecordResponse.from_record(record)


@router.delete(
    "/jarvis_autonomous_core/{user_id}/{autonomous_core_id}",
    response_model=JarvisAutonomousCoreRecordResponse,
    summary="Delete Jarvis autonomous core record",
    description="Delete a Jarvis autonomous core record and return the removed record.",
)
async def delete_jarvis_autonomous_core_record(
    user_id: str,
    autonomous_core_id: str,
) -> JarvisAutonomousCoreRecordResponse:
    """Delete a Jarvis autonomous core record and return the deleted item."""
    decoded_id = parse_path_autonomous_core_id(autonomous_core_id)
    record = jarvis_autonomous_core.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jarvis autonomous core record not found",
        )

    return JarvisAutonomousCoreRecordResponse.from_record(record)
