"""World Model Engine with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.world_model_engine.schemas import WorldModelRecord

# In-memory world model store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "world_model_id": "world_model_001",
#             "environment_name": "Jarvis Development Workspace",
#             "known_entities": [
#                 "user_billy",
#                 "project_jarvis_core",
#                 "system_intelligence_hub",
#             ],
#             "known_locations": [
#                 "development_machine",
#                 "local_network",
#                 "cloud_staging",
#             ],
#             "active_situations": [
#                 "active_development_session",
#                 "server_running_locally",
#             ],
#             "world_summary": (
#                 "Billy is developing Jarvis Core locally with multiple "
#                 "intelligence engines connected and the API server running."
#             ),
#             "confidence_score": 87,
#             "status": "active",
#             "progress_percentage": 78,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
world_model_engine_db: dict[str, list[WorldModelRecord]] = {}


def normalize_world_model_id(world_model_id: str) -> str:
    """Normalize a world model ID for case-insensitive, whitespace-tolerant lookups."""
    return world_model_id.strip().lower()


class WorldModelEngine:
    """Manage world model records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def world_model_id_exists(self, user_id: str, world_model_id: str) -> bool:
        """Return True if a record for this world model ID already exists."""
        with self._lock:
            return self._find_record_index(
                world_model_engine_db.get(user_id, []),
                world_model_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: WorldModelRecord,
    ) -> WorldModelRecord:
        """Create and store a world model record for the given user."""
        with self._lock:
            user_records = world_model_engine_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[WorldModelRecord]:
        """Return all world model records for the given user."""
        with self._lock:
            return list(world_model_engine_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        world_model_id: str,
    ) -> WorldModelRecord | None:
        """Return one world model record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, world_model_id)

    def update_record(
        self,
        user_id: str,
        world_model_id: str,
        record: WorldModelRecord,
    ) -> WorldModelRecord | None:
        """Replace an existing world model record with a new version."""
        with self._lock:
            user_records = world_model_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, world_model_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        world_model_id: str,
    ) -> WorldModelRecord | None:
        """Delete and return a world model record by ID."""
        with self._lock:
            user_records = world_model_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, world_model_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        world_model_id: str,
    ) -> WorldModelRecord | None:
        """Locate a world model record in the user's list by ID."""
        user_records = world_model_engine_db.get(user_id, [])
        index = self._find_record_index(user_records, world_model_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[WorldModelRecord],
        world_model_id: str,
    ) -> int | None:
        """Return the list index for a world model ID, if it exists."""
        normalized_id = normalize_world_model_id(world_model_id)
        for index, record in enumerate(user_records):
            if normalize_world_model_id(record.world_model_id) == normalized_id:
                return index
        return None
