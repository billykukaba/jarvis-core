"""Pydantic schemas for the AGI Orchestrator."""

from pydantic import BaseModel, ConfigDict, Field


class AGIOrchestratorRecord(BaseModel):
    """AGI orchestrator record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "orchestrator_id": "orchestrator_001",
                    "orchestrator_name": "Jarvis Unified AGI Orchestrator",
                    "connected_cores": [
                        "general_ai_core",
                        "system_intelligence_hub",
                        "meta_learning_engine",
                    ],
                    "active_agents": [
                        "research_agent",
                        "goal_execution_agent",
                        "browser_agent",
                    ],
                    "orchestration_strategy": "hierarchical_multi_agent_coordination",
                    "current_mission": (
                        "Coordinate intelligence cores and agents to complete "
                        "user goals autonomously."
                    ),
                    "autonomy_level": 78,
                    "confidence_score": 91,
                    "status": "active",
                    "progress_percentage": 72,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    orchestrator_id: str = Field(
        min_length=1,
        description="Unique AGI orchestrator record identifier",
        examples=["orchestrator_001"],
    )
    orchestrator_name: str = Field(
        min_length=1,
        description="Name of the AGI orchestrator",
        examples=["Jarvis Unified AGI Orchestrator"],
    )
    connected_cores: list[str] = Field(
        min_length=1,
        description="Intelligence cores connected to the orchestrator",
        examples=[
            [
                "general_ai_core",
                "system_intelligence_hub",
                "meta_learning_engine",
            ]
        ],
    )
    active_agents: list[str] = Field(
        min_length=1,
        description="Active agents managed by the orchestrator",
        examples=[
            [
                "research_agent",
                "goal_execution_agent",
                "browser_agent",
            ]
        ],
    )
    orchestration_strategy: str = Field(
        min_length=1,
        description="Strategy used to orchestrate cores and agents",
        examples=["hierarchical_multi_agent_coordination"],
    )
    current_mission: str = Field(
        min_length=1,
        description="Current mission assigned to the orchestrator",
        examples=[
            "Coordinate intelligence cores and agents to complete "
            "user goals autonomously."
        ],
    )
    autonomy_level: int = Field(
        ge=0,
        le=100,
        description="Autonomy level of the AGI orchestrator",
        examples=[78],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the AGI orchestrator",
        examples=[91],
    )
    status: str = Field(
        min_length=1,
        description="Current AGI orchestrator record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="AGI orchestrator record progress percentage",
        examples=[72],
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


class AGIOrchestratorRecordResponse(BaseModel):
    """AGI orchestrator record returned by the API."""

    orchestrator_id: str
    orchestrator_name: str
    connected_cores: list[str]
    active_agents: list[str]
    orchestration_strategy: str
    current_mission: str
    autonomy_level: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: AGIOrchestratorRecord,
    ) -> "AGIOrchestratorRecordResponse":
        """Build an API response from a stored AGI orchestrator record."""
        return cls(
            orchestrator_id=record.orchestrator_id,
            orchestrator_name=record.orchestrator_name,
            connected_cores=record.connected_cores,
            active_agents=record.active_agents,
            orchestration_strategy=record.orchestration_strategy,
            current_mission=record.current_mission,
            autonomy_level=record.autonomy_level,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class AGIOrchestratorEngineResponse(BaseModel):
    """All AGI orchestrator records for one user."""

    user_id: str
    agi_orchestrator_records: list[AGIOrchestratorRecordResponse]
