"""Jarvis Runtime Manager with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_runtime_manager.schemas import JarvisRuntimeManagerRecord

# In-memory Jarvis runtime manager store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "runtime_id": "runtime_001",
#             "runtime_name": "Jarvis Core Runtime",
#             "active_modules": [
#                 "jarvis_agi_core",
#                 "jarvis_autonomous_core",
#                 "jarvis_core_final_integration",
#                 "system_intelligence_hub",
#             ],
#             "running_services": [
#                 "api_server",
#                 "agent_coordinator",
#                 "memory_sync",
#             ],
#             "runtime_status": "running",
#             "error_log": [],
#             "uptime_status": "stable",
#             "stability_score": 93,
#             "confidence_score": 90,
#             "status": "active",
#             "progress_percentage": 86,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_runtime_manager_db: dict[str, list[JarvisRuntimeManagerRecord]] = {}


def normalize_runtime_id(runtime_id: str) -> str:
    """Normalize a runtime ID for case-insensitive, whitespace-tolerant lookups."""
    return runtime_id.strip().lower()


class JarvisRuntimeManagerEngine:
    """Manage Jarvis runtime manager records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def runtime_id_exists(self, user_id: str, runtime_id: str) -> bool:
        """Return True if a record for this runtime ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    jarvis_runtime_manager_db.get(user_id, []),
                    runtime_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: JarvisRuntimeManagerRecord,
    ) -> JarvisRuntimeManagerRecord:
        """Create and store a runtime manager record for the given user."""
        with self._lock:
            user_records = jarvis_runtime_manager_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisRuntimeManagerRecord]:
        """Return all runtime manager records for the given user."""
        with self._lock:
            return list(jarvis_runtime_manager_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        runtime_id: str,
    ) -> JarvisRuntimeManagerRecord | None:
        """Return one runtime manager record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, runtime_id)

    def update_record(
        self,
        user_id: str,
        runtime_id: str,
        record: JarvisRuntimeManagerRecord,
    ) -> JarvisRuntimeManagerRecord | None:
        """Replace an existing runtime manager record with a new version."""
        with self._lock:
            user_records = jarvis_runtime_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, runtime_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        runtime_id: str,
    ) -> JarvisRuntimeManagerRecord | None:
        """Delete and return a runtime manager record by ID."""
        with self._lock:
            user_records = jarvis_runtime_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, runtime_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        runtime_id: str,
    ) -> JarvisRuntimeManagerRecord | None:
        """Locate a runtime manager record in the user's list by ID."""
        user_records = jarvis_runtime_manager_db.get(user_id, [])
        index = self._find_record_index(user_records, runtime_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisRuntimeManagerRecord],
        runtime_id: str,
    ) -> int | None:
        """Return the list index for a runtime ID, if it exists."""
        normalized_id = normalize_runtime_id(runtime_id)
        for index, record in enumerate(user_records):
            if normalize_runtime_id(record.runtime_id) == normalized_id:
                return index
        return None
