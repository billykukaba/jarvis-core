from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.consciousness.goal_engine import GoalEngine, GoalRecord
from app.consciousness.habit_engine import HabitEngine, HabitPrediction
from app.consciousness.mood_engine import Mood, MoodEngine, MoodRecord
from app.memory.memory_engine import MemoryEngine
from app.chat.conversation_history import ConversationHistory, ConversationMessage


@dataclass(frozen=True)
class ChatContext:
    user_id: str
    memories: dict[str, Any]
    mood: MoodRecord
    goals: list[GoalRecord]
    habit_prediction: HabitPrediction
    conversation_history: list[ConversationMessage]


class ChatEngine:
    def __init__(
        self,
        memory_engine: MemoryEngine,
        mood_engine: MoodEngine,
        goal_engine: GoalEngine,
        habit_engine: HabitEngine,
        conversation_history: ConversationHistory,
    ) -> None:
        self._memory_engine = memory_engine
        self._mood_engine = mood_engine
        self._goal_engine = goal_engine
        self._habit_engine = habit_engine
        self._conversation_history = conversation_history

    def build_context_summary(self, user_id: str) -> ChatContext:
        return ChatContext(
            user_id=user_id,
            memories=self._memory_engine.get_all_memories(user_id),
            mood=self._mood_engine.get_user_mood(user_id),
            goals=self._goal_engine.get_goals(user_id),
            habit_prediction=self._habit_engine.predict_next_activity(user_id),
            conversation_history=self._conversation_history.get_messages(user_id),
        )

    def generate_reply(self, user_id: str, message: str) -> str:
        return self.generate_funet_reply(user_id=user_id, message=message)

    def generate_funet_reply(
        self,
        *,
        user_id: str,
        message: str,
        screen: str = "",
        snapshot: dict[str, Any] | None = None,
    ) -> str:
        context = self.build_context_summary(user_id)
        normalized = message.strip().lower()
        name = self._display_name(user_id, snapshot)
        reply_parts: list[str] = []

        greeting = self._french_greeting(name, normalized)
        if greeting:
            reply_parts.append(greeting)

        screen_hint = self._screen_context(screen)
        if screen_hint:
            reply_parts.append(screen_hint)

        help_reply = self._help_reply(normalized)
        if help_reply:
            reply_parts.append(help_reply)
        else:
            mood_reply = self._french_mood_reply(context.mood)
            if mood_reply:
                reply_parts.append(mood_reply)

        if not help_reply and self._asks_capabilities(normalized):
            reply_parts.append(self._capabilities_reply())

        if not reply_parts:
            reply_parts.append(
                f"{name}, je t'écoute. Tu peux me demander une action FUNET "
                "ou poser une question sur les tendances."
            )

        reply = " ".join(reply_parts)
        self._conversation_history.add_message(user_id, "user", message)
        self._conversation_history.add_message(user_id, "jarvis", reply)
        return reply

    def get_history(self, user_id: str) -> list[ConversationMessage]:
        return self._conversation_history.get_messages(user_id)

    @staticmethod
    def _display_name(user_id: str, snapshot: dict[str, Any] | None) -> str:
        if snapshot and snapshot.get("user_name"):
            return str(snapshot["user_name"])
        return user_id.replace("_", " ").replace("-", " ").title()

    @staticmethod
    def _french_greeting(name: str, message: str) -> str | None:
        if any(word in message for word in ("salut", "bonjour", "bonsoir", "coucou", "hey")):
            return f"Bonjour {name}."
        return None

    @staticmethod
    def _screen_context(screen: str) -> str | None:
        if not screen:
            return None
        labels = {
            "home": "Tu es sur Home.",
            "flow": "Tu es sur Flow.",
            "chat": "Tu es sur Chat.",
            "fusion": "Tu es sur Fusion.",
            "me": "Tu es sur ton profil.",
            "jarvis": "Tu es dans l'espace Jarvis.",
        }
        return labels.get(screen.lower())

    @staticmethod
    def _help_reply(message: str) -> str | None:
        if any(token in message for token in ("aide", "help", "comment ca marche", "comment ça marche")):
            return (
                "Je peux ouvrir Home, Chat ou Flow, publier, chercher un utilisateur, "
                "ou te résumer les tendances FUNET."
            )
        return None

    @staticmethod
    def _asks_capabilities(message: str) -> bool:
        return any(
            token in message
            for token in ("que peux tu", "que peux-tu", "tu fais quoi")
        )

    @staticmethod
    def _capabilities_reply() -> str:
        return (
            "Je suis Jarvis, l'assistant intelligent officiel de FUNET. "
            "Je t'aide à naviguer, répondre aux questions et exécuter des commandes."
        )

    @staticmethod
    def _french_mood_reply(mood: MoodRecord) -> str | None:
        if mood.mood == Mood.HAPPY:
            return "Tu as l'air en forme aujourd'hui."
        if mood.mood == Mood.TIRED:
            return "On peut rester simple et efficace."
        if mood.mood == Mood.SAD:
            return "Je reste discret et je t'accompagne au rythme que tu veux."
        return None

    @staticmethod
    def _greeting(name: str, message: str) -> str:
        normalized_message = message.strip().lower()
        if normalized_message.startswith(("hello", "hi", "hey")):
            return f"Hello {name}."

        return f"{name}, I hear you."

    @staticmethod
    def _mood_reply(mood: MoodRecord) -> str | None:
        if mood.mood == Mood.HAPPY:
            return "You seem happy today."
        if mood.mood == Mood.EXCITED:
            return "You sound excited."
        if mood.mood == Mood.SAD:
            return "I can tell this may be a difficult moment."
        if mood.mood == Mood.TIRED:
            return "You seem tired, so we can keep things simple."

        return None

    @staticmethod
    def _history_reply(history: list[ConversationMessage]) -> str | None:
        previous_user_messages = [
            message.content for message in history if message.role == "user"
        ]
        if not previous_user_messages:
            return None

        return f"Last time, you said: {previous_user_messages[-1]}"
