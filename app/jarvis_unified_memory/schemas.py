"""Pydantic schemas for the Jarvis Unified Memory."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisUnifiedMemoryRecord(BaseModel):
    """Jarvis unified memory record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "unified_memory_id": "unified_memory_001",
                    "memory_sources": [
                        "long_term_memory",
                        "context_fusion_engine",
                        "personal_knowledge_base_agent",
                        "user_timeline_engine",
                    ],
                    "memory_summary": (
                        "User Billy is building Jarvis Core with multiple "
                        "intelligence engines and active development goals."
                    ),
                    "important_facts": [
                        "Primary project is jarvis_core",
                        "Prefers private beta launch strategy",
                        "Uses FastAPI for backend services",
                    ],
                    "related_projects": [
                        "jarvis_core",
                        "agi_orchestrator",
                    ],
                    "retrieval_strategy": "importance_weighted_hybrid",
                    "importance_score": 90,
                    "confidence_score": 86,
                    "status": "active",
                    "progress_percentage": 75,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    unified_memory_id: str = Field(
        min_length=1,
        description="Unique unified memory record identifier",
        examples=["unified_memory_001"],
    )
    memory_sources: list[str] = Field(
        min_length=1,
        description="Memory sources unified into this record",
        examples=[
            [
                "long_term_memory",
                "context_fusion_engine",
                "personal_knowledge_base_agent",
                "user_timeline_engine",
            ]
        ],
    )
    memory_summary: str = Field(
        min_length=1,
        description="Summary of unified memory content",
        examples=[
            "User Billy is building Jarvis Core with multiple "
            "intelligence engines and active development goals."
        ],
    )
    important_facts: list[str] = Field(
        min_length=1,
        description="Important facts extracted from unified memory",
        examples=[
            [
                "Primary project is jarvis_core",
                "Prefers private beta launch strategy",
                "Uses FastAPI for backend services",
            ]
        ],
    )
    related_projects: list[str] = Field(
        min_length=1,
        description="Projects related to the unified memory record",
        examples=[["jarvis_core", "agi_orchestrator"]],
    )
    retrieval_strategy: str = Field(
        min_length=1,
        description="Strategy used to retrieve unified memory",
        examples=["importance_weighted_hybrid"],
    )
    importance_score: int = Field(
        ge=0,
        le=100,
        description="Importance score of the unified memory record",
        examples=[90],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the unified memory record",
        examples=[86],
    )
    status: str = Field(
        min_length=1,
        description="Current unified memory record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Unified memory record progress percentage",
        examples=[75],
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


class JarvisUnifiedMemoryRecordResponse(BaseModel):
    """Jarvis unified memory record returned by the API."""

    unified_memory_id: str
    memory_sources: list[str]
    memory_summary: str
    important_facts: list[str]
    related_projects: list[str]
    retrieval_strategy: str
    importance_score: int
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisUnifiedMemoryRecord,
    ) -> "JarvisUnifiedMemoryRecordResponse":
        """Build an API response from a stored unified memory record."""
        return cls(
            unified_memory_id=record.unified_memory_id,
            memory_sources=record.memory_sources,
            memory_summary=record.memory_summary,
            important_facts=record.important_facts,
            related_projects=record.related_projects,
            retrieval_strategy=record.retrieval_strategy,
            importance_score=record.importance_score,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisUnifiedMemoryEngineResponse(BaseModel):
    """All Jarvis unified memory records for one user."""

    user_id: str
    jarvis_unified_memory_records: list[JarvisUnifiedMemoryRecordResponse]
