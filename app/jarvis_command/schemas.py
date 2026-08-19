from typing import Any

from pydantic import BaseModel, Field


class JarvisCommandRequest(BaseModel):
    userId: str = Field(..., examples=["user_001"])
    text: str = Field(..., examples=["Jarvis ouvre Home"])
    source: str = Field(default="funet_voice", examples=["funet_voice"])


class JarvisAssistantRequest(BaseModel):
    userId: str = Field(..., examples=["u_1"])
    text: str = Field(..., examples=["Jarvis, quel est le contenu le plus aimé ?"])
    source: str = Field(default="funet_voice", examples=["funet_voice"])
    context: dict[str, Any] = Field(default_factory=dict)


class JarvisCommandResponse(BaseModel):
    success: bool
    action: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    requires_confirmation: bool = False
