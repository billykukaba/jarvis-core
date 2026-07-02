"""Jarvis Deployment Manager with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_deployment_manager.schemas import JarvisDeploymentManagerRecord

# In-memory Jarvis deployment manager store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "deployment_id": "deployment_001",
#             "deployment_name": "Jarvis Production Deployment",
#             "environment": "production",
#             "backend_version": "0.1.0",
#             "deployed_services": [
#                 "jarvis_core_api",
#                 "agent_coordinator",
#                 "memory_sync",
#                 "voice_gateway",
#             ],
#             "deployment_status": "deployed",
#             "server_status": "online",
#             "error_log": [],
#             "readiness_score": 95,
#             "confidence_score": 92,
#             "status": "active",
#             "progress_percentage": 90,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_deployment_manager_db: dict[str, list[JarvisDeploymentManagerRecord]] = {}


def normalize_deployment_id(deployment_id: str) -> str:
    """Normalize a deployment ID for case-insensitive, whitespace-tolerant lookups."""
    return deployment_id.strip().lower()


class JarvisDeploymentManagerEngine:
    """Manage Jarvis deployment manager records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def deployment_id_exists(self, user_id: str, deployment_id: str) -> bool:
        """Return True if a record for this deployment ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    jarvis_deployment_manager_db.get(user_id, []),
                    deployment_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: JarvisDeploymentManagerRecord,
    ) -> JarvisDeploymentManagerRecord:
        """Create and store a deployment manager record for the given user."""
        with self._lock:
            user_records = jarvis_deployment_manager_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisDeploymentManagerRecord]:
        """Return all deployment manager records for the given user."""
        with self._lock:
            return list(jarvis_deployment_manager_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        deployment_id: str,
    ) -> JarvisDeploymentManagerRecord | None:
        """Return one deployment manager record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, deployment_id)

    def update_record(
        self,
        user_id: str,
        deployment_id: str,
        record: JarvisDeploymentManagerRecord,
    ) -> JarvisDeploymentManagerRecord | None:
        """Replace an existing deployment manager record with a new version."""
        with self._lock:
            user_records = jarvis_deployment_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, deployment_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        deployment_id: str,
    ) -> JarvisDeploymentManagerRecord | None:
        """Delete and return a deployment manager record by ID."""
        with self._lock:
            user_records = jarvis_deployment_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, deployment_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        deployment_id: str,
    ) -> JarvisDeploymentManagerRecord | None:
        """Locate a deployment manager record in the user's list by ID."""
        user_records = jarvis_deployment_manager_db.get(user_id, [])
        index = self._find_record_index(user_records, deployment_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisDeploymentManagerRecord],
        deployment_id: str,
    ) -> int | None:
        """Return the list index for a deployment ID, if it exists."""
        normalized_id = normalize_deployment_id(deployment_id)
        for index, record in enumerate(user_records):
            if normalize_deployment_id(record.deployment_id) == normalized_id:
                return index
        return None
