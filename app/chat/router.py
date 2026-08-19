from fastapi import APIRouter

from app.chat.schemas import (
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
    ConversationMessageResponse,
)
from app.services.engine_registry import (
    chat_engine,
    official_knowledge_base,
    personality_engine,
)

router = APIRouter(tags=["chat"])


@router.post("/chat/{user_id}", response_model=ChatResponse)
async def chat(user_id: str, request: ChatRequest) -> ChatResponse:
    history = request.context.get("conversation_history")
    history_list = history if isinstance(history, list) else None
    knowledge_hit = official_knowledge_base.query_with_context(
        request.message,
        history_list,
    )
    if knowledge_hit is not None:
        styled = personality_engine.style_reply(user_id, knowledge_hit.answer)
        return ChatResponse(reply=styled)

    screen = str(request.context.get("current_screen", ""))
    reply = chat_engine.generate_funet_reply(
        user_id=user_id,
        message=request.message,
        screen=screen,
        snapshot=request.context,
    )
    styled = personality_engine.style_reply(user_id, reply)
    return ChatResponse(reply=styled)


@router.get("/chat/{user_id}/history", response_model=ChatHistoryResponse)
async def get_chat_history(user_id: str) -> ChatHistoryResponse:
    messages = chat_engine.get_history(user_id)
    return ChatHistoryResponse(
        messages=[
            ConversationMessageResponse.from_message(message)
            for message in messages
        ]
    )
