"""Pydantic schemas for the Jarvis Unified Agent Network."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisUnifiedAgentNetworkRecord(BaseModel):
    """Jarvis unified agent network record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "network_id": "network_001",
                    "network_name": "Jarvis Collaborative Agent Network",
                    "connected_agents": [
                        "speech_to_text_agent",
                        "vision_agent",
                        "browser_agent",
                        "research_agent",
                        "goal_execution_agent",
                    ],
                    "communication_protocol": "event_driven_message_bus",
                    "coordination_strategy": "leader_delegated_task_routing",
                    "leader_agent": "multi_agent_coordinator",
                    "network_status": "operational",
                    "confidence_score": 89,
                    "status": "active",
                    "progress_percentage": 74,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    network_id: str = Field(
        min_length=1,
        description="Unique unified agent network record identifier",
        examples=["network_001"],
    )
    network_name: str = Field(
        min_length=1,
        description="Name of the unified agent network",
        examples=["Jarvis Collaborative Agent Network"],
    )
    connected_agents: list[str] = Field(
        min_length=1,
        description="Agents connected to the unified agent network",
        examples=[
            [
                "speech_to_text_agent",
                "vision_agent",
                "browser_agent",
                "research_agent",
                "goal_execution_agent",
            ]
        ],
    )
    communication_protocol: str = Field(
        min_length=1,
        description="Communication protocol used by the agent network",
        examples=["event_driven_message_bus"],
    )
    coordination_strategy: str = Field(
        min_length=1,
        description="Coordination strategy used by the agent network",
        examples=["leader_delegated_task_routing"],
    )
    leader_agent: str = Field(
        min_length=1,
        description="Leader agent responsible for network coordination",
        examples=["multi_agent_coordinator"],
    )
    network_status: str = Field(
        min_length=1,
        description="Operational status of the agent network",
        examples=["operational"],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the unified agent network",
        examples=[89],
    )
    status: str = Field(
        min_length=1,
        description="Current unified agent network record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Unified agent network record progress percentage",
        examples=[74],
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


class JarvisUnifiedAgentNetworkRecordResponse(BaseModel):
    """Jarvis unified agent network record returned by the API."""

    network_id: str
    network_name: str
    connected_agents: list[str]
    communication_protocol: str
    coordination_strategy: str
    leader_agent: str
    network_status: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisUnifiedAgentNetworkRecord,
    ) -> "JarvisUnifiedAgentNetworkRecordResponse":
        """Build an API response from a stored unified agent network record."""
        return cls(
            network_id=record.network_id,
            network_name=record.network_name,
            connected_agents=record.connected_agents,
            communication_protocol=record.communication_protocol,
            coordination_strategy=record.coordination_strategy,
            leader_agent=record.leader_agent,
            network_status=record.network_status,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisUnifiedAgentNetworkEngineResponse(BaseModel):
    """All Jarvis unified agent network records for one user."""

    user_id: str
    jarvis_unified_agent_network_records: list[JarvisUnifiedAgentNetworkRecordResponse]
