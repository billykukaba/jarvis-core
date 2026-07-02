"""Jarvis Autonomous Core with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_autonomous_core.schemas import JarvisAutonomousCoreRecord

# In-memory Jarvis autonomous core store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "autonomous_core_id": "autonomous_core_001",
#             "core_name": "Jarvis Autonomous Execution Core",
#             "current_mission": (
#                 "Execute user goals through coordinated autonomous "
#                 "agents with safety checks."
#             ),
#             "active_agents": [
#                 "autonomous_action_engine",
#                 "goal_execution_agent",
#                 "research_agent",
#                 "browser_agent",
#             ],
#             "decision_policy": "risk_weighted_autonomous_execution",
#             "autonomy_level": 72,
#             "human_approval_required": True,
#             "risk_assessment": (
#                 "Medium risk actions require human approval before "
#                 "execution."
#             ),
#             "confidence_score": 87,
#             "status": "active",
#             "progress_percentage": 68,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_autonomous_core_db: dict[str, list[JarvisAutonomousCoreRecord]] = {}


def normalize_autonomous_core_id(autonomous_core_id: str) -> str:
    """Normalize an autonomous core ID for case-insensitive, whitespace-tolerant lookups."""
    return autonomous_core_id.strip().lower()


class JarvisAutonomousCoreEngine:
    """Manage Jarvis autonomous core records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def autonomous_core_id_exists(
        self,
        user_id: str,
        autonomous_core_id: str,
    ) -> bool:
        """Return True if a record for this autonomous core ID already exists."""
        with self._lock:
            return self._find_record_index(
                jarvis_autonomous_core_db.get(user_id, []),
                autonomous_core_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: JarvisAutonomousCoreRecord,
    ) -> JarvisAutonomousCoreRecord:
        """Create and store a Jarvis autonomous core record for the given user."""
        with self._lock:
            user_records = jarvis_autonomous_core_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisAutonomousCoreRecord]:
        """Return all Jarvis autonomous core records for the given user."""
        with self._lock:
            return list(jarvis_autonomous_core_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        autonomous_core_id: str,
    ) -> JarvisAutonomousCoreRecord | None:
        """Return one Jarvis autonomous core record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, autonomous_core_id)

    def update_record(
        self,
        user_id: str,
        autonomous_core_id: str,
        record: JarvisAutonomousCoreRecord,
    ) -> JarvisAutonomousCoreRecord | None:
        """Replace an existing Jarvis autonomous core record with a new version."""
        with self._lock:
            user_records = jarvis_autonomous_core_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, autonomous_core_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        autonomous_core_id: str,
    ) -> JarvisAutonomousCoreRecord | None:
        """Delete and return a Jarvis autonomous core record by ID."""
        with self._lock:
            user_records = jarvis_autonomous_core_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, autonomous_core_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        autonomous_core_id: str,
    ) -> JarvisAutonomousCoreRecord | None:
        """Locate a Jarvis autonomous core record in the user's list by ID."""
        user_records = jarvis_autonomous_core_db.get(user_id, [])
        index = self._find_record_index(user_records, autonomous_core_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisAutonomousCoreRecord],
        autonomous_core_id: str,
    ) -> int | None:
        """Return the list index for an autonomous core ID, if it exists."""
        normalized_id = normalize_autonomous_core_id(autonomous_core_id)
        for index, record in enumerate(user_records):
            if normalize_autonomous_core_id(record.autonomous_core_id) == normalized_id:
                return index
        return None
