"""OMNI Core Final Integration with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.omni_core_final_integration.schemas import OmniCoreFinalIntegrationRecord

# In-memory OMNI core final integration store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "integration_id": "final_integration_001",
#             "integration_name": "OMNI Core Final Integration Layer",
#             "connected_core_modules": [
#                 "omni_agi_core",
#                 "omni_autonomous_core",
#                 "omni_unified_memory",
#                 "omni_unified_brain",
#                 "omni_unified_voice_system",
#                 "omni_unified_vision_system",
#                 "omni_unified_agent_network",
#             ],
#             "integration_strategy": "unified_core_orchestration",
#             "system_status": "fully_integrated",
#             "readiness_score": 94,
#             "confidence_score": 91,
#             "status": "active",
#             "progress_percentage": 88,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
omni_core_final_integration_db: dict[str, list[OmniCoreFinalIntegrationRecord]] = {}


def normalize_integration_id(integration_id: str) -> str:
    """Normalize an integration ID for case-insensitive, whitespace-tolerant lookups."""
    return integration_id.strip().lower()


class OmniCoreFinalIntegrationEngine:
    """Manage OMNI core final integration records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def integration_id_exists(self, user_id: str, integration_id: str) -> bool:
        """Return True if a record for this integration ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    omni_core_final_integration_db.get(user_id, []),
                    integration_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: OmniCoreFinalIntegrationRecord,
    ) -> OmniCoreFinalIntegrationRecord:
        """Create and store a final integration record for the given user."""
        with self._lock:
            user_records = omni_core_final_integration_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[OmniCoreFinalIntegrationRecord]:
        """Return all final integration records for the given user."""
        with self._lock:
            return list(omni_core_final_integration_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        integration_id: str,
    ) -> OmniCoreFinalIntegrationRecord | None:
        """Return one final integration record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, integration_id)

    def update_record(
        self,
        user_id: str,
        integration_id: str,
        record: OmniCoreFinalIntegrationRecord,
    ) -> OmniCoreFinalIntegrationRecord | None:
        """Replace an existing final integration record with a new version."""
        with self._lock:
            user_records = omni_core_final_integration_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, integration_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        integration_id: str,
    ) -> OmniCoreFinalIntegrationRecord | None:
        """Delete and return a final integration record by ID."""
        with self._lock:
            user_records = omni_core_final_integration_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, integration_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        integration_id: str,
    ) -> OmniCoreFinalIntegrationRecord | None:
        """Locate a final integration record in the user's list by ID."""
        user_records = omni_core_final_integration_db.get(user_id, [])
        index = self._find_record_index(user_records, integration_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[OmniCoreFinalIntegrationRecord],
        integration_id: str,
    ) -> int | None:
        """Return the list index for an integration ID, if it exists."""
        normalized_id = normalize_integration_id(integration_id)
        for index, record in enumerate(user_records):
            if normalize_integration_id(record.integration_id) == normalized_id:
                return index
        return None
