from app.chat.chat_engine import ChatEngine
from app.chat.conversation_history import ConversationHistory
from app.consciousness.goal_engine import GoalEngine
from app.consciousness.habit_engine import HabitEngine
from app.consciousness.mood_engine import MoodEngine
from app.context.context_engine import ContextEngine
from app.jarvis_command.assistant_engine import process_funet_assistant
from app.memory.memory_engine import MemoryEngine
from app.official_knowledge.official_knowledge_base import OfficialKnowledgeBase
from app.personality.personality_engine import PersonalityEngine
from app.world_model_engine.world_model_engine_engine import FunetRealtimeAwareness


def _assistant(text: str) -> dict:
    chat = ChatEngine(
        memory_engine=MemoryEngine(),
        mood_engine=MoodEngine(),
        goal_engine=GoalEngine(),
        habit_engine=HabitEngine(),
        conversation_history=ConversationHistory(),
    )
    return process_funet_assistant(
        user_id="test_user",
        text=text,
        source="test",
        context={},
        chat_engine=chat,
        personality_engine=PersonalityEngine(),
        awareness=FunetRealtimeAwareness(),
        funet_context_engine=ContextEngine(),
        official_knowledge=OfficialKnowledgeBase(),
    )


def test_assistant_uses_official_knowledge_for_funet():
    result = _assistant("C'est quoi FUNET ?")
    assert result["success"] is True
    assert result["action"] == "CONVERSATION"
    assert result["payload"]["kind"] == "official_knowledge"
    assert "Fusion Internet" in result["message"]


def test_assistant_refuses_private_fortune():
    result = _assistant("Quelle est la fortune de Billy Kukaba ?")
    assert result["payload"]["kind"] == "official_knowledge"
    assert result["payload"]["isPrivate"] is True
    assert "pas rendue publique" in result["message"]
