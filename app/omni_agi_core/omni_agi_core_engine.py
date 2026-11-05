"""OMNI AGI Core with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.omni_agi_core.schemas import OmniAGICoreRecord

# In-memory OMNI AGI core store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "agi_core_id": "agi_core_001",
#             "core_name": "OMNI Central AGI Core",
#             "connected_modules": [
#                 "general_ai_core",
#                 "agi_orchestrator",
#                 "omni_unified_memory",
#                 "reasoning",
#                 "planning",
#             ],
#             "reasoning_engine": "multi_step_reasoning",
#             "memory_engine": "omni_unified_memory",
#             "decision_engine": "decision",
#             "planning_engine": "planning",
#             "learning_engine": "meta_learning_engine",
#             "autonomy_level": 78,
#             "confidence_score": 92,
#             "status": "active",
#             "progress_percentage": 85,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
omni_agi_core_db: dict[str, list[OmniAGICoreRecord]] = {}


def normalize_agi_core_id(agi_core_id: str) -> str:
    """Normalize an AGI core ID for case-insensitive, whitespace-tolerant lookups."""
    return agi_core_id.strip().lower()


class OmniAGICoreEngine:
    """Manage OMNI AGI core records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def agi_core_id_exists(self, user_id: str, agi_core_id: str) -> bool:
        """Return True if a record for this AGI core ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    omni_agi_core_db.get(user_id, []),
                    agi_core_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: OmniAGICoreRecord,
    ) -> OmniAGICoreRecord:
        """Create and store a OMNI AGI core record for the given user."""
        with self._lock:
            user_records = omni_agi_core_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[OmniAGICoreRecord]:
        """Return all OMNI AGI core records for the given user."""
        with self._lock:
            return list(omni_agi_core_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        agi_core_id: str,
    ) -> OmniAGICoreRecord | None:
        """Return one OMNI AGI core record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, agi_core_id)

    def update_record(
        self,
        user_id: str,
        agi_core_id: str,
        record: OmniAGICoreRecord,
    ) -> OmniAGICoreRecord | None:
        """Replace an existing OMNI AGI core record with a new version."""
        with self._lock:
            user_records = omni_agi_core_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, agi_core_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        agi_core_id: str,
    ) -> OmniAGICoreRecord | None:
        """Delete and return a OMNI AGI core record by ID."""
        with self._lock:
            user_records = omni_agi_core_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, agi_core_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        agi_core_id: str,
    ) -> OmniAGICoreRecord | None:
        """Locate a OMNI AGI core record in the user's list by ID."""
        user_records = omni_agi_core_db.get(user_id, [])
        index = self._find_record_index(user_records, agi_core_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[OmniAGICoreRecord],
        agi_core_id: str,
    ) -> int | None:
        """Return the list index for an AGI core ID, if it exists."""
        normalized_id = normalize_agi_core_id(agi_core_id)
        for index, record in enumerate(user_records):
            if normalize_agi_core_id(record.agi_core_id) == normalized_id:
                return index
        return None
