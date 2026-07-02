"""FastAPI routes for the Jarvis Backup Recovery Manager.

Manages Jarvis backups, restore points, recovery strategies, integrity checks
and data protection.
"""

from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, status

from app.jarvis_backup_recovery_manager.jarvis_backup_recovery_manager_engine import (
    normalize_backup_id,
)
from app.jarvis_backup_recovery_manager.schemas import (
    JarvisBackupRecoveryManagerEngineResponse,
    JarvisBackupRecoveryRecord,
    JarvisBackupRecoveryRecordResponse,
)
from app.services.engine_registry import jarvis_backup_recovery_manager

router = APIRouter(tags=["Jarvis Backup Recovery Manager"])


def parse_path_backup_id(backup_id: str) -> str:
    """Decode URL path backup IDs so spaces work in GET, PUT, and DELETE."""
    return unquote(backup_id.replace("+", " "))


@router.post(
    "/jarvis_backup_recovery_manager/{user_id}",
    response_model=JarvisBackupRecoveryRecordResponse,
    summary="Create backup recovery record",
    description=(
        "Create a new Jarvis backup recovery record for the specified user. "
        "Manages Jarvis backups, restore points, recovery strategies, integrity "
        "checks and data protection."
    ),
)
async def create_jarvis_backup_recovery_manager_record(
    user_id: str,
    request: JarvisBackupRecoveryRecord,
) -> JarvisBackupRecoveryRecordResponse:
    """Create and return a backup recovery record."""
    if jarvis_backup_recovery_manager.backup_id_exists(user_id, request.backup_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Backup recovery record already exists",
        )

    record = jarvis_backup_recovery_manager.create_record(user_id, request)
    return JarvisBackupRecoveryRecordResponse.from_record(record)


@router.get(
    "/jarvis_backup_recovery_manager/{user_id}",
    response_model=JarvisBackupRecoveryManagerEngineResponse,
    summary="Get all backup recovery records",
    description=(
        "Return all Jarvis backup recovery records saved by the specified user. "
        "Manages Jarvis backups, restore points, recovery strategies, integrity "
        "checks and data protection."
    ),
)
async def get_jarvis_backup_recovery_manager_records(
    user_id: str,
) -> JarvisBackupRecoveryManagerEngineResponse:
    """Return all backup recovery records for a user."""
    records = jarvis_backup_recovery_manager.get_records(user_id)
    return JarvisBackupRecoveryManagerEngineResponse(
        user_id=user_id,
        jarvis_backup_recovery_manager_records=[
            JarvisBackupRecoveryRecordResponse.from_record(record)
            for record in records
        ],
    )


@router.get(
    "/jarvis_backup_recovery_manager/{user_id}/{backup_id}",
    response_model=JarvisBackupRecoveryRecordResponse,
    summary="Get one backup recovery record",
    description="Return one backup recovery record identified by backup ID.",
)
async def get_jarvis_backup_recovery_manager_record(
    user_id: str,
    backup_id: str,
) -> JarvisBackupRecoveryRecordResponse:
    """Return a single backup recovery record by ID."""
    decoded_id = parse_path_backup_id(backup_id)
    record = jarvis_backup_recovery_manager.get_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Backup recovery record not found",
        )

    return JarvisBackupRecoveryRecordResponse.from_record(record)


@router.put(
    "/jarvis_backup_recovery_manager/{user_id}/{backup_id}",
    response_model=JarvisBackupRecoveryRecordResponse,
    status_code=status.HTTP_200_OK,
    summary="Update backup recovery record",
    description="Replace an existing backup recovery record with updated data.",
)
async def update_jarvis_backup_recovery_manager_record(
    user_id: str,
    backup_id: str,
    request: JarvisBackupRecoveryRecord,
) -> JarvisBackupRecoveryRecordResponse:
    """Update and return a backup recovery record."""
    decoded_id = parse_path_backup_id(backup_id)

    if normalize_backup_id(request.backup_id) != normalize_backup_id(decoded_id):
        if jarvis_backup_recovery_manager.backup_id_exists(
            user_id,
            request.backup_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Backup recovery record already exists",
            )

    record = jarvis_backup_recovery_manager.update_record(
        user_id,
        decoded_id,
        request,
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Backup recovery record not found",
        )

    return JarvisBackupRecoveryRecordResponse.from_record(record)


@router.delete(
    "/jarvis_backup_recovery_manager/{user_id}/{backup_id}",
    response_model=JarvisBackupRecoveryRecordResponse,
    summary="Delete backup recovery record",
    description="Delete a backup recovery record and return the removed record.",
)
async def delete_jarvis_backup_recovery_manager_record(
    user_id: str,
    backup_id: str,
) -> JarvisBackupRecoveryRecordResponse:
    """Delete a backup recovery record and return the deleted item."""
    decoded_id = parse_path_backup_id(backup_id)
    record = jarvis_backup_recovery_manager.delete_record(user_id, decoded_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Backup recovery record not found",
        )

    return JarvisBackupRecoveryRecordResponse.from_record(record)
