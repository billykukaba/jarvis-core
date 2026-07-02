"""Jarvis Unified Vision System with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_unified_vision_system.schemas import JarvisUnifiedVisionRecord

# In-memory Jarvis unified vision system store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "vision_system_id": "vision_system_001",
#             "system_name": "Jarvis Unified Vision System",
#             "connected_vision_modules": [
#                 "image_understanding_agent",
#                 "scene_understanding_agent",
#                 "object_detection_agent",
#                 "face_recognition_agent",
#                 "ocr_agent",
#                 "camera_analysis_agent",
#                 "screen_analysis_agent",
#             ],
#             "primary_visual_mode": "multi_modal_analysis",
#             "supported_inputs": [
#                 "camera_stream",
#                 "screen_capture",
#                 "uploaded_image",
#             ],
#             "analysis_strategy": "layered_scene_to_object_pipeline",
#             "confidence_score": 88,
#             "status": "active",
#             "progress_percentage": 76,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_unified_vision_system_db: dict[str, list[JarvisUnifiedVisionRecord]] = {}


def normalize_vision_system_id(vision_system_id: str) -> str:
    """Normalize a vision system ID for case-insensitive, whitespace-tolerant lookups."""
    return vision_system_id.strip().lower()


class JarvisUnifiedVisionSystemEngine:
    """Manage Jarvis unified vision system records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def vision_system_id_exists(self, user_id: str, vision_system_id: str) -> bool:
        """Return True if a record for this vision system ID already exists."""
        with self._lock:
            return self._find_record_index(
                jarvis_unified_vision_system_db.get(user_id, []),
                vision_system_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: JarvisUnifiedVisionRecord,
    ) -> JarvisUnifiedVisionRecord:
        """Create and store a unified vision system record for the given user."""
        with self._lock:
            user_records = jarvis_unified_vision_system_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisUnifiedVisionRecord]:
        """Return all unified vision system records for the given user."""
        with self._lock:
            return list(jarvis_unified_vision_system_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        vision_system_id: str,
    ) -> JarvisUnifiedVisionRecord | None:
        """Return one unified vision system record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, vision_system_id)

    def update_record(
        self,
        user_id: str,
        vision_system_id: str,
        record: JarvisUnifiedVisionRecord,
    ) -> JarvisUnifiedVisionRecord | None:
        """Replace an existing unified vision system record with a new version."""
        with self._lock:
            user_records = jarvis_unified_vision_system_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, vision_system_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        vision_system_id: str,
    ) -> JarvisUnifiedVisionRecord | None:
        """Delete and return a unified vision system record by ID."""
        with self._lock:
            user_records = jarvis_unified_vision_system_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, vision_system_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        vision_system_id: str,
    ) -> JarvisUnifiedVisionRecord | None:
        """Locate a unified vision system record in the user's list by ID."""
        user_records = jarvis_unified_vision_system_db.get(user_id, [])
        index = self._find_record_index(user_records, vision_system_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisUnifiedVisionRecord],
        vision_system_id: str,
    ) -> int | None:
        """Return the list index for a vision system ID, if it exists."""
        normalized_id = normalize_vision_system_id(vision_system_id)
        for index, record in enumerate(user_records):
            if normalize_vision_system_id(record.vision_system_id) == normalized_id:
                return index
        return None
