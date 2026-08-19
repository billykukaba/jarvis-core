"""AI Representative public schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RepresentativeRequest(BaseModel):
    userId: str
    action: str = Field(
        default="propose",
        examples=["propose", "delegate", "run", "interrupt", "explain"],
    )
    taskId: str | None = None
    permissionKey: str | None = Field(
        default=None,
        examples=["draft_reply", "schedule_reminder", "open_home", "publish_post"],
    )
    title: str = ""
    description: str = ""
    question: str = ""
    surface: str = Field(default="me", examples=["me", "home", "chat", "fusion"])
    autoExecute: bool = False
    userConfirmed: bool = False
    context: dict[str, Any] = Field(default_factory=dict)


class PermissionGrantRequest(BaseModel):
    userId: str
    permissionKey: str
    level: str = Field(default="propose", examples=["deny", "propose", "assist", "auto"])
    granted: bool = True
    consentStore: bool = False


class RepresentativeAssistResponse(BaseModel):
    success: bool = True
    message: str = ""
    proposal: dict[str, Any] = Field(default_factory=dict)
    permissions: list[dict[str, Any]] = Field(default_factory=list)
    tasks: list[dict[str, Any]] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    explain: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    requiresConfirmation: bool = True
    interrupted: bool = False
    autoApplied: bool = False
    ephemeral: bool = True
    latencyMs: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class RepresentativeFeedbackRequest(BaseModel):
    userId: str
    kind: str = Field(..., examples=["propose", "delegate", "run", "interrupt"])
    accepted: bool = False
    suggestion: str | None = None
    consentPersonalize: bool = False
