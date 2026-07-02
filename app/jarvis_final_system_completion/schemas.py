"""Pydantic schemas for the Jarvis Final System Completion."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisFinalSystemCompletionRecord(BaseModel):
    """Jarvis final system completion record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "completion_id": "completion_001",
                    "system_name": "Jarvis Core Final System",
                    "completed_modules_count": 120,
                    "total_modules_count": 120,
                    "final_status": "fully_completed",
                    "connected_final_modules": [
                        "jarvis_agi_core",
                        "infinite_memory_engine",
                        "jarvis_core_final_integration",
                        "jarvis_backup_recovery_manager",
                        "jarvis_security_manager",
                        "jarvis_deployment_manager",
                    ],
                    "readiness_level": 98,
                    "deployment_ready": True,
                    "security_ready": True,
                    "backup_ready": True,
                    "infinite_memory_ready": True,
                    "confidence_score": 96,
                    "status": "active",
                    "progress_percentage": 100,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    completion_id: str = Field(
        min_length=1,
        description="Unique final system completion record identifier",
        examples=["completion_001"],
    )
    system_name: str = Field(
        min_length=1,
        description="Name of the completed Jarvis system",
        examples=["Jarvis Core Final System"],
    )
    completed_modules_count: int = Field(
        ge=0,
        description="Number of completed modules in the system",
        examples=[120],
    )
    total_modules_count: int = Field(
        ge=0,
        description="Total number of modules in the system",
        examples=[120],
    )
    final_status: str = Field(
        min_length=1,
        description="Final completion status of the Jarvis system",
        examples=["fully_completed"],
    )
    connected_final_modules: list[str] = Field(
        min_length=1,
        description="Final modules connected and validated in the system",
        examples=[
            [
                "jarvis_agi_core",
                "infinite_memory_engine",
                "jarvis_core_final_integration",
                "jarvis_backup_recovery_manager",
                "jarvis_security_manager",
                "jarvis_deployment_manager",
            ]
        ],
    )
    readiness_level: int = Field(
        ge=0,
        le=100,
        description="Overall readiness level of the completed system",
        examples=[98],
    )
    deployment_ready: bool = Field(
        description="Whether the system is ready for deployment",
        examples=[True],
    )
    security_ready: bool = Field(
        description="Whether security modules are fully ready",
        examples=[True],
    )
    backup_ready: bool = Field(
        description="Whether backup and recovery modules are fully ready",
        examples=[True],
    )
    infinite_memory_ready: bool = Field(
        description="Whether infinite memory is fully ready",
        examples=[True],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the final system completion",
        examples=[96],
    )
    status: str = Field(
        min_length=1,
        description="Current final system completion record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Final system completion record progress percentage",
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


class JarvisFinalSystemCompletionRecordResponse(BaseModel):
    """Jarvis final system completion record returned by the API."""

    completion_id: str
    system_name: str
    completed_modules_count: int
    total_modules_count: int
    final_status: str
    connected_final_modules: list[str]
    readiness_level: int
    deployment_ready: bool
    security_ready: bool
    backup_ready: bool
    infinite_memory_ready: bool
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisFinalSystemCompletionRecord,
    ) -> "JarvisFinalSystemCompletionRecordResponse":
        """Build an API response from a stored final system completion record."""
        return cls(
            completion_id=record.completion_id,
            system_name=record.system_name,
            completed_modules_count=record.completed_modules_count,
            total_modules_count=record.total_modules_count,
            final_status=record.final_status,
            connected_final_modules=record.connected_final_modules,
            readiness_level=record.readiness_level,
            deployment_ready=record.deployment_ready,
            security_ready=record.security_ready,
            backup_ready=record.backup_ready,
            infinite_memory_ready=record.infinite_memory_ready,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisFinalSystemCompletionEngineResponse(BaseModel):
    """All Jarvis final system completion records for one user."""

    user_id: str
    jarvis_final_system_completion_records: list[
        JarvisFinalSystemCompletionRecordResponse
    ]
