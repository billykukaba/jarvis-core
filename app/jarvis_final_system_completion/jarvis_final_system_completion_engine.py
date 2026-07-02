"""Jarvis Final System Completion with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_final_system_completion.schemas import JarvisFinalSystemCompletionRecord

# In-memory Jarvis final system completion store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "completion_id": "completion_001",
#             "system_name": "Jarvis Core Final System",
#             "completed_modules_count": 120,
#             "total_modules_count": 120,
#             "final_status": "fully_completed",
#             "connected_final_modules": [
#                 "jarvis_agi_core",
#                 "infinite_memory_engine",
#                 "jarvis_core_final_integration",
#                 "jarvis_backup_recovery_manager",
#                 "jarvis_security_manager",
#                 "jarvis_deployment_manager",
#             ],
#             "readiness_level": 98,
#             "deployment_ready": True,
#             "security_ready": True,
#             "backup_ready": True,
#             "infinite_memory_ready": True,
#             "confidence_score": 96,
#             "status": "active",
#             "progress_percentage": 100,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_final_system_completion_db: dict[str, list[JarvisFinalSystemCompletionRecord]] = {}


def normalize_completion_id(completion_id: str) -> str:
    """Normalize a completion ID for case-insensitive, whitespace-tolerant lookups."""
    return completion_id.strip().lower()


class JarvisFinalSystemCompletionEngine:
    """Manage Jarvis final system completion records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def completion_id_exists(self, user_id: str, completion_id: str) -> bool:
        """Return True if a record for this completion ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    jarvis_final_system_completion_db.get(user_id, []),
                    completion_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: JarvisFinalSystemCompletionRecord,
    ) -> JarvisFinalSystemCompletionRecord:
        """Create and store a final system completion record for the given user."""
        with self._lock:
            user_records = jarvis_final_system_completion_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisFinalSystemCompletionRecord]:
        """Return all final system completion records for the given user."""
        with self._lock:
            return list(jarvis_final_system_completion_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        completion_id: str,
    ) -> JarvisFinalSystemCompletionRecord | None:
        """Return one final system completion record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, completion_id)

    def update_record(
        self,
        user_id: str,
        completion_id: str,
        record: JarvisFinalSystemCompletionRecord,
    ) -> JarvisFinalSystemCompletionRecord | None:
        """Replace an existing final system completion record with a new version."""
        with self._lock:
            user_records = jarvis_final_system_completion_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, completion_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        completion_id: str,
    ) -> JarvisFinalSystemCompletionRecord | None:
        """Delete and return a final system completion record by ID."""
        with self._lock:
            user_records = jarvis_final_system_completion_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, completion_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        completion_id: str,
    ) -> JarvisFinalSystemCompletionRecord | None:
        """Locate a final system completion record in the user's list by ID."""
        user_records = jarvis_final_system_completion_db.get(user_id, [])
        index = self._find_record_index(user_records, completion_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisFinalSystemCompletionRecord],
        completion_id: str,
    ) -> int | None:
        """Return the list index for a completion ID, if it exists."""
        normalized_id = normalize_completion_id(completion_id)
        for index, record in enumerate(user_records):
            if normalize_completion_id(record.completion_id) == normalized_id:
                return index
        return None
