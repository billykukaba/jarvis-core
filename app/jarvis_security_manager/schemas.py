"""Pydantic schemas for the Jarvis Security Manager."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisSecurityManagerRecord(BaseModel):
    """Jarvis security manager record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "security_id": "security_001",
                    "security_policy_name": "Jarvis Autonomous Safety Policy",
                    "protected_modules": [
                        "jarvis_autonomous_core",
                        "jarvis_runtime_manager",
                        "jarvis_deployment_manager",
                    ],
                    "permission_level": "restricted",
                    "risk_level": 35,
                    "human_approval_required": True,
                    "security_status": "monitoring",
                    "detected_threats": [],
                    "recommended_action": "continue_with_human_oversight",
                    "confidence_score": 91,
                    "status": "active",
                    "progress_percentage": 82,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    security_id: str = Field(
        min_length=1,
        description="Unique security manager record identifier",
        examples=["security_001"],
    )
    security_policy_name: str = Field(
        min_length=1,
        description="Name of the Jarvis security policy",
        examples=["Jarvis Autonomous Safety Policy"],
    )
    protected_modules: list[str] = Field(
        min_length=1,
        description="Modules protected by this security policy",
        examples=[
            [
                "jarvis_autonomous_core",
                "jarvis_runtime_manager",
                "jarvis_deployment_manager",
            ]
        ],
    )
    permission_level: str = Field(
        min_length=1,
        description="Permission level enforced by the security policy",
        examples=["restricted"],
    )
    risk_level: int = Field(
        ge=0,
        le=100,
        description="Current risk level assessed by the security manager",
        examples=[35],
    )
    human_approval_required: bool = Field(
        description="Whether human approval is required for protected actions",
        examples=[True],
    )
    security_status: str = Field(
        min_length=1,
        description="Current security monitoring status",
        examples=["monitoring"],
    )
    detected_threats: list[str] = Field(
        description="Threats detected by the security manager",
        examples=[[]],
    )
    recommended_action: str = Field(
        min_length=1,
        description="Recommended action based on security assessment",
        examples=["continue_with_human_oversight"],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the security manager",
        examples=[91],
    )
    status: str = Field(
        min_length=1,
        description="Current security manager record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Security manager record progress percentage",
        examples=[82],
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


class JarvisSecurityManagerRecordResponse(BaseModel):
    """Jarvis security manager record returned by the API."""

    security_id: str
    security_policy_name: str
    protected_modules: list[str]
    permission_level: str
    risk_level: int
    human_approval_required: bool
    security_status: str
    detected_threats: list[str]
    recommended_action: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisSecurityManagerRecord,
    ) -> "JarvisSecurityManagerRecordResponse":
        """Build an API response from a stored security manager record."""
        return cls(
            security_id=record.security_id,
            security_policy_name=record.security_policy_name,
            protected_modules=record.protected_modules,
            permission_level=record.permission_level,
            risk_level=record.risk_level,
            human_approval_required=record.human_approval_required,
            security_status=record.security_status,
            detected_threats=record.detected_threats,
            recommended_action=record.recommended_action,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisSecurityManagerEngineResponse(BaseModel):
    """All Jarvis security manager records for one user."""

    user_id: str
    jarvis_security_manager_records: list[JarvisSecurityManagerRecordResponse]
