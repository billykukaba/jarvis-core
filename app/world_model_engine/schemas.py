"""Pydantic schemas for the World Model Engine."""

from pydantic import BaseModel, ConfigDict, Field


class WorldModelRecord(BaseModel):
    """World model record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "world_model_id": "world_model_001",
                    "environment_name": "Jarvis Development Workspace",
                    "known_entities": [
                        "user_billy",
                        "project_jarvis_core",
                        "system_intelligence_hub",
                    ],
                    "known_locations": [
                        "development_machine",
                        "local_network",
                        "cloud_staging",
                    ],
                    "active_situations": [
                        "active_development_session",
                        "server_running_locally",
                    ],
                    "world_summary": (
                        "Billy is developing Jarvis Core locally with multiple "
                        "intelligence engines connected and the API server running."
                    ),
                    "confidence_score": 87,
                    "status": "active",
                    "progress_percentage": 78,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    world_model_id: str = Field(
        min_length=1,
        description="Unique world model record identifier",
        examples=["world_model_001"],
    )
    environment_name: str = Field(
        min_length=1,
        description="Name of the environment represented by the world model",
        examples=["Jarvis Development Workspace"],
    )
    known_entities: list[str] = Field(
        min_length=1,
        description="Entities known within the world model",
        examples=[
            [
                "user_billy",
                "project_jarvis_core",
                "system_intelligence_hub",
            ]
        ],
    )
    known_locations: list[str] = Field(
        min_length=1,
        description="Locations known within the world model",
        examples=[
            [
                "development_machine",
                "local_network",
                "cloud_staging",
            ]
        ],
    )
    active_situations: list[str] = Field(
        min_length=1,
        description="Active situations tracked by the world model",
        examples=[
            [
                "active_development_session",
                "server_running_locally",
            ]
        ],
    )
    world_summary: str = Field(
        min_length=1,
        description="Summary of the current world model state",
        examples=[
            "Billy is developing Jarvis Core locally with multiple "
            "intelligence engines connected and the API server running."
        ],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the world model",
        examples=[87],
    )
    status: str = Field(
        min_length=1,
        description="Current world model record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="World model record progress percentage",
        examples=[78],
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


class WorldModelRecordResponse(BaseModel):
    """World model record returned by the API."""

    world_model_id: str
    environment_name: str
    known_entities: list[str]
    known_locations: list[str]
    active_situations: list[str]
    world_summary: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: WorldModelRecord,
    ) -> "WorldModelRecordResponse":
        """Build an API response from a stored world model record."""
        return cls(
            world_model_id=record.world_model_id,
            environment_name=record.environment_name,
            known_entities=record.known_entities,
            known_locations=record.known_locations,
            active_situations=record.active_situations,
            world_summary=record.world_summary,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class WorldModelEngineResponse(BaseModel):
    """All world model records for one user."""

    user_id: str
    world_model_records: list[WorldModelRecordResponse]
