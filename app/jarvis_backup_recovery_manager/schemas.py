"""Pydantic schemas for the Jarvis Backup Recovery Manager."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisBackupRecoveryRecord(BaseModel):
    """Jarvis backup recovery record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "backup_id": "backup_001",
                    "backup_name": "Jarvis Core Full Backup",
                    "backup_type": "full",
                    "included_modules": [
                        "jarvis_unified_memory",
                        "jarvis_runtime_manager",
                        "jarvis_deployment_manager",
                        "jarvis_security_manager",
                    ],
                    "backup_status": "completed",
                    "recovery_strategy": "point_in_time_restore",
                    "last_backup_date": "2026-06-05T04:00:00",
                    "restore_point": "2026-06-05T04:00:00",
                    "integrity_score": 97,
                    "confidence_score": 93,
                    "status": "active",
                    "progress_percentage": 100,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    backup_id: str = Field(
        min_length=1,
        description="Unique backup recovery record identifier",
        examples=["backup_001"],
    )
    backup_name: str = Field(
        min_length=1,
        description="Name of the Jarvis backup",
        examples=["Jarvis Core Full Backup"],
    )
    backup_type: str = Field(
        min_length=1,
        description="Type of backup performed",
        examples=["full"],
    )
    included_modules: list[str] = Field(
        min_length=1,
        description="Modules included in the backup",
        examples=[
            [
                "jarvis_unified_memory",
                "jarvis_runtime_manager",
                "jarvis_deployment_manager",
                "jarvis_security_manager",
            ]
        ],
    )
    backup_status: str = Field(
        min_length=1,
        description="Current backup status",
        examples=["completed"],
    )
    recovery_strategy: str = Field(
        min_length=1,
        description="Recovery strategy for restoring from this backup",
        examples=["point_in_time_restore"],
    )
    last_backup_date: str = Field(
        min_length=1,
        description="Timestamp of the last backup",
        examples=["2026-06-05T04:00:00"],
    )
    restore_point: str = Field(
        min_length=1,
        description="Restore point timestamp for recovery",
        examples=["2026-06-05T04:00:00"],
    )
    integrity_score: int = Field(
        ge=0,
        le=100,
        description="Integrity score of the backup",
        examples=[97],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the backup recovery manager",
        examples=[93],
    )
    status: str = Field(
        min_length=1,
        description="Current backup recovery record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Backup recovery record progress percentage",
        examples=[100],
    )
    created_at: str = Field(
        min_length=1,
        description="Record creation timestamp",
        examples=["2026-06-05T05:00:00"],
    )
    updated_at: str = Field(
        min_length=1,
        description="Record last update timestamp",
        examples=["2026-06-05T05:10:00"],
    )


class JarvisBackupRecoveryRecordResponse(BaseModel):
    """Jarvis backup recovery record returned by the API."""

    backup_id: str
    backup_name: str
    backup_type: str
    included_modules: list[str]
    backup_status: str
    recovery_strategy: str
    last_backup_date: str
    restore_point: str
    integrity_score: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisBackupRecoveryRecord,
    ) -> "JarvisBackupRecoveryRecordResponse":
        """Build an API response from a stored backup recovery record."""
        return cls(
            backup_id=record.backup_id,
            backup_name=record.backup_name,
            backup_type=record.backup_type,
            included_modules=record.included_modules,
            backup_status=record.backup_status,
            recovery_strategy=record.recovery_strategy,
            last_backup_date=record.last_backup_date,
            restore_point=record.restore_point,
            integrity_score=record.integrity_score,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisBackupRecoveryManagerEngineResponse(BaseModel):
    """All Jarvis backup recovery records for one user."""

    user_id: str
    jarvis_backup_recovery_manager_records: list[JarvisBackupRecoveryRecordResponse]
