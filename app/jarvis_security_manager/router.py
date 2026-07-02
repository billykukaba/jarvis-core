"""FastAPI routes for the Jarvis Security Manager.

Manages Jarvis safety policies, permissions, risk levels, human approval
rules and security monitoring.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_security_manager.jarvis_security_manager_engine import (
    normalize_security_id,
)
from app.jarvis_security_manager.schemas import (
    JarvisSecurityManagerEngineResponse,
    JarvisSecurityManagerRecord,
    JarvisSecurityManagerRecordResponse,
)
from app.services.engine_registry import jarvis_security_manager

router = APIRouter(tags=["Jarvis Security Manager"])


def parse_path_security_id(security_id: str) -> str:
    """Decode URL path security IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(security_id.replace("+", " "))


@router.post(
    "/jarvis_security_manager/{user_id}",
    response_model=JarvisSecurityManagerRecordResponse,
    summary="Create security manager record",
    description=(
        "Create a new Jarvis security manager record for the specified user. "
        "Manages Jarvis safety policies, permissions, risk levels, human approval "
        "rules and security monitoring."
    ),
)
async def create_jarvis_security_manager_record(
    user_id: str,
    request: JarvisSecurityManagerRecord,
) -> JarvisSecurityManagerRecordResponse:
    """Create and return a security manager record."""
    if jarvis_security_manager.security_id_exists(user_id, request.security_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Security manager record already exists",
        )

    record = jarvis_security_manager.create_record(user_id, request)
    return JarvisSecurityManagerRecordResponse.from_record(record)


@router.get(
    "/jarvis_security_manager/{user_id}",
    response_model=JarvisSecurityManagerEngineResponse,
    summary="Get all security manager records",
    description=(
        "Return all Jarvis security manager records saved by the specified user. "
        "Manages Jarvis safety policies, permissions, risk levels, human approval "
        "rules and security monitoring."
    ),
)
async def get_jarvis_security_manager_records(
    user_id: str,
) -> JarvisSecurityManagerEngineResponse:
    """Return all security manager records for a user."""
    records = jarvis_security_manager.get_records(user_id)
    return JarvisSecurityManagerEngineResponse(
        user_id=user_id,
        jarvis_security_manager_records=[
            JarvisSecurityManagerRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_security_manager/{user_id}/{security_id}",
    response_model=JarvisSecurityManagerRecordResponse,
    summary="Get one security manager record",
    description="Return one security manager record identified by security ID.",
)
async def get_jarvis_security_manager_record(
    user_id: str,
    security_id: str,
) -> JarvisSecurityManagerRecordResponse:
    """Return a single security manager record by ID."""
    decoded_id = parse_path_security_id(security_id)
    record = jarvis_security_manager.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security manager record not found",
        )

    return JarvisSecurityManagerRecordResponse.from_record(record)


@router.put(
    "/jarvis_security_manager/{user_id}/{security_id}",
    response_model=JarvisSecurityManagerRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update security manager record",
    description="Replace an existing security manager record with updated data.",
)
async def update_jarvis_security_manager_record(
    user_id: str,
    security_id: str,
    request: JarvisSecurityManagerRecord,
) -> JarvisSecurityManagerRecordResponse:
    """Update and return a security manager record."""
    decoded_id = parse_path_security_id(security_id)

    if normalize_security_id(request.security_id) != normalize_security_id(
        decoded_id,
    ):
        if jarvis_security_manager.security_id_exists(user_id, request.security_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Security manager record already exists",
            )

    record = jarvis_security_manager.update_record(user_id, decoded_id, request)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security manager record not found",
        )

    return JarvisSecurityManagerRecordResponse.from_record(record)


@router.delete(
    "/jarvis_security_manager/{user_id}/{security_id}",
    response_model=JarvisSecurityManagerRecordResponse,
    summary="Delete security manager record",
    description="Delete a security manager record and return the removed record.",
)
async def delete_jarvis_security_manager_record(
    user_id: str,
    security_id: str,
) -> JarvisSecurityManagerRecordResponse:
    """Delete a security manager record and return the deleted item."""
    decoded_id = parse_path_security_id(security_id)
    record = jarvis_security_manager.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Security manager record not found",
        )

    return JarvisSecurityManagerRecordResponse.from_record(record)
