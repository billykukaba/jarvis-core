"""Pydantic schemas for the Strategic Thinking Engine."""

from pydantic import BaseModel, ConfigDict, Field


class StrategicThinkingRecord(BaseModel):
    """Strategic thinking record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "strategy_id": "strategy_001",
                    "strategy_goal": "Launch Jarvis Core MVP to early users",
                    "available_options": [
                        "private_beta_release",
                        "public_demo_release",
                        "internal_only_validation",
                    ],
                    "selected_strategy": "private_beta_release",
                    "risk_analysis": (
                        "Private beta limits exposure while gathering real user "
                        "feedback before a wider launch."
                    ),
                    "expected_outcome": (
                        "Validated MVP with feedback from 10-20 early users "
                        "within 30 days."
                    ),
                    "confidence_score": 84,
                    "status": "active",
                    "progress_percentage": 65,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    strategy_id: str = Field(
        min_length=1,
        description="Unique strategic thinking record identifier",
        examples=["strategy_001"],
    )
    strategy_goal: str = Field(
        min_length=1,
        description="Primary goal of the strategic thinking record",
        examples=["Launch Jarvis Core MVP to early users"],
    )
    available_options: list[str] = Field(
        min_length=1,
        description="Available strategic options under consideration",
        examples=[
            [
                "private_beta_release",
                "public_demo_release",
                "internal_only_validation",
            ]
        ],
    )
    selected_strategy: str = Field(
        min_length=1,
        description="Selected strategy from available options",
        examples=["private_beta_release"],
    )
    risk_analysis: str = Field(
        min_length=1,
        description="Risk analysis for the selected strategy",
        examples=[
            "Private beta limits exposure while gathering real user "
            "feedback before a wider launch."
        ],
    )
    expected_outcome: str = Field(
        min_length=1,
        description="Expected outcome of the selected strategy",
        examples=[
            "Validated MVP with feedback from 10-20 early users within 30 days."
        ],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the strategic thinking record",
        examples=[84],
    )
    status: str = Field(
        min_length=1,
        description="Current strategic thinking record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Strategic thinking record progress percentage",
        examples=[65],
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


class StrategicThinkingRecordResponse(BaseModel):
    """Strategic thinking record returned by the API."""

    strategy_id: str
    strategy_goal: str
    available_options: list[str]
    selected_strategy: str
    risk_analysis: str
    expected_outcome: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: StrategicThinkingRecord,
    ) -> "StrategicThinkingRecordResponse":
        """Build an API response from a stored strategic thinking record."""
        return cls(
            strategy_id=record.strategy_id,
            strategy_goal=record.strategy_goal,
            available_options=record.available_options,
            selected_strategy=record.selected_strategy,
            risk_analysis=record.risk_analysis,
            expected_outcome=record.expected_outcome,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class StrategicThinkingEngineResponse(BaseModel):
    """All strategic thinking records for one user."""

    user_id: str
    strategic_thinking_records: list[StrategicThinkingRecordResponse]
