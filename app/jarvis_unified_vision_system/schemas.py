"""Pydantic schemas for the Jarvis Unified Vision System."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisUnifiedVisionRecord(BaseModel):
    """Jarvis unified vision system record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "vision_system_id": "vision_system_001",
                    "system_name": "Jarvis Unified Vision System",
                    "connected_vision_modules": [
                        "image_understanding_agent",
                        "scene_understanding_agent",
                        "object_detection_agent",
                        "face_recognition_agent",
                        "ocr_agent",
                        "camera_analysis_agent",
                        "screen_analysis_agent",
                    ],
                    "primary_visual_mode": "multi_modal_analysis",
                    "supported_inputs": [
                        "camera_stream",
                        "screen_capture",
                        "uploaded_image",
                    ],
                    "analysis_strategy": "layered_scene_to_object_pipeline",
                    "confidence_score": 88,
                    "status": "active",
                    "progress_percentage": 76,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    vision_system_id: str = Field(
        min_length=1,
        description="Unique unified vision system record identifier",
        examples=["vision_system_001"],
    )
    system_name: str = Field(
        min_length=1,
        description="Name of the unified vision system",
        examples=["Jarvis Unified Vision System"],
    )
    connected_vision_modules: list[str] = Field(
        min_length=1,
        description="Vision modules connected to the unified vision system",
        examples=[
            [
                "image_understanding_agent",
                "scene_understanding_agent",
                "object_detection_agent",
                "face_recognition_agent",
                "ocr_agent",
                "camera_analysis_agent",
                "screen_analysis_agent",
            ]
        ],
    )
    primary_visual_mode: str = Field(
        min_length=1,
        description="Primary visual analysis mode used by the vision system",
        examples=["multi_modal_analysis"],
    )
    supported_inputs: list[str] = Field(
        min_length=1,
        description="Supported visual input types for the vision system",
        examples=[
            [
                "camera_stream",
                "screen_capture",
                "uploaded_image",
            ]
        ],
    )
    analysis_strategy: str = Field(
        min_length=1,
        description="Analysis strategy used by the unified vision system",
        examples=["layered_scene_to_object_pipeline"],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the unified vision system",
        examples=[88],
    )
    status: str = Field(
        min_length=1,
        description="Current unified vision system record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Unified vision system record progress percentage",
        examples=[76],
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


class JarvisUnifiedVisionRecordResponse(BaseModel):
    """Jarvis unified vision system record returned by the API."""

    vision_system_id: str
    system_name: str
    connected_vision_modules: list[str]
    primary_visual_mode: str
    supported_inputs: list[str]
    analysis_strategy: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisUnifiedVisionRecord,
    ) -> "JarvisUnifiedVisionRecordResponse":
        """Build an API response from a stored unified vision system record."""
        return cls(
            vision_system_id=record.vision_system_id,
            system_name=record.system_name,
            connected_vision_modules=record.connected_vision_modules,
            primary_visual_mode=record.primary_visual_mode,
            supported_inputs=record.supported_inputs,
            analysis_strategy=record.analysis_strategy,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisUnifiedVisionSystemEngineResponse(BaseModel):
    """All Jarvis unified vision system records for one user."""

    user_id: str
    jarvis_unified_vision_system_records: list[JarvisUnifiedVisionRecordResponse]
