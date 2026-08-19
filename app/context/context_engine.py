from __future__ import annotations

from dataclasses import dataclass
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class UserContext:
    current_topic: str
    current_task: str
    current_project: str
    notes: str


_funet_runtime: dict[str, dict] = {}
_pending_proposals: dict[str, dict] = {}


class ContextEngine:
    def __init__(self) -> None:
        self._contexts: dict[str, UserContext] = {}
        self._lock = Lock()

    def store_context(self, user_id: str, context: UserContext) -> UserContext:
        with self._lock:
            self._contexts[user_id] = context

        return context

    def get_context(self, user_id: str) -> UserContext | None:
        with self._lock:
            return self._contexts.get(user_id)

    def update_context(self, user_id: str, context: UserContext) -> UserContext:
        return self.store_context(user_id, context)

    def update_funet_runtime(self, user_id: str, snapshot: dict[str, Any]) -> None:
        with self._lock:
            _funet_runtime[user_id] = snapshot

    def get_funet_runtime(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            return dict(_funet_runtime.get(user_id, {}))

    def clear_funet_runtime(self, user_id: str) -> None:
        with self._lock:
            _funet_runtime.pop(user_id, None)
            _pending_proposals.pop(user_id, None)

    def get_current_context(self, user_id: str) -> dict[str, Any]:
        return self.get_funet_runtime(user_id)

    def get_realtime_state(self, user_id: str) -> dict[str, Any]:
        return self.get_funet_runtime(user_id)

    def query_funet(self, user_id: str, text: str) -> dict[str, Any] | None:
        """Answer context-aware FUNET questions before generic command parsing."""
        snapshot = self.get_funet_runtime(user_id)
        if not snapshot:
            return None

        normalized = text.strip().lower().replace("'", " ").replace("’", " ")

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

        if self._asks_where_am_i(normalized):
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": self._location_description(snapshot),
                "payload": {},
                "requires_confirmation": False,
            }

        if self._asks_who_sent_message(normalized):
            senders = snapshot.get("unread_message_senders", [])
            if not senders:
                return {
                    "success": True,
                    "action": "CONVERSATION",
                    "message": "Tu n'as pas de nouveau message non lu pour le moment.",
                    "payload": {},
                    "requires_confirmation": False,
                }
            if len(senders) == 1:
                return {
                    "success": True,
                    "action": "CONVERSATION",
                    "message": f"{senders[0]} vient de t'envoyer un message.",
                    "payload": {},
                    "requires_confirmation": False,
                }
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": f"Tu as des messages de {', '.join(senders[:3])}.",
                "payload": {},
                "requires_confirmation": False,
            }

        if self._asks_open_popular(normalized):
            return self._open_content(snapshot, "most_popular_content", direct=True)

        if self._asks_open_most_liked(normalized):
            return self._open_content(snapshot, "most_liked_content", direct=True)

        if self._asks_most_liked(normalized):
            return self._open_content(snapshot, "most_liked_content", direct=False)

        if self._asks_most_viewed(normalized) or "plus populaire" in normalized:
            return self._open_content(snapshot, "most_popular_content", direct=False)

        if "live" in normalized:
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
            if "ouvre" in normalized or "ouvrir" in normalized:
                return {
                    "success": True,
                    "action": "OPEN_LIVE",
                    "message": f"J'ouvre le live {title}.",
                    "payload": {"liveId": top.get("id", "")},
                    "requires_confirmation": False,
                }
            proposal = {
                "confirm_action": "OPEN_LIVE",
                "confirm_message": f"J'ouvre le live {title}.",
                "payload": {"liveId": top.get("id", "")},
            }
            self.set_pending_proposal(user_id, proposal)
            return {
                "success": True,
                "action": "PROPOSE_OPEN",
                "message": f"Le live « {title} » est le plus suivi. Veux-tu que je l'ouvre ?",
                "payload": proposal["payload"],
                "requires_confirmation": True,
            }

        if "tendance" in normalized:
            topic = snapshot.get("trending_topic", "FUNET")
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": f"La tendance FUNET du moment : {topic}.",
                "payload": {},
                "requires_confirmation": False,
            }

        return None

    def set_pending_proposal(self, user_id: str, proposal: dict[str, Any]) -> None:
        with self._lock:
            _pending_proposals[user_id] = proposal

    def pop_pending_proposal(self, user_id: str) -> dict[str, Any] | None:
        with self._lock:
            return _pending_proposals.pop(user_id, None)

    def _open_content(
        self,
        snapshot: dict[str, Any],
        key: str,
        *,
        direct: bool,
    ) -> dict[str, Any]:
        content = snapshot.get(key) or {}
        if not content:
            publications = snapshot.get("publications", [])
            if publications:
                metric = "likes" if key == "most_liked_content" else "views"
                content = max(publications, key=lambda item: int(item.get(metric, 0)))
        if not content:
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": "Je n'ai pas encore de contenu à analyser.",
                "payload": {},
                "requires_confirmation": False,
            }

        caption = str(content.get("caption", "ce contenu"))[:80]
        author = content.get("author", "un créateur")
        content_id = content.get("id", "")

        if direct:
            return {
                "success": True,
                "action": "OPEN_CONTENT",
                "message": f"J'ouvre le contenu : « {caption} » de {author}.",
                "payload": {"contentId": content_id},
                "requires_confirmation": False,
            }

        proposal = {
            "confirm_action": "OPEN_CONTENT",
            "confirm_message": f"J'ouvre la publication de {author}.",
            "payload": {"contentId": content_id},
        }
        return {
            "success": True,
            "action": "PROPOSE_OPEN",
            "message": f"Le contenu est « {caption} » de {author}. Veux-tu que je l'ouvre ?",
            "payload": proposal["payload"],
            "requires_confirmation": True,
        }

    @staticmethod
    def _location_description(snapshot: dict[str, Any]) -> str:
        if snapshot.get("watching_live_title"):
            return f"Tu regardes actuellement le live « {snapshot['watching_live_title']} »."
        if snapshot.get("open_conversation_username"):
            return (
                "Tu es dans la conversation avec "
                f"{snapshot['open_conversation_username']}."
            )
        if snapshot.get("open_profile_username"):
            return f"Tu consultes le profil de {snapshot['open_profile_username']}."
        if snapshot.get("fusion_call_active"):
            participants = snapshot.get("fusion_call_participants", [])
            if participants:
                return f"Tu es en appel Fusion avec {', '.join(participants)}."
        screen = snapshot.get("current_screen", "home")
        labels = {
            "home": "Home",
            "flow": "Flow",
            "chat": "Chat",
            "fusion": "Fusion",
            "me": "Moi",
            "jarvis": "l'espace Jarvis",
        }
        return f"Tu es actuellement dans {labels.get(screen, screen)}."

    @staticmethod
    def _is_confirmation(text: str) -> bool:
        return any(
            token in text
            for token in ("oui", "ouais", "ok", "d accord", "vas y", "volontiers")
        )

    @staticmethod
    def _is_rejection(text: str) -> bool:
        return any(token in text for token in ("non", "annule", "pas maintenant"))

    @staticmethod
    def _asks_where_am_i(text: str) -> bool:
        return "ou suis" in text or "quel ecran" in text or "quelle page" in text

    @staticmethod
    def _asks_who_sent_message(text: str) -> bool:
        return ("qui" in text and "message" in text) or "qui m a envoye" in text

    @staticmethod
    def _asks_open_popular(text: str) -> bool:
        return ("ouvre" in text or "ouvrir" in text) and (
            "plus populaire" in text or "plus vu" in text
        )

    @staticmethod
    def _asks_open_most_liked(text: str) -> bool:
        return ("ouvre" in text or "ouvrir" in text) and "plus aime" in text

    @staticmethod
    def _asks_most_liked(text: str) -> bool:
        return "plus aime" in text or "plus aimé" in text

    @staticmethod
    def _asks_most_viewed(text: str) -> bool:
        return "plus vu" in text
