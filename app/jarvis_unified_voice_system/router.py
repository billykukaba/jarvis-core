"""FastAPI routes for the Jarvis Unified Voice System.

Unifies all Jarvis voice technologies including speech recognition, speech
synthesis, wake word detection, speaker recognition and real-time voice
conversations.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_unified_voice_system.jarvis_unified_voice_system_engine import (
    normalize_voice_system_id,
)
from app.jarvis_unified_voice_system.schemas import (
    JarvisUnifiedVoiceRecord,
    JarvisUnifiedVoiceRecordResponse,
    JarvisUnifiedVoiceSystemEngineResponse,
)
from app.services.engine_registry import jarvis_unified_voice_system

router = APIRouter(tags=["Jarvis Unified Voice System"])


def parse_path_voice_system_id(voice_system_id: str) -> str:
    """Decode URL path voice system IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(voice_system_id.replace("+", " "))


@router.post(
    "/jarvis_unified_voice_system/{user_id}",
    response_model=JarvisUnifiedVoiceRecordResponse,
    summary="Create unified voice system record",
    description=(
        "Create a new unified voice system record for the specified user. "
        "Unifies all Jarvis voice technologies including speech recognition, "
        "speech synthesis, wake word detection, speaker recognition and real-time "
        "voice conversations."
    ),
)
async def create_jarvis_unified_voice_system_record(
    user_id: str,
    request: JarvisUnifiedVoiceRecord,
) -> JarvisUnifiedVoiceRecordResponse:
    """Create and return a unified voice system record."""
    if jarvis_unified_voice_system.voice_system_id_exists(
        user_id,
        request.voice_system_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unified voice system record already exists",
        )

    record = jarvis_unified_voice_system.create_record(user_id, request)
    return JarvisUnifiedVoiceRecordResponse.from_record(record)


@router.get(
    "/jarvis_unified_voice_system/{user_id}",
    response_model=JarvisUnifiedVoiceSystemEngineResponse,
    summary="Get all unified voice system records",
    description=(
        "Return all unified voice system records saved by the specified user. "
        "Unifies all Jarvis voice technologies including speech recognition, "
        "speech synthesis, wake word detection, speaker recognition and real-time "
        "voice conversations."
    ),
)
async def get_jarvis_unified_voice_system_records(
    user_id: str,
) -> JarvisUnifiedVoiceSystemEngineResponse:
    """Return all unified voice system records for a user."""
    records = jarvis_unified_voice_system.get_records(user_id)
    return JarvisUnifiedVoiceSystemEngineResponse(
        user_id=user_id,
        jarvis_unified_voice_system_records=[
            JarvisUnifiedVoiceRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_unified_voice_system/{user_id}/{voice_system_id}",
    response_model=JarvisUnifiedVoiceRecordResponse,
    summary="Get one unified voice system record",
    description="Return one unified voice system record identified by voice system ID.",
)
async def get_jarvis_unified_voice_system_record(
    user_id: str,
    voice_system_id: str,
) -> JarvisUnifiedVoiceRecordResponse:
    """Return a single unified voice system record by ID."""
    decoded_id = parse_path_voice_system_id(voice_system_id)
    record = jarvis_unified_voice_system.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified voice system record not found",
        )

    return JarvisUnifiedVoiceRecordResponse.from_record(record)


@router.put(
    "/jarvis_unified_voice_system/{user_id}/{voice_system_id}",
    response_model=JarvisUnifiedVoiceRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update unified voice system record",
    description="Replace an existing unified voice system record with updated data.",
)
async def update_jarvis_unified_voice_system_record(
    user_id: str,
    voice_system_id: str,
    request: JarvisUnifiedVoiceRecord,
) -> JarvisUnifiedVoiceRecordResponse:
    """Update and return a unified voice system record."""
    decoded_id = parse_path_voice_system_id(voice_system_id)

    if normalize_voice_system_id(
        request.voice_system_id,
    ) != normalize_voice_system_id(decoded_id):
        if jarvis_unified_voice_system.voice_system_id_exists(
            user_id,
            request.voice_system_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unified voice system record already exists",
            )

    record = jarvis_unified_voice_system.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified voice system record not found",
        )

    return JarvisUnifiedVoiceRecordResponse.from_record(record)


@router.delete(
    "/jarvis_unified_voice_system/{user_id}/{voice_system_id}",
    response_model=JarvisUnifiedVoiceRecordResponse,
    summary="Delete unified voice system record",
    description="Delete a unified voice system record and return the removed record.",
)
async def delete_jarvis_unified_voice_system_record(
    user_id: str,
    voice_system_id: str,
) -> JarvisUnifiedVoiceRecordResponse:
    """Delete a unified voice system record and return the deleted item."""
    decoded_id = parse_path_voice_system_id(voice_system_id)
    record = jarvis_unified_voice_system.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified voice system record not found",
        )

    return JarvisUnifiedVoiceRecordResponse.from_record(record)
