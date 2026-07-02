"""Pydantic schemas for the Jarvis Core Final Integration."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisCoreFinalIntegrationRecord(BaseModel):
    """Jarvis core final integration record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "integration_id": "final_integration_001",
                    "integration_name": "Jarvis Core Final Integration Layer",
                    "connected_core_modules": [
                        "jarvis_agi_core",
                        "jarvis_autonomous_core",
                        "jarvis_unified_memory",
                        "jarvis_unified_brain",
                        "jarvis_unified_voice_system",
                        "jarvis_unified_vision_system",
                        "jarvis_unified_agent_network",
                    ],
                    "integration_strategy": "unified_core_orchestration",
                    "system_status": "fully_integrated",
                    "readiness_score": 94,
                    "confidence_score": 91,
                    "status": "active",
                    "progress_percentage": 88,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    integration_id: str = Field(
        min_length=1,
        description="Unique final integration record identifier",
        examples=["final_integration_001"],
    )
    integration_name: str = Field(
        min_length=1,
        description="Name of the final integration layer",
        examples=["Jarvis Core Final Integration Layer"],
    )
    connected_core_modules: list[str] = Field(
        min_length=1,
        description="Core modules connected by the final integration layer",
        examples=[
            [
                "jarvis_agi_core",
                "jarvis_autonomous_core",
                "jarvis_unified_memory",
                "jarvis_unified_brain",
                "jarvis_unified_voice_system",
                "jarvis_unified_vision_system",
                "jarvis_unified_agent_network",
            ]
        ],
    )
    integration_strategy: str = Field(
        min_length=1,
        description="Integration strategy used to connect Jarvis core modules",
        examples=["unified_core_orchestration"],
    )
    system_status: str = Field(
        min_length=1,
        description="Overall system integration status",
        examples=["fully_integrated"],
    )
    readiness_score: int = Field(
        ge=0,
        le=100,
        description="Readiness score of the final integration layer",
        examples=[94],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the final integration layer",
        examples=[91],
    )
    status: str = Field(
        min_length=1,
        description="Current final integration record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Final integration record progress percentage",
        examples=[88],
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


class JarvisCoreFinalIntegrationRecordResponse(BaseModel):
    """Jarvis core final integration record returned by the API."""

    integration_id: str
    integration_name: str
    connected_core_modules: list[str]
    integration_strategy: str
    system_status: str
    readiness_score: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisCoreFinalIntegrationRecord,
    ) -> "JarvisCoreFinalIntegrationRecordResponse":
        """Build an API response from a stored final integration record."""
        return cls(
            integration_id=record.integration_id,
            integration_name=record.integration_name,
            connected_core_modules=record.connected_core_modules,
            integration_strategy=record.integration_strategy,
            system_status=record.system_status,
            readiness_score=record.readiness_score,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisCoreFinalIntegrationEngineResponse(BaseModel):
    """All Jarvis core final integration records for one user."""

    user_id: str
    jarvis_core_final_integration_records: list[
        JarvisCoreFinalIntegrationRecordResponse
    ]
