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


# FUNET realtime awareness — live snapshot from the mobile client.
_funet_snapshots: dict[str, dict] = {}
_pending_proposals: dict[str, dict] = {}


class FunetRealtimeAwareness:
    """Query FUNET state snapshots for Jarvis Realtime Awareness."""

    def __init__(self) -> None:
        self._lock = Lock()

    def update_snapshot(self, user_id: str, snapshot: dict) -> None:
        with self._lock:
            _funet_snapshots[user_id] = snapshot

    def get_snapshot(self, user_id: str) -> dict:
        with self._lock:
            return dict(_funet_snapshots.get(user_id, {}))

    def set_pending_proposal(self, user_id: str, proposal: dict) -> None:
        with self._lock:
            _pending_proposals[user_id] = proposal

    def pop_pending_proposal(self, user_id: str) -> dict | None:
        with self._lock:
            return _pending_proposals.pop(user_id, None)

    def get_pending_proposal(self, user_id: str) -> dict | None:
        with self._lock:
            proposal = _pending_proposals.get(user_id)
            return dict(proposal) if proposal else None

    def query(self, user_id: str, text: str) -> dict | None:
        snapshot = self.get_snapshot(user_id)
        if not snapshot:
            return None

        normalized = text.strip().lower()
        normalized = normalized.replace("'", " ").replace("’", " ")

        if self._is_confirmation(normalized):
            pending = self.pop_pending_proposal(user_id)
            if pending:
                return {
                    "success": True,
                    "action": pending.get("confirm_action", "OPEN_CONTENT"),
                    "message": pending.get("confirm_message", "Très bien, je l'ouvre."),
                    "payload": pending.get("payload", {}),
                    "requires_confirmation": False,
                }
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": "D'accord. Que veux-tu faire ensuite ?",
                "payload": {},
                "requires_confirmation": False,
            }

        if self._is_rejection(normalized):
            self.pop_pending_proposal(user_id)
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": "Très bien, je n'exécute rien.",
                "payload": {},
                "requires_confirmation": False,
            }

        if self._asks_most_liked(normalized):
            return self._top_content_response(
                user_id,
                snapshot,
                key="likes",
                label="le plus aimé",
            )

        if self._asks_most_viewed(normalized):
            return self._top_content_response(
                user_id,
                snapshot,
                key="views",
                label="le plus vu",
            )

        if self._asks_active_users(normalized):
            users = snapshot.get("active_users", [])
            if not users:
                return None
            names = ", ".join(users[:3])
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": f"Les créateurs les plus actifs : {names}.",
                "payload": {},
                "requires_confirmation": False,
            }

        if self._asks_lives(normalized):
            lives = snapshot.get("live_streams", [])
            if not lives:
                return {
                    "success": True,
                    "action": "CONVERSATION",
                    "message": "Aucun live en cours pour le moment.",
                    "payload": {},
                    "requires_confirmation": False,
                }
            top = lives[0]
            title = top.get("title", "un live")
            viewers = top.get("viewer_count", 0)
            proposal = {
                "confirm_action": "OPEN_LIVE",
                "confirm_message": f"J'ouvre le live {title}.",
                "payload": {"liveId": top.get("id", "")},
            }
            self.set_pending_proposal(user_id, proposal)
            return {
                "success": True,
                "action": "PROPOSE_OPEN",
                "message": (
                    f"Le live le plus suivi est « {title} » avec "
                    f"{viewers} spectateurs. Veux-tu que je l'ouvre ?"
                ),
                "payload": proposal["payload"],
                "requires_confirmation": True,
            }

        if self._asks_trends(normalized):
            trends = snapshot.get("trends", [])
            if not trends:
                return None
            top = trends[0]
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": f"La tendance FUNET du moment : {top}.",
                "payload": {},
                "requires_confirmation": False,
            }

        if self._asks_notifications(normalized):
            notes = snapshot.get("notifications", [])
            if not notes:
                return {
                    "success": True,
                    "action": "CONVERSATION",
                    "message": "Aucune notification récente importante.",
                    "payload": {},
                    "requires_confirmation": False,
                }
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": f"Alerte récente : {notes[0]}.",
                "payload": {},
                "requires_confirmation": False,
            }

        screen = snapshot.get("current_screen", "")
        if screen and self._asks_where_am_i(normalized):
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": f"Tu es sur l'écran {screen} dans FUNET.",
                "payload": {},
                "requires_confirmation": False,
            }

        return None

    def _top_content_response(
        self,
        user_id: str,
        snapshot: dict,
        *,
        key: str,
        label: str,
    ) -> dict:
        publications = snapshot.get("publications", [])
        if not publications:
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": "Je n'ai pas encore de contenu à analyser.",
                "payload": {},
                "requires_confirmation": False,
            }

        top = max(publications, key=lambda item: int(item.get(key, 0)))
        title = top.get("caption", "ce contenu")[:80]
        author = top.get("author", "un créateur")
        count = top.get(key, 0)
        proposal = {
            "confirm_action": "OPEN_CONTENT",
            "confirm_message": f"J'ouvre la publication de {author}.",
            "payload": {"contentId": top.get("id", "")},
        }
        self.set_pending_proposal(user_id, proposal)
        return {
            "success": True,
            "action": "PROPOSE_OPEN",
            "message": (
                f"Le contenu {label} est « {title} » de {author} "
                f"avec {count} {'likes' if key == 'likes' else 'vues'}. "
                "Veux-tu que je l'ouvre ?"
            ),
            "payload": proposal["payload"],
            "requires_confirmation": True,
        }

    @staticmethod
    def _is_confirmation(text: str) -> bool:
        return any(
            token in text
            for token in (
                "oui",
                "ouais",
                "ok",
                "d accord",
                "vas y",
                "go",
                "affirmatif",
                "bien sur",
                "volontiers",
            )
        )

    @staticmethod
    def _is_rejection(text: str) -> bool:
        return any(
            token in text
            for token in ("non", "nan", "pas maintenant", "annule", "laisse")
        )

    @staticmethod
    def _asks_most_liked(text: str) -> bool:
        return "plus aime" in text or "plus aimé" in text or "top like" in text

    @staticmethod
    def _asks_most_viewed(text: str) -> bool:
        return "plus vu" in text or "plus regarde" in text

    @staticmethod
    def _asks_active_users(text: str) -> bool:
        return "utilisateur" in text and ("actif" in text or "en ligne" in text)

    @staticmethod
    def _asks_lives(text: str) -> bool:
        return "live" in text

    @staticmethod
    def _asks_trends(text: str) -> bool:
        return "tendance" in text or "trend" in text

    @staticmethod
    def _asks_notifications(text: str) -> bool:
        return "notification" in text or "alerte" in text

    @staticmethod
    def _asks_where_am_i(text: str) -> bool:
        return "ou suis" in text or "quel ecran" in text or "quelle page" in text


funet_realtime_awareness = FunetRealtimeAwareness()
