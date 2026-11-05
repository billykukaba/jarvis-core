"""HTTP schemas for the Cognitive Super-Core."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.cognitive_super_core.orchestration import CycleInput


class CycleClaim(BaseModel):
    subject: str = ""
    predicate: str = ""
    object: str = ""
    source: str = "claim"
    kind: str = "OBSERVATION"
    confidence: float = 0.55
    explicit_replacement: bool = False


class CycleRequest(BaseModel):
    utterance: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    client: str = "funet"
    history: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    tasks: list[str] = Field(default_factory=list)
    preferences: list[str] = Field(default_factory=list)
    claims: list[CycleClaim] = Field(default_factory=list)
    signals: dict[str, Any] = Field(default_factory=dict)
    sensitive_execute: bool = False
    agent_result: dict[str, Any] | None = None
    simulate_failure: bool = False
    as_of: str = ""
    priorities: list[str] = Field(default_factory=list)

    def to_cycle_input(self) -> CycleInput:
        return CycleInput(
            utterance=self.utterance,
            user_id=self.user_id,
            client=self.client,
            history=list(self.history),
            goals=list(self.goals),
            tasks=list(self.tasks),
            preferences=list(self.preferences),
            claims=[claim.model_dump() for claim in self.claims],
            signals=dict(self.signals),
            sensitive_execute=self.sensitive_execute,
            agent_result=self.agent_result,
            simulate_failure=self.simulate_failure,
            as_of=self.as_of,
            priorities=list(self.priorities),
        )


class MissionControlRequest(BaseModel):
    user_id: str = Field(min_length=1)
