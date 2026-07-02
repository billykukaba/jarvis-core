"""Pydantic schemas for the Knowledge Graph Engine."""

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeGraphRecord(BaseModel):
    """Knowledge graph record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "graph_id": "graph_001",
                    "source_node": "user_billy",
                    "target_node": "project_jarvis_core",
                    "relationship_type": "owns",
                    "relationship_description": (
                        "User Billy owns and leads the Jarvis Core project."
                    ),
                    "confidence_score": 95,
                    "importance_score": 88,
                    "status": "active",
                    "progress_percentage": 75,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    graph_id: str = Field(
        min_length=1,
        description="Unique knowledge graph record identifier",
        examples=["graph_001"],
    )
    source_node: str = Field(
        min_length=1,
        description="Source node in the knowledge graph relationship",
        examples=["user_billy"],
    )
    target_node: str = Field(
        min_length=1,
        description="Target node in the knowledge graph relationship",
        examples=["project_jarvis_core"],
    )
    relationship_type: str = Field(
        min_length=1,
        description="Type of relationship between source and target nodes",
        examples=["owns"],
    )
    relationship_description: str = Field(
        min_length=1,
        description="Description of the knowledge graph relationship",
        examples=["User Billy owns and leads the Jarvis Core project."],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the knowledge graph relationship",
        examples=[95],
    )
    importance_score: int = Field(
        ge=0,
        le=100,
        description="Importance score of the knowledge graph relationship",
        examples=[88],
    )
    status: str = Field(
        min_length=1,
        description="Current knowledge graph record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Knowledge graph record progress percentage",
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


class KnowledgeGraphRecordResponse(BaseModel):
    """Knowledge graph record returned by the API."""

    graph_id: str
    source_node: str
    target_node: str
    relationship_type: str
    relationship_description: str
    confidence_score: int
    importance_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: KnowledgeGraphRecord,
    ) -> "KnowledgeGraphRecordResponse":
        """Build an API response from a stored knowledge graph record."""
        return cls(
            graph_id=record.graph_id,
            source_node=record.source_node,
            target_node=record.target_node,
            relationship_type=record.relationship_type,
            relationship_description=record.relationship_description,
            confidence_score=record.confidence_score,
            importance_score=record.importance_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class KnowledgeGraphEngineResponse(BaseModel):
    """All knowledge graph records for one user."""

    user_id: str
    knowledge_graph_records: list[KnowledgeGraphRecordResponse]
