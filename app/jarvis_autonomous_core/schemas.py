"""Pydantic schemas for the Jarvis Autonomous Core."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisAutonomousCoreRecord(BaseModel):
    """Jarvis autonomous core record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "autonomous_core_id": "autonomous_core_001",
                    "core_name": "Jarvis Autonomous Execution Core",
                    "current_mission": (
                        "Execute user goals through coordinated autonomous "
                        "agents with safety checks."
                    ),
                    "active_agents": [
                        "autonomous_action_engine",
                        "goal_execution_agent",
                        "research_agent",
                        "browser_agent",
                    ],
                    "decision_policy": "risk_weighted_autonomous_execution",
                    "autonomy_level": 72,
                    "human_approval_required": True,
                    "risk_assessment": (
                        "Medium risk actions require human approval before "
                        "execution."
                    ),
                    "confidence_score": 87,
                    "status": "active",
                    "progress_percentage": 68,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    autonomous_core_id: str = Field(
        min_length=1,
        description="Unique Jarvis autonomous core record identifier",
        examples=["autonomous_core_001"],
    )
    core_name: str = Field(
        min_length=1,
        description="Name of the Jarvis autonomous core",
        examples=["Jarvis Autonomous Execution Core"],
    )
    current_mission: str = Field(
        min_length=1,
        description="Current mission assigned to the autonomous core",
        examples=[
            "Execute user goals through coordinated autonomous agents "
            "with safety checks."
        ],
    )
    active_agents: list[str] = Field(
        min_length=1,
        description="Active agents coordinated by the autonomous core",
        examples=[
            [
                "autonomous_action_engine",
                "goal_execution_agent",
                "research_agent",
                "browser_agent",
            ]
        ],
    )
    decision_policy: str = Field(
        min_length=1,
        description="Autonomous decision policy used by the core",
        examples=["risk_weighted_autonomous_execution"],
    )
    autonomy_level: int = Field(
        ge=0,
        le=100,
        description="Autonomy level of the Jarvis autonomous core",
        examples=[72],
    )
    human_approval_required: bool = Field(
        description="Whether human approval is required before autonomous execution",
        examples=[True],
    )
    risk_assessment: str = Field(
        min_length=1,
        description="Risk assessment summary for the autonomous core",
        examples=[
            "Medium risk actions require human approval before execution."
        ],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the Jarvis autonomous core",
        examples=[87],
    )
    status: str = Field(
        min_length=1,
        description="Current Jarvis autonomous core record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Jarvis autonomous core record progress percentage",
        examples=[68],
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


class JarvisAutonomousCoreRecordResponse(BaseModel):
    """Jarvis autonomous core record returned by the API."""

    autonomous_core_id: str
    core_name: str
    current_mission: str
    active_agents: list[str]
    decision_policy: str
    autonomy_level: int
    human_approval_required: bool
    risk_assessment: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisAutonomousCoreRecord,
    ) -> "JarvisAutonomousCoreRecordResponse":
        """Build an API response from a stored Jarvis autonomous core record."""
        return cls(
            autonomous_core_id=record.autonomous_core_id,
            core_name=record.core_name,
            current_mission=record.current_mission,
            active_agents=record.active_agents,
            decision_policy=record.decision_policy,
            autonomy_level=record.autonomy_level,
            human_approval_required=record.human_approval_required,
            risk_assessment=record.risk_assessment,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisAutonomousCoreEngineResponse(BaseModel):
    """All Jarvis autonomous core records for one user."""

    user_id: str
    jarvis_autonomous_core_records: list[JarvisAutonomousCoreRecordResponse]
