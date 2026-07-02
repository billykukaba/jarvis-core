"""Pydantic schemas for the Jarvis Deployment Manager."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisDeploymentManagerRecord(BaseModel):
    """Jarvis deployment manager record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "deployment_id": "deployment_001",
                    "deployment_name": "Jarvis Production Deployment",
                    "environment": "production",
                    "backend_version": "0.1.0",
                    "deployed_services": [
                        "jarvis_core_api",
                        "agent_coordinator",
                        "memory_sync",
                        "voice_gateway",
                    ],
                    "deployment_status": "deployed",
                    "server_status": "online",
                    "error_log": [],
                    "readiness_score": 95,
                    "confidence_score": 92,
                    "status": "active",
                    "progress_percentage": 90,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    deployment_id: str = Field(
        min_length=1,
        description="Unique deployment manager record identifier",
        examples=["deployment_001"],
    )
    deployment_name: str = Field(
        min_length=1,
        description="Name of the Jarvis deployment",
        examples=["Jarvis Production Deployment"],
    )
    environment: str = Field(
        min_length=1,
        description="Deployment environment",
        examples=["production"],
    )
    backend_version: str = Field(
        min_length=1,
        description="Backend version deployed for this environment",
        examples=["0.1.0"],
    )
    deployed_services: list[str] = Field(
        min_length=1,
        description="Services deployed in this environment",
        examples=[
            [
                "jarvis_core_api",
                "agent_coordinator",
                "memory_sync",
                "voice_gateway",
            ]
        ],
    )
    deployment_status: str = Field(
        min_length=1,
        description="Current deployment status",
        examples=["deployed"],
    )
    server_status: str = Field(
        min_length=1,
        description="Current server status for the deployment",
        examples=["online"],
    )
    error_log: list[str] = Field(
        description="Deployment error log entries",
        examples=[[]],
    )
    readiness_score: int = Field(
        ge=0,
        le=100,
        description="Production readiness score of the deployment",
        examples=[95],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the deployment manager",
        examples=[92],
    )
    status: str = Field(
        min_length=1,
        description="Current deployment manager record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Deployment manager record progress percentage",
        examples=[90],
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


class JarvisDeploymentManagerRecordResponse(BaseModel):
    """Jarvis deployment manager record returned by the API."""

    deployment_id: str
    deployment_name: str
    environment: str
    backend_version: str
    deployed_services: list[str]
    deployment_status: str
    server_status: str
    error_log: list[str]
    readiness_score: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisDeploymentManagerRecord,
    ) -> "JarvisDeploymentManagerRecordResponse":
        """Build an API response from a stored deployment manager record."""
        return cls(
            deployment_id=record.deployment_id,
            deployment_name=record.deployment_name,
            environment=record.environment,
            backend_version=record.backend_version,
            deployed_services=record.deployed_services,
            deployment_status=record.deployment_status,
            server_status=record.server_status,
            error_log=record.error_log,
            readiness_score=record.readiness_score,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisDeploymentManagerEngineResponse(BaseModel):
    """All Jarvis deployment manager records for one user."""

    user_id: str
    jarvis_deployment_manager_records: list[JarvisDeploymentManagerRecordResponse]
