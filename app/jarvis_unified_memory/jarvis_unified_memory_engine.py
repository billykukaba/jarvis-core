"""Jarvis Unified Memory with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_unified_memory.schemas import JarvisUnifiedMemoryRecord

# In-memory Jarvis unified memory store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "unified_memory_id": "unified_memory_001",
#             "memory_sources": [
#                 "long_term_memory",
#                 "context_fusion_engine",
#                 "personal_knowledge_base_agent",
#                 "user_timeline_engine",
#             ],
#             "memory_summary": (
#                 "User Billy is building Jarvis Core with multiple "
#                 "intelligence engines and active development goals."
#             ),
#             "important_facts": [
#                 "Primary project is jarvis_core",
#                 "Prefers private beta launch strategy",
#                 "Uses FastAPI for backend services",
#             ],
#             "related_projects": [
#                 "jarvis_core",
#                 "agi_orchestrator",
#             ],
#             "retrieval_strategy": "importance_weighted_hybrid",
#             "importance_score": 90,
#             "confidence_score": 86,
#             "status": "active",
#             "progress_percentage": 75,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_unified_memory_db: dict[str, list[JarvisUnifiedMemoryRecord]] = {}


def normalize_unified_memory_id(unified_memory_id: str) -> str:
    """Normalize a unified memory ID for case-insensitive, whitespace-tolerant lookups."""
    return unified_memory_id.strip().lower()


class JarvisUnifiedMemoryEngine:
    """Manage Jarvis unified memory records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def unified_memory_id_exists(self, user_id: str, unified_memory_id: str) -> bool:
        """Return True if a record for this unified memory ID already exists."""
        with self._lock:
            return self._find_record_index(
                jarvis_unified_memory_db.get(user_id, []),
                unified_memory_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: JarvisUnifiedMemoryRecord,
    ) -> JarvisUnifiedMemoryRecord:
        """Create and store a unified memory record for the given user."""
        with self._lock:
            user_records = jarvis_unified_memory_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisUnifiedMemoryRecord]:
        """Return all unified memory records for the given user."""
        with self._lock:
            return list(jarvis_unified_memory_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        unified_memory_id: str,
    ) -> JarvisUnifiedMemoryRecord | None:
        """Return one unified memory record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, unified_memory_id)

    def update_record(
        self,
        user_id: str,
        unified_memory_id: str,
        record: JarvisUnifiedMemoryRecord,
    ) -> JarvisUnifiedMemoryRecord | None:
        """Replace an existing unified memory record with a new version."""
        with self._lock:
            user_records = jarvis_unified_memory_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, unified_memory_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        unified_memory_id: str,
    ) -> JarvisUnifiedMemoryRecord | None:
        """Delete and return a unified memory record by ID."""
        with self._lock:
            user_records = jarvis_unified_memory_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, unified_memory_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        unified_memory_id: str,
    ) -> JarvisUnifiedMemoryRecord | None:
        """Locate a unified memory record in the user's list by ID."""
        user_records = jarvis_unified_memory_db.get(user_id, [])
        index = self._find_record_index(user_records, unified_memory_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisUnifiedMemoryRecord],
        unified_memory_id: str,
    ) -> int | None:
        """Return the list index for a unified memory ID, if it exists."""
        normalized_id = normalize_unified_memory_id(unified_memory_id)
        for index, record in enumerate(user_records):
            if normalize_unified_memory_id(record.unified_memory_id) == normalized_id:
                return index
        return None
