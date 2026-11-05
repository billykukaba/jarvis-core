"""FastAPI routes for the OMNI Final System Completion.

Final completion module confirming that OMNI Core, AGI Core, Infinite Memory,
Security, Backup, Deployment and all validated modules are fully completed
and ready.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_final_system_completion.omni_final_system_completion_engine import (
    normalize_completion_id,
)
from app.omni_final_system_completion.schemas import (
    OmniFinalSystemCompletionEngineResponse,
    OmniFinalSystemCompletionRecord,
    OmniFinalSystemCompletionRecordResponse,
)
from app.services.engine_registry import omni_final_system_completion

router = APIRouter(tags=["OMNI Final System Completion"])


def parse_path_completion_id(completion_id: str) -> str:
    """Decode URL path completion IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(completion_id.replace("+", " "))


@router.post(
    "/omni_final_system_completion/{user_id}",
    response_model=OmniFinalSystemCompletionRecordResponse,
    summary="Create final system completion record",
    description=(
        "Create a new OMNI final system completion record for the specified user. "
        "Final completion module confirming that OMNI Core, AGI Core, Infinite "
        "Memory, Security, Backup, Deployment and all validated modules are fully "
        "completed and ready."
    ),
)
async def create_omni_final_system_completion_record(
    user_id: str,
    request: OmniFinalSystemCompletionRecord,
) -> OmniFinalSystemCompletionRecordResponse:
    """Create and return a final system completion record."""
    if omni_final_system_completion.completion_id_exists(
        user_id,
        request.completion_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Final system completion record already exists",
        )

    record = omni_final_system_completion.create_record(user_id, request)
    return OmniFinalSystemCompletionRecordResponse.from_record(record)


@router.get(
    "/omni_final_system_completion/{user_id}",
    response_model=OmniFinalSystemCompletionEngineResponse,
    summary="Get all final system completion records",
    description=(
        "Return all OMNI final system completion records saved by the specified user. "
        "Final completion module confirming that OMNI Core, AGI Core, Infinite "
        "Memory, Security, Backup, Deployment and all validated modules are fully "
        "completed and ready."
    ),
)
async def get_omni_final_system_completion_records(
    user_id: str,
) -> OmniFinalSystemCompletionEngineResponse:
    """Return all final system completion records for a user."""
    records = omni_final_system_completion.get_records(user_id)
    return OmniFinalSystemCompletionEngineResponse(
        user_id=user_id,
        omni_final_system_completion_records=[
            OmniFinalSystemCompletionRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_final_system_completion/{user_id}/{completion_id}",
    response_model=OmniFinalSystemCompletionRecordResponse,
    summary="Get one final system completion record",
    description="Return one final system completion record identified by completion ID.",
)
async def get_omni_final_system_completion_record(
    user_id: str,
    completion_id: str,
) -> OmniFinalSystemCompletionRecordResponse:
    """Return a single final system completion record by ID."""
    decoded_id = parse_path_completion_id(completion_id)
    record = omni_final_system_completion.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final system completion record not found",
        )

    return OmniFinalSystemCompletionRecordResponse.from_record(record)


@router.put(
    "/omni_final_system_completion/{user_id}/{completion_id}",
    response_model=OmniFinalSystemCompletionRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update final system completion record",
    description="Replace an existing final system completion record with updated data.",
)
async def update_omni_final_system_completion_record(
    user_id: str,
    completion_id: str,
    request: OmniFinalSystemCompletionRecord,
) -> OmniFinalSystemCompletionRecordResponse:
    """Update and return a final system completion record."""
    decoded_id = parse_path_completion_id(completion_id)

    if normalize_completion_id(request.completion_id) != normalize_completion_id(
        decoded_id,
    ):
        if omni_final_system_completion.completion_id_exists(
            user_id,
            request.completion_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Final system completion record already exists",
            )

    record = omni_final_system_completion.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final system completion record not found",
        )

    return OmniFinalSystemCompletionRecordResponse.from_record(record)


@router.delete(
    "/omni_final_system_completion/{user_id}/{completion_id}",
    response_model=OmniFinalSystemCompletionRecordResponse,
    summary="Delete final system completion record",
    description="Delete a final system completion record and return the removed record.",
)
async def delete_omni_final_system_completion_record(
    user_id: str,
    completion_id: str,
) -> OmniFinalSystemCompletionRecordResponse:
    """Delete a final system completion record and return the deleted item."""
    decoded_id = parse_path_completion_id(completion_id)
    record = omni_final_system_completion.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final system completion record not found",
        )

    return OmniFinalSystemCompletionRecordResponse.from_record(record)
