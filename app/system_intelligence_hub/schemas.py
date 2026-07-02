"""Pydantic schemas for the System Intelligence Hub."""

from pydantic import BaseModel, ConfigDict, Field


class SystemIntelligenceHubRecord(BaseModel):
    """System intelligence hub record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "hub_id": "hub_001",
                    "hub_name": "Jarvis Intelligence Coordination Hub",
                    "connected_systems": [
                        "general_ai_core",
                        "knowledge_graph_engine",
                        "context_fusion_engine",
                        "autonomous_action_engine",
                    ],
                    "coordination_strategy": "distributed_orchestration",
                    "system_status": "operational",
                    "intelligence_score": 88,
                    "autonomy_level": 70,
                    "confidence_score": 92,
                    "status": "active",
                    "progress_percentage": 85,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    hub_id: str = Field(
        min_length=1,
        description="Unique system intelligence hub record identifier",
        examples=["hub_001"],
    )
    hub_name: str = Field(
        min_length=1,
        description="Name of the system intelligence hub",
        examples=["Jarvis Intelligence Coordination Hub"],
    )
    connected_systems: list[str] = Field(
        min_length=1,
        description="Systems connected to the intelligence hub",
        examples=[
            [
                "general_ai_core",
                "knowledge_graph_engine",
                "context_fusion_engine",
                "autonomous_action_engine",
            ]
        ],
    )
    coordination_strategy: str = Field(
        min_length=1,
        description="Coordination strategy used by the intelligence hub",
        examples=["distributed_orchestration"],
    )
    system_status: str = Field(
        min_length=1,
        description="Operational status of connected systems",
        examples=["operational"],
    )
    intelligence_score: int = Field(
        ge=0,
        le=100,
        description="Intelligence score of the system intelligence hub",
        examples=[88],
    )
    autonomy_level: int = Field(
        ge=0,
        le=100,
        description="Autonomy level of the system intelligence hub",
        examples=[70],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the system intelligence hub",
        examples=[92],
    )
    status: str = Field(
        min_length=1,
        description="Current system intelligence hub record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="System intelligence hub record progress percentage",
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


class SystemIntelligenceHubRecordResponse(BaseModel):
    """System intelligence hub record returned by the API."""

    hub_id: str
    hub_name: str
    connected_systems: list[str]
    coordination_strategy: str
    system_status: str
    intelligence_score: int
    autonomy_level: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: SystemIntelligenceHubRecord,
    ) -> "SystemIntelligenceHubRecordResponse":
        """Build an API response from a stored system intelligence hub record."""
        return cls(
            hub_id=record.hub_id,
            hub_name=record.hub_name,
            connected_systems=record.connected_systems,
            coordination_strategy=record.coordination_strategy,
            system_status=record.system_status,
            intelligence_score=record.intelligence_score,
            autonomy_level=record.autonomy_level,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class SystemIntelligenceHubEngineResponse(BaseModel):
    """All system intelligence hub records for one user."""

    user_id: str
    system_intelligence_hub_records: list[SystemIntelligenceHubRecordResponse]
