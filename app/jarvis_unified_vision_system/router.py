"""FastAPI routes for the Jarvis Unified Vision System.

Unifies all Jarvis vision modules including image understanding, OCR, camera
analysis, screen analysis, face recognition, object detection and scene
understanding.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_unified_vision_system.jarvis_unified_vision_system_engine import (
    normalize_vision_system_id,
)
from app.jarvis_unified_vision_system.schemas import (
    JarvisUnifiedVisionRecord,
    JarvisUnifiedVisionRecordResponse,
    JarvisUnifiedVisionSystemEngineResponse,
)
from app.services.engine_registry import jarvis_unified_vision_system

router = APIRouter(tags=["Jarvis Unified Vision System"])


def parse_path_vision_system_id(vision_system_id: str) -> str:
    """Decode URL path vision system IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(vision_system_id.replace("+", " "))


@router.post(
    "/jarvis_unified_vision_system/{user_id}",
    response_model=JarvisUnifiedVisionRecordResponse,
    summary="Create unified vision system record",
    description=(
        "Create a new unified vision system record for the specified user. "
        "Unifies all Jarvis vision modules including image understanding, OCR, "
        "camera analysis, screen analysis, face recognition, object detection "
        "and scene understanding."
    ),
)
async def create_jarvis_unified_vision_system_record(
    user_id: str,
    request: JarvisUnifiedVisionRecord,
) -> JarvisUnifiedVisionRecordResponse:
    """Create and return a unified vision system record."""
    if jarvis_unified_vision_system.vision_system_id_exists(
        user_id,
        request.vision_system_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unified vision system record already exists",
        )

    record = jarvis_unified_vision_system.create_record(user_id, request)
    return JarvisUnifiedVisionRecordResponse.from_record(record)


@router.get(
    "/jarvis_unified_vision_system/{user_id}",
    response_model=JarvisUnifiedVisionSystemEngineResponse,
    summary="Get all unified vision system records",
    description=(
        "Return all unified vision system records saved by the specified user. "
        "Unifies all Jarvis vision modules including image understanding, OCR, "
        "camera analysis, screen analysis, face recognition, object detection "
        "and scene understanding."
    ),
)
async def get_jarvis_unified_vision_system_records(
    user_id: str,
) -> JarvisUnifiedVisionSystemEngineResponse:
    """Return all unified vision system records for a user."""
    records = jarvis_unified_vision_system.get_records(user_id)
    return JarvisUnifiedVisionSystemEngineResponse(
        user_id=user_id,
        jarvis_unified_vision_system_records=[
            JarvisUnifiedVisionRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_unified_vision_system/{user_id}/{vision_system_id}",
    response_model=JarvisUnifiedVisionRecordResponse,
    summary="Get one unified vision system record",
    description="Return one unified vision system record identified by vision system ID.",
)
async def get_jarvis_unified_vision_system_record(
    user_id: str,
    vision_system_id: str,
) -> JarvisUnifiedVisionRecordResponse:
    """Return a single unified vision system record by ID."""
    decoded_id = parse_path_vision_system_id(vision_system_id)
    record = jarvis_unified_vision_system.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified vision system record not found",
        )

    return JarvisUnifiedVisionRecordResponse.from_record(record)


@router.put(
    "/jarvis_unified_vision_system/{user_id}/{vision_system_id}",
    response_model=JarvisUnifiedVisionRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update unified vision system record",
    description="Replace an existing unified vision system record with updated data.",
)
async def update_jarvis_unified_vision_system_record(
    user_id: str,
    vision_system_id: str,
    request: JarvisUnifiedVisionRecord,
) -> JarvisUnifiedVisionRecordResponse:
    """Update and return a unified vision system record."""
    decoded_id = parse_path_vision_system_id(vision_system_id)

    if normalize_vision_system_id(
        request.vision_system_id,
    ) != normalize_vision_system_id(decoded_id):
        if jarvis_unified_vision_system.vision_system_id_exists(
            user_id,
            request.vision_system_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unified vision system record already exists",
            )

    record = jarvis_unified_vision_system.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified vision system record not found",
        )

    return JarvisUnifiedVisionRecordResponse.from_record(record)


@router.delete(
    "/jarvis_unified_vision_system/{user_id}/{vision_system_id}",
    response_model=JarvisUnifiedVisionRecordResponse,
    summary="Delete unified vision system record",
    description="Delete a unified vision system record and return the removed record.",
)
async def delete_jarvis_unified_vision_system_record(
    user_id: str,
    vision_system_id: str,
) -> JarvisUnifiedVisionRecordResponse:
    """Delete a unified vision system record and return the deleted item."""
    decoded_id = parse_path_vision_system_id(vision_system_id)
    record = jarvis_unified_vision_system.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified vision system record not found",
        )

    return JarvisUnifiedVisionRecordResponse.from_record(record)
