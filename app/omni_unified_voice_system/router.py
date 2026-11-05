"""FastAPI routes for the OMNI Unified Voice System.

Unifies all OMNI voice technologies including speech recognition, speech
synthesis, wake word detection, speaker recognition and real-time voice
conversations.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_unified_voice_system.omni_unified_voice_system_engine import (
    normalize_voice_system_id,
)
from app.omni_unified_voice_system.schemas import (
    OmniUnifiedVoiceRecord,
    OmniUnifiedVoiceRecordResponse,
    OmniUnifiedVoiceSystemEngineResponse,
)
from app.services.engine_registry import omni_unified_voice_system

router = APIRouter(tags=["OMNI Unified Voice System"])


def parse_path_voice_system_id(voice_system_id: str) -> str:
    """Decode URL path voice system IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(voice_system_id.replace("+", " "))


@router.post(
    "/omni_unified_voice_system/{user_id}",
    response_model=OmniUnifiedVoiceRecordResponse,
    summary="Create unified voice system record",
    description=(
        "Create a new unified voice system record for the specified user. "
        "Unifies all OMNI voice technologies including speech recognition, "
        "speech synthesis, wake word detection, speaker recognition and real-time "
        "voice conversations."
    ),
)
async def create_omni_unified_voice_system_record(
    user_id: str,
    request: OmniUnifiedVoiceRecord,
) -> OmniUnifiedVoiceRecordResponse:
    """Create and return a unified voice system record."""
    if omni_unified_voice_system.voice_system_id_exists(
        user_id,
        request.voice_system_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unified voice system record already exists",
        )

    record = omni_unified_voice_system.create_record(user_id, request)
    return OmniUnifiedVoiceRecordResponse.from_record(record)


@router.get(
    "/omni_unified_voice_system/{user_id}",
    response_model=OmniUnifiedVoiceSystemEngineResponse,
    summary="Get all unified voice system records",
    description=(
        "Return all unified voice system records saved by the specified user. "
        "Unifies all OMNI voice technologies including speech recognition, "
        "speech synthesis, wake word detection, speaker recognition and real-time "
        "voice conversations."
    ),
)
async def get_omni_unified_voice_system_records(
    user_id: str,
) -> OmniUnifiedVoiceSystemEngineResponse:
    """Return all unified voice system records for a user."""
    records = omni_unified_voice_system.get_records(user_id)
    return OmniUnifiedVoiceSystemEngineResponse(
        user_id=user_id,
        omni_unified_voice_system_records=[
            OmniUnifiedVoiceRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_unified_voice_system/{user_id}/{voice_system_id}",
    response_model=OmniUnifiedVoiceRecordResponse,
    summary="Get one unified voice system record",
    description="Return one unified voice system record identified by voice system ID.",
)
async def get_omni_unified_voice_system_record(
    user_id: str,
    voice_system_id: str,
) -> OmniUnifiedVoiceRecordResponse:
    """Return a single unified voice system record by ID."""
    decoded_id = parse_path_voice_system_id(voice_system_id)
    record = omni_unified_voice_system.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified voice system record not found",
        )

    return OmniUnifiedVoiceRecordResponse.from_record(record)


@router.put(
    "/omni_unified_voice_system/{user_id}/{voice_system_id}",
    response_model=OmniUnifiedVoiceRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update unified voice system record",
    description="Replace an existing unified voice system record with updated data.",
)
async def update_omni_unified_voice_system_record(
    user_id: str,
    voice_system_id: str,
    request: OmniUnifiedVoiceRecord,
) -> OmniUnifiedVoiceRecordResponse:
    """Update and return a unified voice system record."""
    decoded_id = parse_path_voice_system_id(voice_system_id)

    if normalize_voice_system_id(
        request.voice_system_id,
    ) != normalize_voice_system_id(decoded_id):
        if omni_unified_voice_system.voice_system_id_exists(
            user_id,
            request.voice_system_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unified voice system record already exists",
            )

    record = omni_unified_voice_system.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified voice system record not found",
        )

    return OmniUnifiedVoiceRecordResponse.from_record(record)


@router.delete(
    "/omni_unified_voice_system/{user_id}/{voice_system_id}",
    response_model=OmniUnifiedVoiceRecordResponse,
    summary="Delete unified voice system record",
    description="Delete a unified voice system record and return the removed record.",
)
async def delete_omni_unified_voice_system_record(
    user_id: str,
    voice_system_id: str,
) -> OmniUnifiedVoiceRecordResponse:
    """Delete a unified voice system record and return the deleted item."""
    decoded_id = parse_path_voice_system_id(voice_system_id)
    record = omni_unified_voice_system.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unified voice system record not found",
        )

    return OmniUnifiedVoiceRecordResponse.from_record(record)
