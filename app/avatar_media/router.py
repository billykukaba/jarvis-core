"""HTTP entry for avatar and media plans.

The routes delegate to AvatarMediaStudio. They do not write a mesh,
a frame, or GIF bytes.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.avatar_media.engine import AvatarMediaStudio

avatar_media_router = APIRouter(tags=["OMNI Avatar Media"])

_studio: AvatarMediaStudio | None = None


class ProduceRequest(BaseModel):
    user_id: str = Field(min_length=1)
    kind: str = "avatar"
    photos: list[str] = Field(default_factory=list)
    consent: bool = False
    mode: str = "static"


class ChatRequest(BaseModel):
    user_id: str = Field(min_length=1)
    text: str = ""
    consent: bool = False
    avatar_id: str = ""


def get_studio() -> AvatarMediaStudio:
    global _studio
    if _studio is None:
        _studio = AvatarMediaStudio()
    return _studio


@avatar_media_router.post("/omni/avatar-media/produce", summary="Plan an avatar or media asset")
async def produce_media(request: ProduceRequest) -> dict[str, Any]:
    return get_studio().produce(
        request.user_id,
        kind=request.kind,
        photos=request.photos,
        consent=request.consent,
        mode=request.mode,
    )


@avatar_media_router.post("/omni/avatar-media/chat", summary="Plan a chat reaction")
async def chat_reaction(request: ChatRequest) -> dict[str, Any]:
    return get_studio().produce(
        request.user_id,
        kind="emoji",
        text=request.text,
        consent=request.consent,
        avatar_id=request.avatar_id,
    )
