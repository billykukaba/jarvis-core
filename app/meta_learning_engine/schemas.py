"""Pydantic schemas for the Meta Learning Engine."""

from pydantic import BaseModel, ConfigDict, Field


class MetaLearningRecord(BaseModel):
    """Meta learning record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "meta_learning_id": "meta_learning_001",
                    "learning_domain": "conversation_intelligence",
                    "learning_strategy": "feedback_driven_refinement",
                    "observed_result": (
                        "Response quality improved after incorporating user "
                        "corrections into follow-up replies."
                    ),
                    "improvement_suggestion": (
                        "Increase correction capture frequency during active "
                        "chat sessions."
                    ),
                    "effectiveness_score": 82,
                    "confidence_score": 88,
                    "status": "active",
                    "progress_percentage": 70,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    meta_learning_id: str = Field(
        min_length=1,
        description="Unique meta learning record identifier",
        examples=["meta_learning_001"],
    )
    learning_domain: str = Field(
        min_length=1,
        description="Domain where learning was observed",
        examples=["conversation_intelligence"],
    )
    learning_strategy: str = Field(
        min_length=1,
        description="Learning strategy applied or evaluated",
        examples=["feedback_driven_refinement"],
    )
    observed_result: str = Field(
        min_length=1,
        description="Observed result from the learning strategy",
        examples=[
            "Response quality improved after incorporating user corrections "
            "into follow-up replies."
        ],
    )
    improvement_suggestion: str = Field(
        min_length=1,
        description="Suggested improvement for future learning adaptation",
        examples=[
            "Increase correction capture frequency during active chat sessions."
        ],
    )
    effectiveness_score: int = Field(
        ge=0,
        le=100,
        description="Effectiveness score of the learning strategy",
        examples=[82],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the meta learning record",
        examples=[88],
    )
    status: str = Field(
        min_length=1,
        description="Current meta learning record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Meta learning record progress percentage",
        examples=[70],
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


class MetaLearningRecordResponse(BaseModel):
    """Meta learning record returned by the API."""

    meta_learning_id: str
    learning_domain: str
    learning_strategy: str
    observed_result: str
    improvement_suggestion: str
    effectiveness_score: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: MetaLearningRecord,
    ) -> "MetaLearningRecordResponse":
        """Build an API response from a stored meta learning record."""
        return cls(
            meta_learning_id=record.meta_learning_id,
            learning_domain=record.learning_domain,
            learning_strategy=record.learning_strategy,
            observed_result=record.observed_result,
            improvement_suggestion=record.improvement_suggestion,
            effectiveness_score=record.effectiveness_score,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class MetaLearningEngineResponse(BaseModel):
    """All meta learning records for one user."""

    user_id: str
    meta_learning_records: list[MetaLearningRecordResponse]
