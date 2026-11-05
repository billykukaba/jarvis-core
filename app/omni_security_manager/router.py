"""FastAPI routes for the OMNI Security Manager.

Manages OMNI safety policies, permissions, risk levels, human approval
rules and security monitoring.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.omni_security_manager.omni_security_manager_engine import (
    normalize_security_id,
)
from app.omni_security_manager.schemas import (
    OmniSecurityManagerEngineResponse,
    OmniSecurityManagerRecord,
    OmniSecurityManagerRecordResponse,
)
from app.services.engine_registry import omni_security_manager

router = APIRouter(tags=["OMNI Security Manager"])


def parse_path_security_id(security_id: str) -> str:
    """Decode URL path security IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(security_id.replace("+", " "))


@router.post(
    "/omni_security_manager/{user_id}",
    response_model=OmniSecurityManagerRecordResponse,
    summary="Create security manager record",
    description=(
        "Create a new OMNI security manager record for the specified user. "
        "Manages OMNI safety policies, permissions, risk levels, human approval "
        "rules and security monitoring."
    ),
)
async def create_omni_security_manager_record(
    user_id: str,
    request: OmniSecurityManagerRecord,
) -> OmniSecurityManagerRecordResponse:
    """Create and return a security manager record."""
    if omni_security_manager.security_id_exists(user_id, request.security_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Security manager record already exists",
        )

    record = omni_security_manager.create_record(user_id, request)
    return OmniSecurityManagerRecordResponse.from_record(record)


@router.get(
    "/omni_security_manager/{user_id}",
    response_model=OmniSecurityManagerEngineResponse,
    summary="Get all security manager records",
    description=(
        "Return all OMNI security manager records saved by the specified user. "
        "Manages OMNI safety policies, permissions, risk levels, human approval "
        "rules and security monitoring."
    ),
)
async def get_omni_security_manager_records(
    user_id: str,
) -> OmniSecurityManagerEngineResponse:
    """Return all security manager records for a user."""
    records = omni_security_manager.get_records(user_id)
    return OmniSecurityManagerEngineResponse(
        user_id=user_id,
        omni_security_manager_records=[
            OmniSecurityManagerRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/omni_security_manager/{user_id}/{security_id}",
    response_model=OmniSecurityManagerRecordResponse,
    summary="Get one security manager record",
    description="Return one security manager record identified by security ID.",
)
async def get_omni_security_manager_record(
    user_id: str,
    security_id: str,
) -> OmniSecurityManagerRecordResponse:
    """Return a single security manager record by ID."""
    decoded_id = parse_path_security_id(security_id)
    record = omni_security_manager.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security manager record not found",
        )

    return OmniSecurityManagerRecordResponse.from_record(record)


@router.put(
    "/omni_security_manager/{user_id}/{security_id}",
    response_model=OmniSecurityManagerRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update security manager record",
    description="Replace an existing security manager record with updated data.",
)
async def update_omni_security_manager_record(
    user_id: str,
    security_id: str,
    request: OmniSecurityManagerRecord,
) -> OmniSecurityManagerRecordResponse:
    """Update and return a security manager record."""
    decoded_id = parse_path_security_id(security_id)

    if normalize_security_id(request.security_id) != normalize_security_id(
        decoded_id,
    ):
        if omni_security_manager.security_id_exists(user_id, request.security_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Security manager record already exists",
            )

    record = omni_security_manager.update_record(user_id, decoded_id, request)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security manager record not found",
        )

    return OmniSecurityManagerRecordResponse.from_record(record)


@router.delete(
    "/omni_security_manager/{user_id}/{security_id}",
    response_model=OmniSecurityManagerRecordResponse,
    summary="Delete security manager record",
    description="Delete a security manager record and return the removed record.",
)
async def delete_omni_security_manager_record(
    user_id: str,
    security_id: str,
) -> OmniSecurityManagerRecordResponse:
    """Delete a security manager record and return the deleted item."""
    decoded_id = parse_path_security_id(security_id)
    record = omni_security_manager.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security manager record not found",
        )

    return OmniSecurityManagerRecordResponse.from_record(record)
