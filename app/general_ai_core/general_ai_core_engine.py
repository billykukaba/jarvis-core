"""General AI Core with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.general_ai_core.schemas import GeneralAICoreRecord

# In-memory general AI core store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "core_id": "core_001",
#             "core_name": "Jarvis Central Intelligence",
#             "core_purpose": (
#                 "Coordinate reasoning, memory, context and autonomous "
#                 "decision-making across Jarvis."
#             ),
#             "connected_engines": [
#                 "context_fusion_engine",
#                 "knowledge_graph_engine",
#                 "autonomous_action_engine",
#             ],
#             "reasoning_mode": "multi_step",
#             "memory_mode": "hybrid",
#             "autonomy_level": 75,
#             "confidence_score": 90,
#             "status": "active",
#             "progress_percentage": 80,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
general_ai_core_db: dict[str, list[GeneralAICoreRecord]] = {}


def normalize_core_id(core_id: str) -> str:
    """Normalize a core ID for case-insensitive, whitespace-tolerant lookups."""
    return core_id.strip().lower()


class GeneralAICoreEngine:
    """Manage general AI core records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def core_id_exists(self, user_id: str, core_id: str) -> bool:
        """Return True if a record for this core ID already exists."""
        with self._lock:
            return self._find_record_index(
                general_ai_core_db.get(user_id, []),
                core_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: GeneralAICoreRecord,
    ) -> GeneralAICoreRecord:
        """Create and store a general AI core record for the given user."""
        with self._lock:
            user_records = general_ai_core_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[GeneralAICoreRecord]:
        """Return all general AI core records for the given user."""
        with self._lock:
            return list(general_ai_core_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        core_id: str,
    ) -> GeneralAICoreRecord | None:
        """Return one general AI core record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, core_id)

    def update_record(
        self,
        user_id: str,
        core_id: str,
        record: GeneralAICoreRecord,
    ) -> GeneralAICoreRecord | None:
        """Replace an existing general AI core record with a new version."""
        with self._lock:
            user_records = general_ai_core_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, core_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        core_id: str,
    ) -> GeneralAICoreRecord | None:
        """Delete and return a general AI core record by ID."""
        with self._lock:
            user_records = general_ai_core_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, core_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        core_id: str,
    ) -> GeneralAICoreRecord | None:
        """Locate a general AI core record in the user's list by ID."""
        user_records = general_ai_core_db.get(user_id, [])
        index = self._find_record_index(user_records, core_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[GeneralAICoreRecord],
        core_id: str,
    ) -> int | None:
        """Return the list index for a core ID, if it exists."""
        normalized_id = normalize_core_id(core_id)
        for index, record in enumerate(user_records):
            if normalize_core_id(record.core_id) == normalized_id:
                return index
        return None
