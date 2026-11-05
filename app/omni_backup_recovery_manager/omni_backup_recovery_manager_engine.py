"""OMNI Backup Recovery Manager with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.omni_backup_recovery_manager.schemas import OmniBackupRecoveryRecord

# In-memory OMNI backup recovery manager store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "backup_id": "backup_001",
#             "backup_name": "OMNI Core Full Backup",
#             "backup_type": "full",
#             "included_modules": [
#                 "omni_unified_memory",
#                 "omni_runtime_manager",
#                 "omni_deployment_manager",
#                 "omni_security_manager",
#             ],
#             "backup_status": "completed",
#             "recovery_strategy": "point_in_time_restore",
#             "last_backup_date": "2026-06-05T04:00:00",
#             "restore_point": "2026-06-05T04:00:00",
#             "integrity_score": 97,
#             "confidence_score": 93,
#             "status": "active",
#             "progress_percentage": 100,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
omni_backup_recovery_manager_db: dict[str, list[OmniBackupRecoveryRecord]] = {}


def normalize_backup_id(backup_id: str) -> str:
    """Normalize a backup ID for case-insensitive, whitespace-tolerant lookups."""
    return backup_id.strip().lower()


class OmniBackupRecoveryManagerEngine:
    """Manage OMNI backup recovery records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def backup_id_exists(self, user_id: str, backup_id: str) -> bool:
        """Return True if a record for this backup ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    omni_backup_recovery_manager_db.get(user_id, []),
                    backup_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: OmniBackupRecoveryRecord,
    ) -> OmniBackupRecoveryRecord:
        """Create and store a backup recovery record for the given user."""
        with self._lock:
            user_records = omni_backup_recovery_manager_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[OmniBackupRecoveryRecord]:
        """Return all backup recovery records for the given user."""
        with self._lock:
            return list(omni_backup_recovery_manager_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        backup_id: str,
    ) -> OmniBackupRecoveryRecord | None:
        """Return one backup recovery record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, backup_id)

    def update_record(
        self,
        user_id: str,
        backup_id: str,
        record: OmniBackupRecoveryRecord,
    ) -> OmniBackupRecoveryRecord | None:
        """Replace an existing backup recovery record with a new version."""
        with self._lock:
            user_records = omni_backup_recovery_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, backup_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        backup_id: str,
    ) -> OmniBackupRecoveryRecord | None:
        """Delete and return a backup recovery record by ID."""
        with self._lock:
            user_records = omni_backup_recovery_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, backup_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        backup_id: str,
    ) -> OmniBackupRecoveryRecord | None:
        """Locate a backup recovery record in the user's list by ID."""
        user_records = omni_backup_recovery_manager_db.get(user_id, [])
        index = self._find_record_index(user_records, backup_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[OmniBackupRecoveryRecord],
        backup_id: str,
    ) -> int | None:
        """Return the list index for a backup ID, if it exists."""
        normalized_id = normalize_backup_id(backup_id)
        for index, record in enumerate(user_records):
            if normalize_backup_id(record.backup_id) == normalized_id:
                return index
        return None
