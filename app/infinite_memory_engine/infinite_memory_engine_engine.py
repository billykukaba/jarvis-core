"""Infinite Memory Engine with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.infinite_memory_engine.schemas import InfiniteMemoryRecord

# In-memory infinite memory store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "infinite_memory_id": "infinite_memory_001",
#             "memory_title": "MIT AI Startup Goal",
#             "memory_type": "long_term_fact",
#             "memory_content": (
#                 "User plans to build an AI startup before attending MIT."
#             ),
#             "related_entities": ["MIT", "AI startup", "Billy"],
#             "related_projects": ["jarvis_core", "mit_application"],
#             "importance_score": 95,
#             "retention_policy": "permanent",
#             "retrieval_strategy": "semantic_context_match",
#             "backup_status": "backed_up",
#             "confidence_score": 92,
#             "status": "active",
#             "progress_percentage": 88,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
infinite_memory_engine_db: dict[str, list[InfiniteMemoryRecord]] = {}


def normalize_infinite_memory_id(infinite_memory_id: str) -> str:
    """Normalize an infinite memory ID for case-insensitive, whitespace-tolerant lookups."""
    return infinite_memory_id.strip().lower()


class InfiniteMemoryEngine:
    """Manage infinite memory records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def infinite_memory_id_exists(
        self,
        user_id: str,
        infinite_memory_id: str,
    ) -> bool:
        """Return True if a record for this infinite memory ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    infinite_memory_engine_db.get(user_id, []),
                    infinite_memory_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: InfiniteMemoryRecord,
    ) -> InfiniteMemoryRecord:
        """Create and store an infinite memory record for the given user."""
        with self._lock:
            user_records = infinite_memory_engine_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[InfiniteMemoryRecord]:
        """Return all infinite memory records for the given user."""
        with self._lock:
            return list(infinite_memory_engine_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        infinite_memory_id: str,
    ) -> InfiniteMemoryRecord | None:
        """Return one infinite memory record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, infinite_memory_id)

    def update_record(
        self,
        user_id: str,
        infinite_memory_id: str,
        record: InfiniteMemoryRecord,
    ) -> InfiniteMemoryRecord | None:
        """Replace an existing infinite memory record with a new version."""
        with self._lock:
            user_records = infinite_memory_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, infinite_memory_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        infinite_memory_id: str,
    ) -> InfiniteMemoryRecord | None:
        """Delete and return an infinite memory record by ID."""
        with self._lock:
            user_records = infinite_memory_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, infinite_memory_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        infinite_memory_id: str,
    ) -> InfiniteMemoryRecord | None:
        """Locate an infinite memory record in the user's list by ID."""
        user_records = infinite_memory_engine_db.get(user_id, [])
        index = self._find_record_index(user_records, infinite_memory_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[InfiniteMemoryRecord],
        infinite_memory_id: str,
    ) -> int | None:
        """Return the list index for an infinite memory ID, if it exists."""
        normalized_id = normalize_infinite_memory_id(infinite_memory_id)
        for index, record in enumerate(user_records):
            if normalize_infinite_memory_id(record.infinite_memory_id) == normalized_id:
                return index
        return None
