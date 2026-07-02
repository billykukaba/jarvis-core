"""AGI Orchestrator with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.agi_orchestrator.schemas import AGIOrchestratorRecord

# In-memory AGI orchestrator store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "orchestrator_id": "orchestrator_001",
#             "orchestrator_name": "Jarvis Unified AGI Orchestrator",
#             "connected_cores": [
#                 "general_ai_core",
#                 "system_intelligence_hub",
#                 "meta_learning_engine",
#             ],
#             "active_agents": [
#                 "research_agent",
#                 "goal_execution_agent",
#                 "browser_agent",
#             ],
#             "orchestration_strategy": "hierarchical_multi_agent_coordination",
#             "current_mission": (
#                 "Coordinate intelligence cores and agents to complete "
#                 "user goals autonomously."
#             ),
#             "autonomy_level": 78,
#             "confidence_score": 91,
#             "status": "active",
#             "progress_percentage": 72,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
agi_orchestrator_db: dict[str, list[AGIOrchestratorRecord]] = {}


def normalize_orchestrator_id(orchestrator_id: str) -> str:
    """Normalize an orchestrator ID for case-insensitive, whitespace-tolerant lookups."""
    return orchestrator_id.strip().lower()


class AGIOrchestratorEngine:
    """Manage AGI orchestrator records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def orchestrator_id_exists(self, user_id: str, orchestrator_id: str) -> bool:
        """Return True if a record for this orchestrator ID already exists."""
        with self._lock:
            return self._find_record_index(
                agi_orchestrator_db.get(user_id, []),
                orchestrator_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: AGIOrchestratorRecord,
    ) -> AGIOrchestratorRecord:
        """Create and store an AGI orchestrator record for the given user."""
        with self._lock:
            user_records = agi_orchestrator_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[AGIOrchestratorRecord]:
        """Return all AGI orchestrator records for the given user."""
        with self._lock:
            return list(agi_orchestrator_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        orchestrator_id: str,
    ) -> AGIOrchestratorRecord | None:
        """Return one AGI orchestrator record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, orchestrator_id)

    def update_record(
        self,
        user_id: str,
        orchestrator_id: str,
        record: AGIOrchestratorRecord,
    ) -> AGIOrchestratorRecord | None:
        """Replace an existing AGI orchestrator record with a new version."""
        with self._lock:
            user_records = agi_orchestrator_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, orchestrator_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        orchestrator_id: str,
    ) -> AGIOrchestratorRecord | None:
        """Delete and return an AGI orchestrator record by ID."""
        with self._lock:
            user_records = agi_orchestrator_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, orchestrator_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        orchestrator_id: str,
    ) -> AGIOrchestratorRecord | None:
        """Locate an AGI orchestrator record in the user's list by ID."""
        user_records = agi_orchestrator_db.get(user_id, [])
        index = self._find_record_index(user_records, orchestrator_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[AGIOrchestratorRecord],
        orchestrator_id: str,
    ) -> int | None:
        """Return the list index for an orchestrator ID, if it exists."""
        normalized_id = normalize_orchestrator_id(orchestrator_id)
        for index, record in enumerate(user_records):
            if normalize_orchestrator_id(record.orchestrator_id) == normalized_id:
                return index
        return None
