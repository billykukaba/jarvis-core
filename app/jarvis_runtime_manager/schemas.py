"""Pydantic schemas for the Jarvis Runtime Manager."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisRuntimeManagerRecord(BaseModel):
    """Jarvis runtime manager record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "runtime_id": "runtime_001",
                    "runtime_name": "Jarvis Core Runtime",
                    "active_modules": [
                        "jarvis_agi_core",
                        "jarvis_autonomous_core",
                        "jarvis_core_final_integration",
                        "system_intelligence_hub",
                    ],
                    "running_services": [
                        "api_server",
                        "agent_coordinator",
                        "memory_sync",
                    ],
                    "runtime_status": "running",
                    "error_log": [],
                    "uptime_status": "stable",
                    "stability_score": 93,
                    "confidence_score": 90,
                    "status": "active",
                    "progress_percentage": 86,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    runtime_id: str = Field(
        min_length=1,
        description="Unique runtime manager record identifier",
        examples=["runtime_001"],
    )
    runtime_name: str = Field(
        min_length=1,
        description="Name of the Jarvis runtime manager",
        examples=["Jarvis Core Runtime"],
    )
    active_modules: list[str] = Field(
        min_length=1,
        description="Active modules managed by the runtime",
        examples=[
            [
                "jarvis_agi_core",
                "jarvis_autonomous_core",
                "jarvis_core_final_integration",
                "system_intelligence_hub",
            ]
        ],
    )
    running_services: list[str] = Field(
        min_length=1,
        description="Services currently running under the runtime",
        examples=[["api_server", "agent_coordinator", "memory_sync"]],
    )
    runtime_status: str = Field(
        min_length=1,
        description="Current runtime execution status",
        examples=["running"],
    )
    error_log: list[str] = Field(
        description="Runtime error log entries",
        examples=[[]],
    )
    uptime_status: str = Field(
        min_length=1,
        description="Runtime uptime status",
        examples=["stable"],
    )
    stability_score: int = Field(
        ge=0,
        le=100,
        description="System stability score of the runtime",
        examples=[93],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the runtime manager",
        examples=[90],
    )
    status: str = Field(
        min_length=1,
        description="Current runtime manager record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Runtime manager record progress percentage",
        examples=[86],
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


class JarvisRuntimeManagerRecordResponse(BaseModel):
    """Jarvis runtime manager record returned by the API."""

    runtime_id: str
    runtime_name: str
    active_modules: list[str]
    running_services: list[str]
    runtime_status: str
    error_log: list[str]
    uptime_status: str
    stability_score: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisRuntimeManagerRecord,
    ) -> "JarvisRuntimeManagerRecordResponse":
        """Build an API response from a stored runtime manager record."""
        return cls(
            runtime_id=record.runtime_id,
            runtime_name=record.runtime_name,
            active_modules=record.active_modules,
            running_services=record.running_services,
            runtime_status=record.runtime_status,
            error_log=record.error_log,
            uptime_status=record.uptime_status,
            stability_score=record.stability_score,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisRuntimeManagerEngineResponse(BaseModel):
    """All Jarvis runtime manager records for one user."""

    user_id: str
    jarvis_runtime_manager_records: list[JarvisRuntimeManagerRecordResponse]
