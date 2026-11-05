"""HTTP schemas for creative jobs."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ProjectRequest(BaseModel):
    user_id: str = Field(min_length=1)
    brief: str = Field(min_length=1)
    characters: list[dict[str, Any]] = Field(default_factory=list)
    bpm: float | None = None
    device: dict[str, Any] = Field(default_factory=dict)


class JobRequest(BaseModel):
    project_id: str = Field(min_length=1)
    auto_run: bool = True


class RevisionRequest(BaseModel):
    command: str = Field(min_length=1)
    shot_id: str = ""
