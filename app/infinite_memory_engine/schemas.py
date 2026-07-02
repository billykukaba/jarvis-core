"""Pydantic schemas for the Infinite Memory Engine."""

from pydantic import BaseModel, ConfigDict, Field


class InfiniteMemoryRecord(BaseModel):
    """Infinite memory record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "infinite_memory_id": "infinite_memory_001",
                    "memory_title": "MIT AI Startup Goal",
                    "memory_type": "long_term_fact",
                    "memory_content": (
                        "User plans to build an AI startup before attending MIT."
                    ),
                    "related_entities": ["MIT", "AI startup", "Billy"],
                    "related_projects": ["jarvis_core", "mit_application"],
                    "importance_score": 95,
                    "retention_policy": "permanent",
                    "retrieval_strategy": "semantic_context_match",
                    "backup_status": "backed_up",
                    "confidence_score": 92,
                    "status": "active",
                    "progress_percentage": 88,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    infinite_memory_id: str = Field(
        min_length=1,
        description="Unique infinite memory record identifier",
        examples=["infinite_memory_001"],
    )
    memory_title: str = Field(
        min_length=1,
        description="Title of the infinite memory record",
        examples=["MIT AI Startup Goal"],
    )
    memory_type: str = Field(
        min_length=1,
        description="Type of infinite memory stored",
        examples=["long_term_fact"],
    )
    memory_content: str = Field(
        min_length=1,
        description="Content of the infinite memory record",
        examples=["User plans to build an AI startup before attending MIT."],
    )
    related_entities: list[str] = Field(
        min_length=1,
        description="Entities related to this memory",
        examples=[["MIT", "AI startup", "Billy"]],
    )
    related_projects: list[str] = Field(
        min_length=1,
        description="Projects related to this memory",
        examples=[["jarvis_core", "mit_application"]],
    )
    importance_score: int = Field(
        ge=0,
        le=100,
        description="Importance score of the infinite memory record",
        examples=[95],
    )
    retention_policy: str = Field(
        min_length=1,
        description="Retention policy for the memory",
        examples=["permanent"],
    )
    retrieval_strategy: str = Field(
        min_length=1,
        description="Strategy used to retrieve this memory",
        examples=["semantic_context_match"],
    )
    backup_status: str = Field(
        min_length=1,
        description="Backup status of the memory record",
        examples=["backed_up"],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the infinite memory record",
        examples=[92],
    )
    status: str = Field(
        min_length=1,
        description="Current infinite memory record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Infinite memory record progress percentage",
        examples=[88],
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


class InfiniteMemoryRecordResponse(BaseModel):
    """Infinite memory record returned by the API."""

    infinite_memory_id: str
    memory_title: str
    memory_type: str
    memory_content: str
    related_entities: list[str]
    related_projects: list[str]
    importance_score: int
    retention_policy: str
    retrieval_strategy: str
    backup_status: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: InfiniteMemoryRecord,
    ) -> "InfiniteMemoryRecordResponse":
        """Build an API response from a stored infinite memory record."""
        return cls(
            infinite_memory_id=record.infinite_memory_id,
            memory_title=record.memory_title,
            memory_type=record.memory_type,
            memory_content=record.memory_content,
            related_entities=record.related_entities,
            related_projects=record.related_projects,
            importance_score=record.importance_score,
            retention_policy=record.retention_policy,
            retrieval_strategy=record.retrieval_strategy,
            backup_status=record.backup_status,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class InfiniteMemoryEngineResponse(BaseModel):
    """All infinite memory records for one user."""

    user_id: str
    infinite_memory_records: list[InfiniteMemoryRecordResponse]
