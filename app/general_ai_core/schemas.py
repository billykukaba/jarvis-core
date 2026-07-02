"""Pydantic schemas for the General AI Core."""

from pydantic import BaseModel, ConfigDict, Field


class GeneralAICoreRecord(BaseModel):
    """General AI core record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "core_id": "core_001",
                    "core_name": "Jarvis Central Intelligence",
                    "core_purpose": (
                        "Coordinate reasoning, memory, context and autonomous "
                        "decision-making across Jarvis."
                    ),
                    "connected_engines": [
                        "context_fusion_engine",
                        "knowledge_graph_engine",
                        "autonomous_action_engine",
                    ],
                    "reasoning_mode": "multi_step",
                    "memory_mode": "hybrid",
                    "autonomy_level": 75,
                    "confidence_score": 90,
                    "status": "active",
                    "progress_percentage": 80,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    core_id: str = Field(
        min_length=1,
        description="Unique general AI core record identifier",
        examples=["core_001"],
    )
    core_name: str = Field(
        min_length=1,
        description="Name of the general AI core",
        examples=["Jarvis Central Intelligence"],
    )
    core_purpose: str = Field(
        min_length=1,
        description="Purpose of the general AI core",
        examples=[
            "Coordinate reasoning, memory, context and autonomous "
            "decision-making across Jarvis."
        ],
    )
    connected_engines: list[str] = Field(
        min_length=1,
        description="Engines connected to the general AI core",
        examples=[
            [
                "context_fusion_engine",
                "knowledge_graph_engine",
                "autonomous_action_engine",
            ]
        ],
    )
    reasoning_mode: str = Field(
        min_length=1,
        description="Reasoning mode used by the general AI core",
        examples=["multi_step"],
    )
    memory_mode: str = Field(
        min_length=1,
        description="Memory mode used by the general AI core",
        examples=["hybrid"],
    )
    autonomy_level: int = Field(
        ge=0,
        le=100,
        description="Autonomy level of the general AI core",
        examples=[75],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the general AI core",
        examples=[90],
    )
    status: str = Field(
        min_length=1,
        description="Current general AI core record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="General AI core record progress percentage",
        examples=[80],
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


class GeneralAICoreRecordResponse(BaseModel):
    """General AI core record returned by the API."""

    core_id: str
    core_name: str
    core_purpose: str
    connected_engines: list[str]
    reasoning_mode: str
    memory_mode: str
    autonomy_level: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: GeneralAICoreRecord,
    ) -> "GeneralAICoreRecordResponse":
        """Build an API response from a stored general AI core record."""
        return cls(
            core_id=record.core_id,
            core_name=record.core_name,
            core_purpose=record.core_purpose,
            connected_engines=record.connected_engines,
            reasoning_mode=record.reasoning_mode,
            memory_mode=record.memory_mode,
            autonomy_level=record.autonomy_level,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class GeneralAICoreEngineResponse(BaseModel):
    """All general AI core records for one user."""

    user_id: str
    general_ai_core_records: list[GeneralAICoreRecordResponse]
