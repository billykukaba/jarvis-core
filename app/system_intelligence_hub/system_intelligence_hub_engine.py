"""System Intelligence Hub with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.system_intelligence_hub.schemas import SystemIntelligenceHubRecord

# In-memory system intelligence hub store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "hub_id": "hub_001",
#             "hub_name": "Jarvis Intelligence Coordination Hub",
#             "connected_systems": [
#                 "general_ai_core",
#                 "knowledge_graph_engine",
#                 "context_fusion_engine",
#                 "autonomous_action_engine",
#             ],
#             "coordination_strategy": "distributed_orchestration",
#             "system_status": "operational",
#             "intelligence_score": 88,
#             "autonomy_level": 70,
#             "confidence_score": 92,
#             "status": "active",
#             "progress_percentage": 85,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
system_intelligence_hub_db: dict[str, list[SystemIntelligenceHubRecord]] = {}


def normalize_hub_id(hub_id: str) -> str:
    """Normalize a hub ID for case-insensitive, whitespace-tolerant lookups."""
    return hub_id.strip().lower()


class SystemIntelligenceHubEngine:
    """Manage system intelligence hub records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def hub_id_exists(self, user_id: str, hub_id: str) -> bool:
        """Return True if a record for this hub ID already exists."""
        with self._lock:
            return self._find_record_index(
                system_intelligence_hub_db.get(user_id, []),
                hub_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: SystemIntelligenceHubRecord,
    ) -> SystemIntelligenceHubRecord:
        """Create and store a system intelligence hub record for the given user."""
        with self._lock:
            user_records = system_intelligence_hub_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[SystemIntelligenceHubRecord]:
        """Return all system intelligence hub records for the given user."""
        with self._lock:
            return list(system_intelligence_hub_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        hub_id: str,
    ) -> SystemIntelligenceHubRecord | None:
        """Return one system intelligence hub record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, hub_id)

    def update_record(
        self,
        user_id: str,
        hub_id: str,
        record: SystemIntelligenceHubRecord,
    ) -> SystemIntelligenceHubRecord | None:
        """Replace an existing system intelligence hub record with a new version."""
        with self._lock:
            user_records = system_intelligence_hub_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, hub_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        hub_id: str,
    ) -> SystemIntelligenceHubRecord | None:
        """Delete and return a system intelligence hub record by ID."""
        with self._lock:
            user_records = system_intelligence_hub_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, hub_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        hub_id: str,
    ) -> SystemIntelligenceHubRecord | None:
        """Locate a system intelligence hub record in the user's list by ID."""
        user_records = system_intelligence_hub_db.get(user_id, [])
        index = self._find_record_index(user_records, hub_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[SystemIntelligenceHubRecord],
        hub_id: str,
    ) -> int | None:
        """Return the list index for a hub ID, if it exists."""
        normalized_id = normalize_hub_id(hub_id)
        for index, record in enumerate(user_records):
            if normalize_hub_id(record.hub_id) == normalized_id:
                return index
        return None
