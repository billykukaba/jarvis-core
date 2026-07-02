"""FastAPI routes for the Jarvis Final System Completion.

Final completion module confirming that Jarvis Core, AGI Core, Infinite Memory,
Security, Backup, Deployment and all validated modules are fully completed
and ready.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_final_system_completion.jarvis_final_system_completion_engine import (
    normalize_completion_id,
)
from app.jarvis_final_system_completion.schemas import (
    JarvisFinalSystemCompletionEngineResponse,
    JarvisFinalSystemCompletionRecord,
    JarvisFinalSystemCompletionRecordResponse,
)
from app.services.engine_registry import jarvis_final_system_completion

router = APIRouter(tags=["Jarvis Final System Completion"])


def parse_path_completion_id(completion_id: str) -> str:
    """Decode URL path completion IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(completion_id.replace("+", " "))


@router.post(
    "/jarvis_final_system_completion/{user_id}",
    response_model=JarvisFinalSystemCompletionRecordResponse,
    summary="Create final system completion record",
    description=(
        "Create a new Jarvis final system completion record for the specified user. "
        "Final completion module confirming that Jarvis Core, AGI Core, Infinite "
        "Memory, Security, Backup, Deployment and all validated modules are fully "
        "completed and ready."
    ),
)
async def create_jarvis_final_system_completion_record(
    user_id: str,
    request: JarvisFinalSystemCompletionRecord,
) -> JarvisFinalSystemCompletionRecordResponse:
    """Create and return a final system completion record."""
    if jarvis_final_system_completion.completion_id_exists(
        user_id,
        request.completion_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Final system completion record already exists",
        )

    record = jarvis_final_system_completion.create_record(user_id, request)
    return JarvisFinalSystemCompletionRecordResponse.from_record(record)


@router.get(
    "/jarvis_final_system_completion/{user_id}",
    response_model=JarvisFinalSystemCompletionEngineResponse,
    summary="Get all final system completion records",
    description=(
        "Return all Jarvis final system completion records saved by the specified user. "
        "Final completion module confirming that Jarvis Core, AGI Core, Infinite "
        "Memory, Security, Backup, Deployment and all validated modules are fully "
        "completed and ready."
    ),
)
async def get_jarvis_final_system_completion_records(
    user_id: str,
) -> JarvisFinalSystemCompletionEngineResponse:
    """Return all final system completion records for a user."""
    records = jarvis_final_system_completion.get_records(user_id)
    return JarvisFinalSystemCompletionEngineResponse(
        user_id=user_id,
        jarvis_final_system_completion_records=[
            JarvisFinalSystemCompletionRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_final_system_completion/{user_id}/{completion_id}",
    response_model=JarvisFinalSystemCompletionRecordResponse,
    summary="Get one final system completion record",
    description="Return one final system completion record identified by completion ID.",
)
async def get_jarvis_final_system_completion_record(
    user_id: str,
    completion_id: str,
) -> JarvisFinalSystemCompletionRecordResponse:
    """Return a single final system completion record by ID."""
    decoded_id = parse_path_completion_id(completion_id)
    record = jarvis_final_system_completion.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final system completion record not found",
        )

    return JarvisFinalSystemCompletionRecordResponse.from_record(record)


@router.put(
    "/jarvis_final_system_completion/{user_id}/{completion_id}",
    response_model=JarvisFinalSystemCompletionRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update final system completion record",
    description="Replace an existing final system completion record with updated data.",
)
async def update_jarvis_final_system_completion_record(
    user_id: str,
    completion_id: str,
    request: JarvisFinalSystemCompletionRecord,
) -> JarvisFinalSystemCompletionRecordResponse:
    """Update and return a final system completion record."""
    decoded_id = parse_path_completion_id(completion_id)

    if normalize_completion_id(request.completion_id) != normalize_completion_id(
        decoded_id,
    ):
        if jarvis_final_system_completion.completion_id_exists(
            user_id,
            request.completion_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Final system completion record already exists",
            )

    record = jarvis_final_system_completion.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final system completion record not found",
        )

    return JarvisFinalSystemCompletionRecordResponse.from_record(record)


@router.delete(
    "/jarvis_final_system_completion/{user_id}/{completion_id}",
    response_model=JarvisFinalSystemCompletionRecordResponse,
    summary="Delete final system completion record",
    description="Delete a final system completion record and return the removed record.",
)
async def delete_jarvis_final_system_completion_record(
    user_id: str,
    completion_id: str,
) -> JarvisFinalSystemCompletionRecordResponse:
    """Delete a final system completion record and return the deleted item."""
    decoded_id = parse_path_completion_id(completion_id)
    record = jarvis_final_system_completion.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final system completion record not found",
        )

    return JarvisFinalSystemCompletionRecordResponse.from_record(record)
