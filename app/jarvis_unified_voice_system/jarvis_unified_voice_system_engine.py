"""Jarvis Unified Voice System with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_unified_voice_system.schemas import JarvisUnifiedVoiceRecord

# In-memory Jarvis unified voice system store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "voice_system_id": "voice_system_001",
#             "system_name": "Jarvis Unified Voice System",
#             "connected_voice_modules": [
#                 "speech_to_text_agent",
#                 "text_to_speech_agent",
#                 "voice_emotion_mappings",
#                 "voice_personalities",
#             ],
#             "wake_word": "jarvis",
#             "primary_language": "en-US",
#             "voice_profile": "jarvis_default",
#             "conversation_mode": "real_time",
#             "confidence_score": 91,
#             "status": "active",
#             "progress_percentage": 80,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_unified_voice_system_db: dict[str, list[JarvisUnifiedVoiceRecord]] = {}


def normalize_voice_system_id(voice_system_id: str) -> str:
    """Normalize a voice system ID for case-insensitive, whitespace-tolerant lookups."""
    return voice_system_id.strip().lower()


class JarvisUnifiedVoiceSystemEngine:
    """Manage Jarvis unified voice system records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def voice_system_id_exists(self, user_id: str, voice_system_id: str) -> bool:
        """Return True if a record for this voice system ID already exists."""
        with self._lock:
            return self._find_record_index(
                jarvis_unified_voice_system_db.get(user_id, []),
                voice_system_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: JarvisUnifiedVoiceRecord,
    ) -> JarvisUnifiedVoiceRecord:
        """Create and store a unified voice system record for the given user."""
        with self._lock:
            user_records = jarvis_unified_voice_system_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisUnifiedVoiceRecord]:
        """Return all unified voice system records for the given user."""
        with self._lock:
            return list(jarvis_unified_voice_system_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        voice_system_id: str,
    ) -> JarvisUnifiedVoiceRecord | None:
        """Return one unified voice system record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, voice_system_id)

    def update_record(
        self,
        user_id: str,
        voice_system_id: str,
        record: JarvisUnifiedVoiceRecord,
    ) -> JarvisUnifiedVoiceRecord | None:
        """Replace an existing unified voice system record with a new version."""
        with self._lock:
            user_records = jarvis_unified_voice_system_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, voice_system_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        voice_system_id: str,
    ) -> JarvisUnifiedVoiceRecord | None:
        """Delete and return a unified voice system record by ID."""
        with self._lock:
            user_records = jarvis_unified_voice_system_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, voice_system_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        voice_system_id: str,
    ) -> JarvisUnifiedVoiceRecord | None:
        """Locate a unified voice system record in the user's list by ID."""
        user_records = jarvis_unified_voice_system_db.get(user_id, [])
        index = self._find_record_index(user_records, voice_system_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisUnifiedVoiceRecord],
        voice_system_id: str,
    ) -> int | None:
        """Return the list index for a voice system ID, if it exists."""
        normalized_id = normalize_voice_system_id(voice_system_id)
        for index, record in enumerate(user_records):
            if normalize_voice_system_id(record.voice_system_id) == normalized_id:
                return index
        return None
