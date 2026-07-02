"""Jarvis Unified Agent Network with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_unified_agent_network.schemas import JarvisUnifiedAgentNetworkRecord

# In-memory Jarvis unified agent network store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "network_id": "network_001",
#             "network_name": "Jarvis Collaborative Agent Network",
#             "connected_agents": [
#                 "speech_to_text_agent",
#                 "vision_agent",
#                 "browser_agent",
#                 "research_agent",
#                 "goal_execution_agent",
#             ],
#             "communication_protocol": "event_driven_message_bus",
#             "coordination_strategy": "leader_delegated_task_routing",
#             "leader_agent": "multi_agent_coordinator",
#             "network_status": "operational",
#             "confidence_score": 89,
#             "status": "active",
#             "progress_percentage": 74,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_unified_agent_network_db: dict[str, list[JarvisUnifiedAgentNetworkRecord]] = {}


def normalize_network_id(network_id: str) -> str:
    """Normalize a network ID for case-insensitive, whitespace-tolerant lookups."""
    return network_id.strip().lower()


class JarvisUnifiedAgentNetworkEngine:
    """Manage Jarvis unified agent network records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def network_id_exists(self, user_id: str, network_id: str) -> bool:
        """Return True if a record for this network ID already exists."""
        with self._lock:
            return self._find_record_index(
                jarvis_unified_agent_network_db.get(user_id, []),
                network_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: JarvisUnifiedAgentNetworkRecord,
    ) -> JarvisUnifiedAgentNetworkRecord:
        """Create and store a unified agent network record for the given user."""
        with self._lock:
            user_records = jarvis_unified_agent_network_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisUnifiedAgentNetworkRecord]:
        """Return all unified agent network records for the given user."""
        with self._lock:
            return list(jarvis_unified_agent_network_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        network_id: str,
    ) -> JarvisUnifiedAgentNetworkRecord | None:
        """Return one unified agent network record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, network_id)

    def update_record(
        self,
        user_id: str,
        network_id: str,
        record: JarvisUnifiedAgentNetworkRecord,
    ) -> JarvisUnifiedAgentNetworkRecord | None:
        """Replace an existing unified agent network record with a new version."""
        with self._lock:
            user_records = jarvis_unified_agent_network_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, network_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        network_id: str,
    ) -> JarvisUnifiedAgentNetworkRecord | None:
        """Delete and return a unified agent network record by ID."""
        with self._lock:
            user_records = jarvis_unified_agent_network_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, network_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        network_id: str,
    ) -> JarvisUnifiedAgentNetworkRecord | None:
        """Locate a unified agent network record in the user's list by ID."""
        user_records = jarvis_unified_agent_network_db.get(user_id, [])
        index = self._find_record_index(user_records, network_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisUnifiedAgentNetworkRecord],
        network_id: str,
    ) -> int | None:
        """Return the list index for a network ID, if it exists."""
        normalized_id = normalize_network_id(network_id)
        for index, record in enumerate(user_records):
            if normalize_network_id(record.network_id) == normalized_id:
                return index
        return None
