"""HTTP contracts for the human perception layer."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ConsentRequest(BaseModel):
    user_id: str = Field(min_length=1)
    channel: str = Field(min_length=1)
    state: str = Field(min_length=1)
    expires_at: str = ""


class PerceptionRequest(BaseModel):
    user_id: str = Field(min_length=1)
    correlation_id: str = ""
    vision: dict[str, Any] | None = None
    audio: dict[str, Any] | None = None
    screen: dict[str, Any] | None = None
    vitals: dict[str, Any] | None = None
    identity: dict[str, Any] | None = None
    signals: list[dict[str, Any]] = Field(default_factory=list)
    context_signal: dict[str, Any] | None = None
    device: dict[str, Any] = Field(default_factory=dict)
    sensitive_data: bool = True
    performance_mode: str = "idle"


class ServiceRequest(BaseModel):
    user_id: str = Field(min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)
