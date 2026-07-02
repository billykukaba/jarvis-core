"""Pydantic schemas for the Jarvis Unified Voice System."""

from pydantic import BaseModel, ConfigDict, Field


class JarvisUnifiedVoiceRecord(BaseModel):
    """Jarvis unified voice system record stored for a user."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "voice_system_id": "voice_system_001",
                    "system_name": "Jarvis Unified Voice System",
                    "connected_voice_modules": [
                        "speech_to_text_agent",
                        "text_to_speech_agent",
                        "voice_emotion_mappings",
                        "voice_personalities",
                    ],
                    "wake_word": "jarvis",
                    "primary_language": "en-US",
                    "voice_profile": "jarvis_default",
                    "conversation_mode": "real_time",
                    "confidence_score": 91,
                    "status": "active",
                    "progress_percentage": 80,
                    "created_at": "2026-06-05T05:00:00",
                    "updated_at": "2026-06-05T05:10:00",
                }
            ]
        }
    )

    voice_system_id: str = Field(
        min_length=1,
        description="Unique unified voice system record identifier",
        examples=["voice_system_001"],
    )
    system_name: str = Field(
        min_length=1,
        description="Name of the unified voice system",
        examples=["Jarvis Unified Voice System"],
    )
    connected_voice_modules: list[str] = Field(
        min_length=1,
        description="Voice modules connected to the unified voice system",
        examples=[
            [
                "speech_to_text_agent",
                "text_to_speech_agent",
                "voice_emotion_mappings",
                "voice_personalities",
            ]
        ],
    )
    wake_word: str = Field(
        min_length=1,
        description="Wake word used to activate the voice system",
        examples=["jarvis"],
    )
    primary_language: str = Field(
        min_length=1,
        description="Primary language used by the voice system",
        examples=["en-US"],
    )
    voice_profile: str = Field(
        min_length=1,
        description="Voice profile used for speech synthesis",
        examples=["jarvis_default"],
    )
    conversation_mode: str = Field(
        min_length=1,
        description="Conversation mode used by the voice system",
        examples=["real_time"],
    )
    confidence_score: int = Field(
        ge=0,
        le=100,
        description="Confidence score of the unified voice system",
        examples=[91],
    )
    status: str = Field(
        min_length=1,
        description="Current unified voice system record status",
        examples=["active"],
    )
    progress_percentage: int = Field(
        ge=0,
        le=100,
        description="Unified voice system record progress percentage",
        examples=[80],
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


class JarvisUnifiedVoiceRecordResponse(BaseModel):
    """Jarvis unified voice system record returned by the API."""

    voice_system_id: str
    system_name: str
    connected_voice_modules: list[str]
    wake_word: str
    primary_language: str
    voice_profile: str
    conversation_mode: str
    confidence_score: int
    status: str
    progress_percentage: int
    created_at: str
    updated_at: str

    @classmethod
    def from_record(
        cls,
        record: JarvisUnifiedVoiceRecord,
    ) -> "JarvisUnifiedVoiceRecordResponse":
        """Build an API response from a stored unified voice system record."""
        return cls(
            voice_system_id=record.voice_system_id,
            system_name=record.system_name,
            connected_voice_modules=record.connected_voice_modules,
            wake_word=record.wake_word,
            primary_language=record.primary_language,
            voice_profile=record.voice_profile,
            conversation_mode=record.conversation_mode,
            confidence_score=record.confidence_score,
            status=record.status,
            progress_percentage=record.progress_percentage,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


class JarvisUnifiedVoiceSystemEngineResponse(BaseModel):
    """All Jarvis unified voice system records for one user."""

    user_id: str
    jarvis_unified_voice_system_records: list[JarvisUnifiedVoiceRecordResponse]
