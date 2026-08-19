"""Memory & Personalization Engine — fast in-process per-user stores.

Design goals:
- O(1) hot-path updates (voice commands must stay fast)
- Strict user isolation
- Hosts never see internal storage — only public API / turn replies
"""

from __future__ import annotations

import logging
import re
import threading
import time
import unicodedata
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("jarvis.memory")

_MAX_SHORT_TURNS = 24
_MAX_NOTES = 40

_LAYER_KEYS = {
    "short": "memory.enabled.short",
    "long": "memory.enabled.long",
    "funet": "memory.enabled.funet",
    "prefs": "memory.enabled.prefs",
}

_SCREEN_TO_ACTION: dict[str, str] = {
    "home": "OPEN_HOME",
    "accueil": "OPEN_HOME",
    "chat": "OPEN_CHAT",
    "messages": "OPEN_CHAT",
    "flow": "OPEN_FLOW",
    "discover": "OPEN_DISCOVER",
    "decouvrir": "OPEN_DISCOVER",
    "fusion": "OPEN_FUSION",
    "me": "OPEN_ME",
    "moi": "OPEN_ME",
    "profil": "OPEN_ME",
    "publish": "CREATE_POST",
    "search": "SEARCH_USER",
}

_ACTION_TO_SCREEN: dict[str, str] = {
    "OPEN_HOME": "home",
    "OPEN_CHAT": "chat",
    "OPEN_FLOW": "flow",
    "OPEN_DISCOVER": "discover",
    "OPEN_FUSION": "fusion",
    "OPEN_ME": "me",
    "CREATE_POST": "publish",
    "SEARCH_USER": "search",
}

_ACTION_CONFIRM: dict[str, str] = {
    "OPEN_HOME": "J'ouvre Home.",
    "OPEN_CHAT": "J'ouvre Chat.",
    "OPEN_FLOW": "J'ouvre Flow.",
    "OPEN_DISCOVER": "J'ouvre Découvrir.",
    "OPEN_FUSION": "J'ouvre Fusion.",
    "OPEN_ME": "J'ouvre votre profil.",
    "CREATE_POST": "J'ouvre la publication.",
    "SEARCH_USER": "Je lance la recherche.",
}

_NAV_ACTIONS = frozenset(_ACTION_TO_SCREEN.keys())


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").strip())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = text.lower().replace("'", " ").replace("\u2019", " ").replace("-", " ")
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _normalize_screen(raw: Any) -> str | None:
    if raw is None:
        return None
    value = _norm(str(raw))
    if not value:
        return None
    # Map known aliases
    for key, action in _SCREEN_TO_ACTION.items():
        if value == key or value.endswith(key):
            return _ACTION_TO_SCREEN.get(action, key)
    return value.split()[-1]


@dataclass
class ShortTermMemory:
    last_action: str | None = None
    last_command_text: str | None = None
    last_message: str | None = None
    last_payload: dict[str, Any] = field(default_factory=dict)
    last_content_id: str | None = None
    last_contact: str | None = None
    last_focus_kind: str | None = None  # user | content | screen | action
    last_focus_id: str | None = None
    last_focus_label: str | None = None
    topic: str | None = None
    turns: deque[dict[str, Any]] = field(
        default_factory=lambda: deque(maxlen=_MAX_SHORT_TURNS)
    )


@dataclass
class LongTermMemory:
    preferences: dict[str, Any] = field(default_factory=dict)
    screen_visits: Counter[str] = field(default_factory=Counter)
    action_counts: Counter[str] = field(default_factory=Counter)
    topic_affinity: Counter[str] = field(default_factory=Counter)
    notes: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ContextMemory:
    current_screen: str | None = None
    previous_screen: str | None = None
    in_progress_action: str | None = None
    last_event: str | None = None
    updated_at: float = 0.0


@dataclass
class UserMemoryBundle:
    short: ShortTermMemory = field(default_factory=ShortTermMemory)
    long: LongTermMemory = field(default_factory=LongTermMemory)
    context: ContextMemory = field(default_factory=ContextMemory)


class MemoryPersonalizationEngine:
    """Per-user short / long / context memory + light personalization."""

    def __init__(self) -> None:
        self._users: dict[str, UserMemoryBundle] = defaultdict(UserMemoryBundle)
        self._lock = threading.RLock()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _bundle(self, user_id: str) -> UserMemoryBundle:
        return self._users[user_id]

    # ------------------------------------------------------------------
    # Context (situational)
    # ------------------------------------------------------------------

    def update_context_from_snapshot(
        self,
        user_id: str,
        snapshot: dict[str, Any] | None,
    ) -> None:
        if not snapshot:
            return
        with self._lock:
            bundle = self._bundle(user_id)
            screen = _normalize_screen(
                snapshot.get("current_screen") or snapshot.get("screen")
            )
            if screen and screen != bundle.context.current_screen:
                if bundle.context.current_screen:
                    bundle.context.previous_screen = bundle.context.current_screen
                bundle.context.current_screen = screen
                bundle.long.screen_visits[screen] += 1
            topic = snapshot.get("topic") or snapshot.get("interest")
            if isinstance(topic, str) and topic.strip():
                bundle.long.topic_affinity[_norm(topic)] += 1
            bundle.context.updated_at = time.time()

    def ingest_event(
        self,
        user_id: str,
        *,
        event_type: str,
        screen: str | None = None,
        action: str | None = None,
        topic: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        with self._lock:
            bundle = self._bundle(user_id)
            bundle.context.last_event = event_type
            bundle.context.updated_at = time.time()
            if screen:
                norm_screen = _normalize_screen(screen)
                if norm_screen:
                    if (
                        bundle.context.current_screen
                        and norm_screen != bundle.context.current_screen
                    ):
                        bundle.context.previous_screen = bundle.context.current_screen
                    bundle.context.current_screen = norm_screen
                    if event_type in {"screen_open", "navigate", "action"}:
                        bundle.long.screen_visits[norm_screen] += 1
            if action:
                bundle.long.action_counts[action] += 1
                if action in _NAV_ACTIONS:
                    bundle.short.last_action = action
            if topic:
                bundle.long.topic_affinity[_norm(topic)] += 1
            if payload and payload.get("contentId"):
                bundle.short.last_content_id = str(payload["contentId"])
            if payload:
                from app.memory_personalization.context_assist import extract_contact_hint

                contact = extract_contact_hint("", payload)
                if contact:
                    bundle.short.last_contact = contact
                    bundle.short.last_focus_kind = "user"
                    bundle.short.last_focus_id = contact
                    bundle.short.last_focus_label = contact

    # ------------------------------------------------------------------
    # Learning from turns (hot path — must stay cheap)
    # ------------------------------------------------------------------

    def record_turn(
        self,
        user_id: str,
        *,
        text: str,
        action: str,
        message: str,
        payload: dict[str, Any] | None = None,
        success: bool = True,
    ) -> None:
        payload = payload or {}
        with self._lock:
            if not self._layer_enabled_unlocked(user_id, "short"):
                return
            bundle = self._bundle(user_id)
            turn = {
                "text": text,
                "action": action,
                "message": message,
                "success": success,
                "ts": time.time(),
            }
            bundle.short.turns.append(turn)
            bundle.short.last_command_text = text
            bundle.short.last_message = message
            bundle.short.last_payload = dict(payload)
            if payload.get("contentId"):
                bundle.short.last_content_id = str(payload["contentId"])
                bundle.short.last_focus_kind = "content"
                bundle.short.last_focus_id = str(payload["contentId"])
                bundle.short.last_focus_label = str(
                    payload.get("title") or payload["contentId"]
                )

            from app.memory_personalization.context_assist import extract_contact_hint

            contact = extract_contact_hint(text, payload)
            if contact:
                bundle.short.last_contact = contact
                bundle.short.last_focus_kind = "user"
                bundle.short.last_focus_id = contact
                bundle.short.last_focus_label = contact

            if success and action not in {None, "UNKNOWN", "CLARIFY", "CONVERSATION"}:
                bundle.short.last_action = action
                bundle.short.last_focus_kind = bundle.short.last_focus_kind or "action"
                if not bundle.short.last_focus_id:
                    bundle.short.last_focus_id = action
                    bundle.short.last_focus_label = action
                if self._layer_enabled_unlocked(user_id, "long"):
                    bundle.long.action_counts[action] += 1
                screen = _ACTION_TO_SCREEN.get(action)
                if screen and self._layer_enabled_unlocked(user_id, "funet"):
                    if (
                        bundle.context.current_screen
                        and screen != bundle.context.current_screen
                    ):
                        bundle.context.previous_screen = bundle.context.current_screen
                    bundle.context.current_screen = screen
                    bundle.long.screen_visits[screen] += 1
                bundle.context.in_progress_action = None
            elif action == "CLARIFY":
                bundle.context.in_progress_action = str(
                    (payload or {}).get("pending_action") or action
                )

    # ------------------------------------------------------------------
    # Referential / short-term resolution (for voice)
    # ------------------------------------------------------------------

    def resolve_referential_command(
        self,
        user_id: str,
        text: str,
    ) -> dict[str, Any] | None:
        """Map phrases like 'retourne là où j'étais' / 'ouvre le dernier'."""
        normalized = _norm(text)
        if not normalized:
            return None

        with self._lock:
            if not self._layer_enabled_unlocked(user_id, "short"):
                return None
            bundle = self._bundle(user_id)
            previous = bundle.context.previous_screen
            last_action = bundle.short.last_action
            last_content = bundle.short.last_content_id
            last_contact = bundle.short.last_contact
            last_focus_kind = bundle.short.last_focus_kind
            last_focus_id = bundle.short.last_focus_id
            last_focus_label = bundle.short.last_focus_label
            in_progress = bundle.context.in_progress_action

        # Preference utterance → long-term (authorized)
        from app.memory_personalization.context_assist import detect_preference_utterance

        pref = detect_preference_utterance(text)
        if pref and self.is_layer_enabled(user_id, "prefs"):
            self.set_preference(user_id, pref["key"], pref["value"])
            return {
                "success": True,
                "action": "CONVERSATION",
                "message": f"D'accord, je mémorise : {pref['label']}.",
                "payload": {
                    "memory": "preference",
                    "kind": "pref_learn",
                    "key": pref["key"],
                    "value": pref["value"],
                    "confidence": 0.95,
                },
                "requires_confirmation": False,
                "confidence": 0.95,
            }

        # "réponds-lui" / "réponds lui" / "écris-lui"
        if re.search(
            r"(?:repond(?:s|re)?|ecris|ecrire|message)\s*(?:-| )?lui\b|"
            r"(?:repond(?:s|re)?|ecris)\s+a\s+(?:lui|elle)\b",
            normalized,
        ):
            if last_contact:
                return {
                    "success": True,
                    "action": "SEARCH_USER",
                    "message": f"Je retrouve {last_contact} pour répondre.",
                    "payload": {
                        "memory": "short_term",
                        "kind": "reply_to_contact",
                        "query": last_contact,
                        "confidence": 0.92,
                    },
                    "requires_confirmation": False,
                    "confidence": 0.92,
                }
            return {
                "success": True,
                "action": "CLARIFY",
                "message": (
                    "Je ne sais pas à qui « lui » fait référence. "
                    "Indiquez un nom, ou cherchez d'abord quelqu'un."
                ),
                "payload": {"memory": "short_term", "kind": "missing_contact"},
                "requires_confirmation": True,
                "confidence": 0.85,
            }

        # "continue" / "poursuis"
        if re.search(r"^(?:continue|continuer|poursuis|poursuivre|reprends)$", normalized):
            if in_progress and in_progress not in {"CLARIFY"}:
                action = in_progress if in_progress in _NAV_ACTIONS else last_action
            else:
                action = last_action
            if action and action in _NAV_ACTIONS:
                return {
                    "success": True,
                    "action": action,
                    "message": _ACTION_CONFIRM.get(action, "Je continue."),
                    "payload": {
                        "memory": "short_term",
                        "kind": "continue",
                        "action": action,
                        "confidence": 0.9,
                    },
                    "requires_confirmation": False,
                    "confidence": 0.9,
                }
            return {
                "success": True,
                "action": "CLARIFY",
                "message": "Que souhaitez-vous continuer ?",
                "payload": {"memory": "short_term", "kind": "continue_unclear"},
                "requires_confirmation": True,
                "confidence": 0.8,
            }

        # "celui-là" / "l'autre" correction
        if re.search(
            r"(?:non[,.]?\s*)?(?:jarvis[,.]?\s*)?"
            r"(?:je\s+voulais\s+)?(?:l\s+)?autre|"
            r"(?:pas\s+celui|celui\s+la|celle\s+la)|"
            r"je\s+voulais\s+l\s+autre\s+publication",
            normalized,
        ):
            return {
                "success": True,
                "action": "CLARIFY",
                "message": (
                    "D'accord, je corrige. "
                    "Lequel voulez-vous : le précédent, ou précisez ?"
                ),
                "payload": {
                    "memory": "short_term",
                    "kind": "correction",
                    "previousFocus": last_focus_label,
                    "confidence": 0.88,
                },
                "requires_confirmation": True,
                "confidence": 0.88,
            }

        # "ouvre ça" / "montre ça" with focus
        if re.search(
            r"^(?:ouvre|ouvrir|montre|montrer|affiche|afficher|lance)\s+"
            r"(?:ca|cela|ceci|celui\s+la|celle\s+la)$",
            normalized,
        ):
            if last_focus_kind == "content" and last_content:
                return {
                    "success": True,
                    "action": "OPEN_CONTENT",
                    "message": "J'ouvre ça.",
                    "payload": {
                        "memory": "short_term",
                        "kind": "open_focus_content",
                        "contentId": last_content,
                        "confidence": 0.91,
                    },
                    "requires_confirmation": False,
                    "confidence": 0.91,
                }
            if last_focus_kind == "user" and last_contact:
                return {
                    "success": True,
                    "action": "SEARCH_USER",
                    "message": f"J'ouvre le profil de {last_contact}.",
                    "payload": {
                        "memory": "short_term",
                        "kind": "open_focus_user",
                        "query": last_contact,
                        "confidence": 0.9,
                    },
                    "requires_confirmation": False,
                    "confidence": 0.9,
                }
            if last_action and last_action in _NAV_ACTIONS:
                return {
                    "success": True,
                    "action": last_action,
                    "message": _ACTION_CONFIRM.get(last_action, "J'ouvre ça."),
                    "payload": {
                        "memory": "short_term",
                        "kind": "open_focus_action",
                        "action": last_action,
                        "confidence": 0.88,
                    },
                    "requires_confirmation": False,
                    "confidence": 0.88,
                }
            return {
                "success": True,
                "action": "CLARIFY",
                "message": (
                    "Je n'ai pas bien compris « ça ». "
                    "Voulez-vous ouvrir Chat, Flow ou Home ?"
                ),
                "payload": {"memory": "short_term", "kind": "deixis_unclear"},
                "requires_confirmation": True,
                "confidence": 0.7,
            }

        # Return to previous place
        if re.search(
            r"(?:retourne|revenir|reviens|ramene|ramener).*(?:ou|la|y)|"
            r"(?:la\s+ou\s+j\s+etais|la\s+ou\s+je\s+etais|"
            r"page\s+precedente|ecran\s+precedent)",
            normalized,
        ):
            target_screen = previous
            if not target_screen and last_action:
                # If we only have last action, go there again
                target_screen = _ACTION_TO_SCREEN.get(last_action)
            if not target_screen:
                return {
                    "success": True,
                    "action": "CLARIFY",
                    "message": (
                        "Je n'ai pas encore de page précédente en mémoire. "
                        "Où souhaitez-vous aller ?"
                    ),
                    "payload": {"memory": "short_term", "kind": "missing_previous"},
                    "requires_confirmation": True,
                    "confidence": 0.9,
                }
            action = _SCREEN_TO_ACTION.get(target_screen, "OPEN_HOME")
            if action not in _NAV_ACTIONS:
                action = "OPEN_HOME"
            return {
                "success": True,
                "action": action,
                "message": f"Je vous ramène sur {target_screen}.",
                "payload": {
                    "memory": "short_term",
                    "kind": "return_previous",
                    "screen": target_screen,
                },
                "requires_confirmation": False,
                "confidence": 0.95,
            }

        # Open the last thing
        if re.search(
            r"(?:ouvre|ouvrir|montre|montrer|affiche|afficher)\s+"
            r"(?:le\s+dernier|la\s+derniere|le\s+precedent|la\s+precedente|"
            r"ca\s+encore|cela\s+encore)|"
            r"^(?:le\s+dernier|la\s+derniere|encore)$",
            normalized,
        ):
            if last_content:
                return {
                    "success": True,
                    "action": "OPEN_CONTENT",
                    "message": "J'ouvre le dernier contenu.",
                    "payload": {
                        "memory": "short_term",
                        "kind": "open_last_content",
                        "contentId": last_content,
                    },
                    "requires_confirmation": False,
                    "confidence": 0.93,
                }
            if last_action and last_action in _NAV_ACTIONS:
                return {
                    "success": True,
                    "action": last_action,
                    "message": _ACTION_CONFIRM.get(
                        last_action, "Je rouvre la dernière action."
                    ),
                    "payload": {
                        "memory": "short_term",
                        "kind": "open_last_action",
                        "action": last_action,
                    },
                    "requires_confirmation": False,
                    "confidence": 0.93,
                }
            return {
                "success": True,
                "action": "CLARIFY",
                "message": (
                    "Je n'ai pas de dernière action en mémoire. "
                    "Que voulez-vous ouvrir ?"
                ),
                "payload": {"memory": "short_term", "kind": "missing_last"},
                "requires_confirmation": True,
                "confidence": 0.9,
            }

        _ = (last_focus_id,)
        return None

    # ------------------------------------------------------------------
    # Memory Q&A
    # ------------------------------------------------------------------

    def answer_memory_question(
        self,
        user_id: str,
        text: str,
    ) -> dict[str, Any] | None:
        normalized = _norm(text)
        if not normalized:
            return None

        with self._lock:
            bundle = self._bundle(user_id)
            top_screens = bundle.long.screen_visits.most_common(3)
            top_topics = bundle.long.topic_affinity.most_common(3)
            last_action = bundle.short.last_action
            current = bundle.context.current_screen
            previous = bundle.context.previous_screen
            prefs = dict(bundle.long.preferences)
            last_text = bundle.short.last_command_text
            notes = list(bundle.long.notes[-5:])

        # Most used page
        if re.search(
            r"(?:page|ecran|onglet).*(?:plus|souvent|frequen)|"
            r"(?:j\s+utilise|utilise).*(?:plus|souvent)|"
            r"ou\s+je\s+vais\s+le\s+plus",
            normalized,
        ):
            if not top_screens:
                msg = (
                    "Je n'ai pas encore assez d'habitudes enregistrées. "
                    "Continuez à utiliser FUNET et je m'en souviendrai."
                )
            else:
                name, count = top_screens[0]
                msg = (
                    f"La page que vous utilisez le plus est {name} "
                    f"({count} fois dans ma mémoire)."
                )
                if len(top_screens) > 1:
                    others = ", ".join(f"{n} ({c})" for n, c in top_screens[1:])
                    msg += f" Ensuite : {others}."
            return _conversation(msg, {"memory": "long_term", "kind": "top_screen"})

        # Preferred contents / topics
        if re.search(
            r"(?:contenus?|sujets?|themes?).*(?:prefer|aime|interessen)|"
            r"(?:je\s+prefer|mes\s+preferences?\s+de\s+contenu)",
            normalized,
        ):
            if top_topics:
                topics = ", ".join(t for t, _ in top_topics)
                msg = (
                    "D'après vos habitudes, vous semblez vous intéresser "
                    f"surtout à : {topics}."
                )
            elif prefs.get("favorite_topic"):
                fav = prefs["favorite_topic"]
                msg = f"Vous avez indiqué préférer les contenus « {fav} »."
            else:
                msg = (
                    "Je n'ai pas encore de préférences de contenu claires. "
                    "Dites-moi ce que vous aimez, ou explorez Flow / Découvrir."
                )
            return _conversation(msg, {"memory": "long_term", "kind": "topics"})

        # Last action
        if re.search(
            r"(?:derniere?\s+action|ma\s+derniere\s+action|"
            r"qu\s+est\s+ce\s+que\s+je\s+viens\s+de\s+faire|"
            r"qu\s+ai\s+je\s+fait)",
            normalized,
        ):
            if last_action:
                msg = f"Votre dernière action était : {last_action}."
                if last_text:
                    msg += f" Commande : « {last_text} »."
            else:
                msg = "Je n'ai pas encore de dernière action en mémoire."
            return _conversation(msg, {"memory": "short_term", "kind": "last_action"})

        # What was I doing
        if re.search(
            r"(?:rappelle|rappel).*(?:faisais|faisait|fais)|"
            r"(?:ce\s+que\s+je\s+faisais|ou\s+j\s+en\s+etais|"
            r"contexte\s+actuel)",
            normalized,
        ):
            parts: list[str] = []
            if current:
                parts.append(f"vous êtes sur {current}")
            if previous:
                parts.append(f"avant cela : {previous}")
            if last_action:
                parts.append(f"dernière action : {last_action}")
            if notes:
                parts.append(f"note récente : {notes[-1].get('text')}")
            if not parts:
                msg = "Je n'ai pas encore de contexte à rappeler."
            else:
                msg = "Voici où vous en étiez : " + " ; ".join(parts) + "."
            return _conversation(msg, {"memory": "context", "kind": "resume"})

        # Explicit preference questions
        if re.search(r"(?:quelle\s+est\s+ma\s+preference|mes\s+preferences)", normalized):
            if not prefs:
                msg = "Aucune préférence enregistrée pour le moment."
            else:
                rendered = ", ".join(f"{k}={v}" for k, v in list(prefs.items())[:8])
                msg = f"Vos préférences : {rendered}."
            return _conversation(msg, {"memory": "long_term", "kind": "prefs"})

        return None

    # ------------------------------------------------------------------
    # Preferences / notes / wipe
    # ------------------------------------------------------------------

    def set_preference(self, user_id: str, key: str, value: Any) -> None:
        key = (key or "").strip()
        if not key:
            raise ValueError("preference key required")
        with self._lock:
            self._bundle(user_id).long.preferences[key] = value

    def get_preference(self, user_id: str, key: str) -> Any | None:
        with self._lock:
            return self._bundle(user_id).long.preferences.get(key)

    def get_preferences(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            return dict(self._bundle(user_id).long.preferences)

    def delete_preference(self, user_id: str, key: str) -> bool:
        with self._lock:
            prefs = self._bundle(user_id).long.preferences
            if key in prefs:
                del prefs[key]
                return True
            return False

    def remember(
        self,
        user_id: str,
        text: str,
        *,
        kind: str = "note",
        metadata: dict[str, Any] | None = None,
        consent_store: bool = True,
    ) -> dict[str, Any]:
        if not consent_store:
            return {
                "ok": False,
                "message": "Enregistrement refusé — consentStore requis.",
            }
        if not self.is_layer_enabled(user_id, "long"):
            return {
                "ok": False,
                "message": "Mémoire longue désactivée par l'utilisateur.",
            }
        import uuid

        note = {
            "id": f"n_{uuid.uuid4().hex[:10]}",
            "text": text.strip(),
            "kind": kind,
            "metadata": metadata or {},
            "ts": time.time(),
            "confidence": float((metadata or {}).get("confidence") or 0.9),
        }
        with self._lock:
            notes = self._bundle(user_id).long.notes
            notes.append(note)
            if len(notes) > _MAX_NOTES:
                del notes[: len(notes) - _MAX_NOTES]
            # Light preference learning from explicit notes
            if self._layer_enabled_unlocked(user_id, "prefs"):
                lowered = _norm(text)
                if "sombre" in lowered or "dark" in lowered:
                    self._bundle(user_id).long.preferences.setdefault("theme", "dark")
                if "clair" in lowered or "light" in lowered:
                    self._bundle(user_id).long.preferences.setdefault("theme", "light")
                for screen, action in _SCREEN_TO_ACTION.items():
                    if re.search(rf"prefer.*\b{re.escape(screen)}\b", lowered):
                        self._bundle(user_id).long.preferences["default_tab"] = (
                            _ACTION_TO_SCREEN.get(action, screen)
                        )
        return note

    def wipe_user(self, user_id: str) -> None:
        with self._lock:
            self._users.pop(user_id, None)
        logger.info("memory_wiped user=%s", user_id)

    # ------------------------------------------------------------------
    # Étape 15 — Context Memory management / search / layers
    # ------------------------------------------------------------------

    def is_layer_enabled(self, user_id: str, layer: str) -> bool:
        with self._lock:
            return self._layer_enabled_unlocked(user_id, layer)

    def _layer_enabled_unlocked(self, user_id: str, layer: str) -> bool:
        key = _LAYER_KEYS.get(layer)
        if not key:
            return True
        prefs = self._bundle(user_id).long.preferences
        val = prefs.get(key)
        if val is None:
            return True
        return bool(val)

    def set_layer_enabled(self, user_id: str, layer: str, enabled: bool) -> dict[str, Any]:
        key = _LAYER_KEYS.get(layer)
        if not key:
            return {"ok": False, "message": f"Couche inconnue : {layer}"}
        self.set_preference(user_id, key, bool(enabled))
        return {
            "ok": True,
            "message": f"Mémoire « {layer} » {'activée' if enabled else 'désactivée'}.",
            "layer": layer,
            "enabled": enabled,
        }

    def list_items(
        self,
        user_id: str,
        *,
        kind: str | None = None,
        limit: int = 40,
    ) -> list[dict[str, Any]]:
        with self._lock:
            bundle = self._bundle(user_id)
            items: list[dict[str, Any]] = []
            for note in bundle.long.notes:
                if kind and note.get("kind") != kind:
                    continue
                items.append(
                    {
                        "id": note.get("id"),
                        "type": "note",
                        "kind": note.get("kind"),
                        "text": note.get("text"),
                        "confidence": note.get("confidence", 0.9),
                        "ts": note.get("ts"),
                    }
                )
            if kind in (None, "preference"):
                for k, v in bundle.long.preferences.items():
                    if k.startswith("memory.enabled."):
                        continue
                    items.append(
                        {
                            "id": f"pref:{k}",
                            "type": "preference",
                            "kind": "preference",
                            "text": f"{k}={v}",
                            "key": k,
                            "value": v,
                            "confidence": 1.0,
                        }
                    )
            return items[: max(1, limit)]

    def forget_item(self, user_id: str, item_id: str) -> dict[str, Any]:
        item_id = (item_id or "").strip()
        if not item_id:
            return {"ok": False, "message": "Identifiant requis."}
        with self._lock:
            bundle = self._bundle(user_id)
            if item_id.startswith("pref:"):
                key = item_id[5:]
                if key in bundle.long.preferences:
                    del bundle.long.preferences[key]
                    return {"ok": True, "message": f"Préférence « {key} » oubliée."}
                return {"ok": False, "message": "Préférence introuvable."}
            notes = bundle.long.notes
            for i, note in enumerate(notes):
                if note.get("id") == item_id:
                    notes.pop(i)
                    return {"ok": True, "message": "Souvenir oublié."}
            return {"ok": False, "message": "Souvenir introuvable."}

    def search_memory(
        self,
        user_id: str,
        query: str,
        *,
        limit: int = 8,
        min_score: float = 0.28,
    ) -> dict[str, Any]:
        """Semantic-ish search over notes + prefs + recent turns (no paid LLM)."""
        from app.memory_personalization.context_assist import score_text_match

        started = time.perf_counter()
        q = (query or "").strip()
        if not q:
            return {
                "success": True,
                "message": "Requête vide.",
                "results": [],
                "latencyMs": 0,
                "autoApplied": False,
            }
        hits: list[dict[str, Any]] = []
        with self._lock:
            bundle = self._bundle(user_id)
            for note in bundle.long.notes:
                score = score_text_match(q, str(note.get("text") or ""))
                if score >= min_score:
                    hits.append(
                        {
                            "id": note.get("id"),
                            "type": "note",
                            "text": note.get("text"),
                            "score": round(score, 3),
                            "confidence": note.get("confidence", 0.9),
                        }
                    )
            for k, v in bundle.long.preferences.items():
                blob = f"{k} {v}"
                score = score_text_match(q, blob)
                if score >= min_score:
                    hits.append(
                        {
                            "id": f"pref:{k}",
                            "type": "preference",
                            "text": f"{k}={v}",
                            "score": round(score, 3),
                            "confidence": 1.0,
                        }
                    )
            for turn in list(bundle.short.turns)[-12:]:
                blob = f"{turn.get('text')} {turn.get('action')} {turn.get('message')}"
                score = score_text_match(q, blob)
                if score >= min_score:
                    hits.append(
                        {
                            "id": f"turn:{turn.get('ts')}",
                            "type": "turn",
                            "text": turn.get("text"),
                            "action": turn.get("action"),
                            "score": round(score, 3),
                            "confidence": 0.75,
                        }
                    )
        hits.sort(key=lambda h: -float(h["score"]))
        hits = hits[:limit]
        return {
            "success": True,
            "message": (
                f"{len(hits)} résultat(s) mémoire."
                if hits
                else "Aucun souvenir pertinent trouvé."
            ),
            "results": hits,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "autoApplied": False,
            "ephemeral": True,
            "payload": {"invented": False, "search": True},
        }

    def analyze_context(self, user_id: str, text: str = "") -> dict[str, Any]:
        """Public context snapshot + optional referential resolve."""
        started = time.perf_counter()
        ctx = self.get_context(user_id)
        resolved = None
        if text.strip():
            resolved = self.resolve_referential_command(user_id, text)
        return {
            "success": True,
            "message": "Contexte mémoire analysé.",
            "context": ctx,
            "resolved": resolved,
            "layers": {
                layer: self.is_layer_enabled(user_id, layer)
                for layer in _LAYER_KEYS
            },
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "autoApplied": False,
            "ephemeral": True,
        }

    # ------------------------------------------------------------------
    # Read models
    # ------------------------------------------------------------------

    def get_context(self, user_id: str) -> dict[str, Any]:
        with self._lock:
            bundle = self._bundle(user_id)
            top = [
                {"screen": name, "count": count}
                for name, count in bundle.long.screen_visits.most_common(5)
            ]
            recent = list(bundle.short.turns)[-8:]
            return {
                "userId": user_id,
                "currentScreen": bundle.context.current_screen,
                "previousScreen": bundle.context.previous_screen,
                "lastAction": bundle.short.last_action,
                "lastCommandText": bundle.short.last_command_text,
                "lastContact": bundle.short.last_contact,
                "lastFocusKind": bundle.short.last_focus_kind,
                "lastFocusLabel": bundle.short.last_focus_label,
                "inProgressAction": bundle.context.in_progress_action,
                "preferences": dict(bundle.long.preferences),
                "topScreens": top,
                "recentTurns": recent,
                "layers": {
                    layer: self._layer_enabled_unlocked(user_id, layer)
                    for layer in _LAYER_KEYS
                },
            }

    def get_summary(self, user_id: str) -> dict[str, Any]:
        ctx = self.get_context(user_id)
        with self._lock:
            notes_count = len(self._bundle(user_id).long.notes)
            top_topics = self._bundle(user_id).long.topic_affinity.most_common(1)
        top_screen = ctx["topScreens"][0]["screen"] if ctx["topScreens"] else None
        parts: list[str] = []
        if top_screen:
            parts.append(f"page favorite : {top_screen}")
        if ctx["lastAction"]:
            parts.append(f"dernière action : {ctx['lastAction']}")
        if ctx["preferences"]:
            parts.append(f"{len(ctx['preferences'])} préférence(s)")
        if top_topics:
            parts.append(f"intérêt : {top_topics[0][0]}")
        summary = (
            " ; ".join(parts)
            if parts
            else "Mémoire encore vide pour cet utilisateur."
        )
        return {
            "userId": user_id,
            "summary": summary,
            "topScreen": top_screen,
            "lastAction": ctx["lastAction"],
            "preferences": ctx["preferences"],
            "notesCount": notes_count,
        }

    # ------------------------------------------------------------------
    # Personalization (cheap string adaptation)
    # ------------------------------------------------------------------

    def personalize_message(
        self,
        user_id: str,
        message: str,
        *,
        action: str | None = None,
    ) -> str:
        base = (message or "").strip()
        if not base:
            return base
        # Keep navigation confirms short — no latency / verbosity on voice.
        if action and action in _NAV_ACTIONS:
            return base
        if action in {"CLARIFY", "UNKNOWN", "CREATE_POST", "SEARCH_USER"}:
            return base

        with self._lock:
            bundle = self._bundle(user_id)
            top_topics = bundle.long.topic_affinity.most_common(1)
            top_screens = bundle.long.screen_visits.most_common(1)
            theme = bundle.long.preferences.get("theme")

        extras: list[str] = []
        if top_topics and action == "CONVERSATION":
            topic = top_topics[0][0]
            if topic and topic not in _norm(base):
                extras.append(
                    "Je vois que vous consultez souvent des contenus "
                    f"« {topic} »."
                )
        if theme == "dark" and "sombre" not in _norm(base) and action == "CONVERSATION":
            # Very light touch — only when chatting
            pass
        if top_screens and action == "CONVERSATION" and not extras:
            screen = top_screens[0][0]
            if screen and re.search(r"publication|contenu|tendance", _norm(base)):
                extras.append(
                    f"Comme vous passez souvent par {screen}, "
                    "voici ce qui pourrait vous intéresser."
                )

        if not extras:
            return base
        return f"{base} {extras[0]}"


def _conversation(message: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "success": True,
        "action": "CONVERSATION",
        "message": message,
        "payload": payload,
        "requires_confirmation": False,
        "confidence": 0.92,
    }
