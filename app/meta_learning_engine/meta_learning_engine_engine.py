"""Meta Learning Engine with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.meta_learning_engine.schemas import MetaLearningRecord

# In-memory meta learning store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "meta_learning_id": "meta_learning_001",
#             "learning_domain": "conversation_intelligence",
#             "learning_strategy": "feedback_driven_refinement",
#             "observed_result": (
#                 "Response quality improved after incorporating user "
#                 "corrections into follow-up replies."
#             ),
#             "improvement_suggestion": (
#                 "Increase correction capture frequency during active "
#                 "chat sessions."
#             ),
#             "effectiveness_score": 82,
#             "confidence_score": 88,
#             "status": "active",
#             "progress_percentage": 70,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
meta_learning_engine_db: dict[str, list[MetaLearningRecord]] = {}


def normalize_meta_learning_id(meta_learning_id: str) -> str:
    """Normalize a meta learning ID for case-insensitive, whitespace-tolerant lookups."""
    return meta_learning_id.strip().lower()


class MetaLearningEngine:
    """Manage meta learning records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def meta_learning_id_exists(self, user_id: str, meta_learning_id: str) -> bool:
        """Return True if a record for this meta learning ID already exists."""
        with self._lock:
            return self._find_record_index(
                meta_learning_engine_db.get(user_id, []),
                meta_learning_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: MetaLearningRecord,
    ) -> MetaLearningRecord:
        """Create and store a meta learning record for the given user."""
        with self._lock:
            user_records = meta_learning_engine_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[MetaLearningRecord]:
        """Return all meta learning records for the given user."""
        with self._lock:
            return list(meta_learning_engine_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        meta_learning_id: str,
    ) -> MetaLearningRecord | None:
        """Return one meta learning record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, meta_learning_id)

    def update_record(
        self,
        user_id: str,
        meta_learning_id: str,
        record: MetaLearningRecord,
    ) -> MetaLearningRecord | None:
        """Replace an existing meta learning record with a new version."""
        with self._lock:
            user_records = meta_learning_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, meta_learning_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        meta_learning_id: str,
    ) -> MetaLearningRecord | None:
        """Delete and return a meta learning record by ID."""
        with self._lock:
            user_records = meta_learning_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, meta_learning_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        meta_learning_id: str,
    ) -> MetaLearningRecord | None:
        """Locate a meta learning record in the user's list by ID."""
        user_records = meta_learning_engine_db.get(user_id, [])
        index = self._find_record_index(user_records, meta_learning_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[MetaLearningRecord],
        meta_learning_id: str,
    ) -> int | None:
        """Return the list index for a meta learning ID, if it exists."""
        normalized_id = normalize_meta_learning_id(meta_learning_id)
        for index, record in enumerate(user_records):
            if normalize_meta_learning_id(record.meta_learning_id) == normalized_id:
                return index
        return None
