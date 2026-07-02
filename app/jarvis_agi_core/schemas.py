"""Pydantic schemas for the Jarvis AGI Core."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisAGICoreRecord(BaseModel):
    """Jarvis AGI core record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "agi_core_id": "agi_core_001",
                    "core_name": "Jarvis Central AGI Core",
                    "connected_modules": [
                        "general_ai_core",
                        "agi_orchestrator",
                        "jarvis_unified_memory",
                        "reasoning",
                        "planning",
                    ],
                    "reasoning_engine": "multi_step_reasoning",
                    "memory_engine": "jarvis_unified_memory",
                    "decision_engine": "decision",
                    "planning_engine": "planning",
                    "learning_engine": "meta_learning_engine",
                    "autonomy_level": 78,
                    "confidence_score": 92,
                    "status": "active",
                    "progress_percentage": 85,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    agi_core_id: str = Field(
        min_length=1,
        description="Unique Jarvis AGI core record identifier",
        examples=["agi_core_001"],
    )
    core_name: str = Field(
        min_length=1,
        description="Name of the Jarvis AGI core",
        examples=["Jarvis Central AGI Core"],
    )
    connected_modules: list[str] = Field(
        min_length=1,
        description="Modules connected to the Jarvis AGI core",
        examples=[
            [
                "general_ai_core",
                "agi_orchestrator",
                "jarvis_unified_memory",
                "reasoning",
                "planning",
            ]
        ],
    )
    reasoning_engine: str = Field(
        min_length=1,
        description="Reasoning engine used by the AGI core",
        examples=["multi_step_reasoning"],
    )
    memory_engine: str = Field(
        min_length=1,
        description="Memory engine used by the AGI core",
        examples=["jarvis_unified_memory"],
    )
    decision_engine: str = Field(
        min_length=1,
        description="Decision engine used by the AGI core",
        examples=["decision"],
    )
    planning_engine: str = Field(
        min_length=1,
        description="Planning engine used by the AGI core",
        examples=["planning"],
    )
    learning_engine: str = Field(
        min_length=1,
        description="Learning engine used by the AGI core",
        examples=["meta_learning_engine"],
    )
    autonomy_level: int = Field(
        ge=0,
        le=100,
        description="Autonomy level of the Jarvis AGI core",
        examples=[78],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the Jarvis AGI core",
        examples=[92],
    )
    status: str = Field(
        min_length=1,
        description="Current Jarvis AGI core record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Jarvis AGI core record progress percentage",
        examples=[85],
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


class JarvisAGICoreRecordResponse(BaseModel):
    """Jarvis AGI core record returned by the API."""

    agi_core_id: str
    core_name: str
    connected_modules: list[str]
    reasoning_engine: str
    memory_engine: str
    decision_engine: str
    planning_engine: str
    learning_engine: str
    autonomy_level: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(cls, record: JarvisAGICoreRecord) -> "JarvisAGICoreRecordResponse":
        """Build an API response from a stored Jarvis AGI core record."""
        return cls(
            agi_core_id=record.agi_core_id,
            core_name=record.core_name,
            connected_modules=record.connected_modules,
            reasoning_engine=record.reasoning_engine,
            memory_engine=record.memory_engine,
            decision_engine=record.decision_engine,
            planning_engine=record.planning_engine,
            learning_engine=record.learning_engine,
            autonomy_level=record.autonomy_level,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisAGICoreEngineResponse(BaseModel):
    """All Jarvis AGI core records for one user."""

    user_id: str
    agi_core_records: list[JarvisAGICoreRecordResponse]
