"""Jarvis Backup Recovery Manager with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_backup_recovery_manager.schemas import JarvisBackupRecoveryRecord

# In-memory Jarvis backup recovery manager store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "backup_id": "backup_001",
#             "backup_name": "Jarvis Core Full Backup",
#             "backup_type": "full",
#             "included_modules": [
#                 "jarvis_unified_memory",
#                 "jarvis_runtime_manager",
#                 "jarvis_deployment_manager",
#                 "jarvis_security_manager",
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
jarvis_backup_recovery_manager_db: dict[str, list[JarvisBackupRecoveryRecord]] = {}


def normalize_backup_id(backup_id: str) -> str:
    """Normalize a backup ID for case-insensitive, whitespace-tolerant lookups."""
    return backup_id.strip().lower()


class JarvisBackupRecoveryManagerEngine:
    """Manage Jarvis backup recovery records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def backup_id_exists(self, user_id: str, backup_id: str) -> bool:
        """Return True if a record for this backup ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    jarvis_backup_recovery_manager_db.get(user_id, []),
                    backup_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: JarvisBackupRecoveryRecord,
    ) -> JarvisBackupRecoveryRecord:
        """Create and store a backup recovery record for the given user."""
        with self._lock:
            user_records = jarvis_backup_recovery_manager_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisBackupRecoveryRecord]:
        """Return all backup recovery records for the given user."""
        with self._lock:
            return list(jarvis_backup_recovery_manager_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        backup_id: str,
    ) -> JarvisBackupRecoveryRecord | None:
        """Return one backup recovery record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, backup_id)

    def update_record(
        self,
        user_id: str,
        backup_id: str,
        record: JarvisBackupRecoveryRecord,
    ) -> JarvisBackupRecoveryRecord | None:
        """Replace an existing backup recovery record with a new version."""
        with self._lock:
            user_records = jarvis_backup_recovery_manager_db.get(user_id)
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
    ) -> JarvisBackupRecoveryRecord | None:
        """Delete and return a backup recovery record by ID."""
        with self._lock:
            user_records = jarvis_backup_recovery_manager_db.get(user_id)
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
    ) -> JarvisBackupRecoveryRecord | None:
        """Locate a backup recovery record in the user's list by ID."""
        user_records = jarvis_backup_recovery_manager_db.get(user_id, [])
        index = self._find_record_index(user_records, backup_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisBackupRecoveryRecord],
        backup_id: str,
    ) -> int | None:
        """Return the list index for a backup ID, if it exists."""
        normalized_id = normalize_backup_id(backup_id)
        for index, record in enumerate(user_records):
            if normalize_backup_id(record.backup_id) == normalized_id:
                return index
        return None
