"""Jarvis Security Manager with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.jarvis_security_manager.schemas import JarvisSecurityManagerRecord

# In-memory Jarvis security manager store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "security_id": "security_001",
#             "security_policy_name": "Jarvis Autonomous Safety Policy",
#             "protected_modules": [
#                 "jarvis_autonomous_core",
#                 "jarvis_runtime_manager",
#                 "jarvis_deployment_manager",
#             ],
#             "permission_level": "restricted",
#             "risk_level": 35,
#             "human_approval_required": True,
#             "security_status": "monitoring",
#             "detected_threats": [],
#             "recommended_action": "continue_with_human_oversight",
#             "confidence_score": 91,
#             "status": "active",
#             "progress_percentage": 82,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
jarvis_security_manager_db: dict[str, list[JarvisSecurityManagerRecord]] = {}


def normalize_security_id(security_id: str) -> str:
    """Normalize a security ID for case-insensitive, whitespace-tolerant lookups."""
    return security_id.strip().lower()


class JarvisSecurityManagerEngine:
    """Manage Jarvis security manager records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def security_id_exists(self, user_id: str, security_id: str) -> bool:
        """Return True if a record for this security ID already exists."""
        with self._lock:
            return (
                self._find_record_index(
                    jarvis_security_manager_db.get(user_id, []),
                    security_id,
                )
                is not None
            )

    def create_record(
        self,
        user_id: str,
        record: JarvisSecurityManagerRecord,
    ) -> JarvisSecurityManagerRecord:
        """Create and store a security manager record for the given user."""
        with self._lock:
            user_records = jarvis_security_manager_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[JarvisSecurityManagerRecord]:
        """Return all security manager records for the given user."""
        with self._lock:
            return list(jarvis_security_manager_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        security_id: str,
    ) -> JarvisSecurityManagerRecord | None:
        """Return one security manager record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, security_id)

    def update_record(
        self,
        user_id: str,
        security_id: str,
        record: JarvisSecurityManagerRecord,
    ) -> JarvisSecurityManagerRecord | None:
        """Replace an existing security manager record with a new version."""
        with self._lock:
            user_records = jarvis_security_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, security_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        security_id: str,
    ) -> JarvisSecurityManagerRecord | None:
        """Delete and return a security manager record by ID."""
        with self._lock:
            user_records = jarvis_security_manager_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, security_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        security_id: str,
    ) -> JarvisSecurityManagerRecord | None:
        """Locate a security manager record in the user's list by ID."""
        user_records = jarvis_security_manager_db.get(user_id, [])
        index = self._find_record_index(user_records, security_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[JarvisSecurityManagerRecord],
        security_id: str,
    ) -> int | None:
        """Return the list index for a security ID, if it exists."""
        normalized_id = normalize_security_id(security_id)
        for index, record in enumerate(user_records):
            if normalize_security_id(record.security_id) == normalized_id:
                return index
        return None
