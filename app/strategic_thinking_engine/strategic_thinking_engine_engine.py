"""Strategic Thinking Engine with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.strategic_thinking_engine.schemas import StrategicThinkingRecord

# In-memory strategic thinking store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "strategy_id": "strategy_001",
#             "strategy_goal": "Launch Jarvis Core MVP to early users",
#             "available_options": [
#                 "private_beta_release",
#                 "public_demo_release",
#                 "internal_only_validation",
#             ],
#             "selected_strategy": "private_beta_release",
#             "risk_analysis": (
#                 "Private beta limits exposure while gathering real user "
#                 "feedback before a wider launch."
#             ),
#             "expected_outcome": (
#                 "Validated MVP with feedback from 10-20 early users "
#                 "within 30 days."
#             ),
#             "confidence_score": 84,
#             "status": "active",
#             "progress_percentage": 65,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
strategic_thinking_engine_db: dict[str, list[StrategicThinkingRecord]] = {}


def normalize_strategy_id(strategy_id: str) -> str:
    """Normalize a strategy ID for case-insensitive, whitespace-tolerant lookups."""
    return strategy_id.strip().lower()


class StrategicThinkingEngine:
    """Manage strategic thinking records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def strategy_id_exists(self, user_id: str, strategy_id: str) -> bool:
        """Return True if a record for this strategy ID already exists."""
        with self._lock:
            return self._find_record_index(
                strategic_thinking_engine_db.get(user_id, []),
                strategy_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: StrategicThinkingRecord,
    ) -> StrategicThinkingRecord:
        """Create and store a strategic thinking record for the given user."""
        with self._lock:
            user_records = strategic_thinking_engine_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[StrategicThinkingRecord]:
        """Return all strategic thinking records for the given user."""
        with self._lock:
            return list(strategic_thinking_engine_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        strategy_id: str,
    ) -> StrategicThinkingRecord | None:
        """Return one strategic thinking record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, strategy_id)

    def update_record(
        self,
        user_id: str,
        strategy_id: str,
        record: StrategicThinkingRecord,
    ) -> StrategicThinkingRecord | None:
        """Replace an existing strategic thinking record with a new version."""
        with self._lock:
            user_records = strategic_thinking_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, strategy_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        strategy_id: str,
    ) -> StrategicThinkingRecord | None:
        """Delete and return a strategic thinking record by ID."""
        with self._lock:
            user_records = strategic_thinking_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, strategy_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        strategy_id: str,
    ) -> StrategicThinkingRecord | None:
        """Locate a strategic thinking record in the user's list by ID."""
        user_records = strategic_thinking_engine_db.get(user_id, [])
        index = self._find_record_index(user_records, strategy_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[StrategicThinkingRecord],
        strategy_id: str,
    ) -> int | None:
        """Return the list index for a strategy ID, if it exists."""
        normalized_id = normalize_strategy_id(strategy_id)
        for index, record in enumerate(user_records):
            if normalize_strategy_id(record.strategy_id) == normalized_id:
                return index
        return None
