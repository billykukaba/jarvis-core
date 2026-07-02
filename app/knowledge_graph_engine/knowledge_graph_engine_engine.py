"""Knowledge Graph Engine with thread-safe in-memory storage."""

from __future__ import annotations

from threading import Lock

from app.knowledge_graph_engine.schemas import KnowledgeGraphRecord

# In-memory knowledge graph store keyed by user_id.
# Example:
# {
#     "billy": [
#         {
#             "graph_id": "graph_001",
#             "source_node": "user_billy",
#             "target_node": "project_jarvis_core",
#             "relationship_type": "owns",
#             "relationship_description": (
#                 "User Billy owns and leads the Jarvis Core project."
#             ),
#             "confidence_score": 95,
#             "importance_score": 88,
#             "status": "active",
#             "progress_percentage": 75,
#             "created_at": "2026-06-05T05:00:00",
#             "updated_at": "2026-06-05T05:10:00",
#         }
#     ]
# }
knowledge_graph_engine_db: dict[str, list[KnowledgeGraphRecord]] = {}


def normalize_graph_id(graph_id: str) -> str:
    """Normalize a graph ID for case-insensitive, whitespace-tolerant lookups."""
    return graph_id.strip().lower()


class KnowledgeGraphEngine:
    """Manage knowledge graph records stored in memory."""

    def __init__(self) -> None:
        self._lock = Lock()

    def graph_id_exists(self, user_id: str, graph_id: str) -> bool:
        """Return True if a record for this graph ID already exists."""
        with self._lock:
            return self._find_record_index(
                knowledge_graph_engine_db.get(user_id, []),
                graph_id,
            ) is not None

    def create_record(
        self,
        user_id: str,
        record: KnowledgeGraphRecord,
    ) -> KnowledgeGraphRecord:
        """Create and store a knowledge graph record for the given user."""
        with self._lock:
            user_records = knowledge_graph_engine_db.setdefault(user_id, [])
            user_records.append(record)

        return record

    def get_records(self, user_id: str) -> list[KnowledgeGraphRecord]:
        """Return all knowledge graph records for the given user."""
        with self._lock:
            return list(knowledge_graph_engine_db.get(user_id, []))

    def get_record(
        self,
        user_id: str,
        graph_id: str,
    ) -> KnowledgeGraphRecord | None:
        """Return one knowledge graph record by ID for the given user."""
        with self._lock:
            return self._find_record(user_id, graph_id)

    def update_record(
        self,
        user_id: str,
        graph_id: str,
        record: KnowledgeGraphRecord,
    ) -> KnowledgeGraphRecord | None:
        """Replace an existing knowledge graph record with a new version."""
        with self._lock:
            user_records = knowledge_graph_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, graph_id)
            if index is None:
                return None

            user_records[index] = record

        return record

    def delete_record(
        self,
        user_id: str,
        graph_id: str,
    ) -> KnowledgeGraphRecord | None:
        """Delete and return a knowledge graph record by ID."""
        with self._lock:
            user_records = knowledge_graph_engine_db.get(user_id)
            if user_records is None:
                return None

            index = self._find_record_index(user_records, graph_id)
            if index is None:
                return None

            return user_records.pop(index)

    def _find_record(
        self,
        user_id: str,
        graph_id: str,
    ) -> KnowledgeGraphRecord | None:
        """Locate a knowledge graph record in the user's list by ID."""
        user_records = knowledge_graph_engine_db.get(user_id, [])
        index = self._find_record_index(user_records, graph_id)
        if index is None:
            return None
        return user_records[index]

    @staticmethod
    def _find_record_index(
        user_records: list[KnowledgeGraphRecord],
        graph_id: str,
    ) -> int | None:
        """Return the list index for a graph ID, if it exists."""
        normalized_id = normalize_graph_id(graph_id)
        for index, record in enumerate(user_records):
            if normalize_graph_id(record.graph_id) == normalized_id:
                return index
        return None
