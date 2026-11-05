"""Super-agent that delegates avatar and media work to the studio."""

from __future__ import annotations

from typing import Any

from app.agent_ecosystem.runtime import AgentTask, SpecializedAgent, ToolPolicy
from app.avatar_media.engine import AvatarMediaStudio


class AvatarMediaAgent(SpecializedAgent):
    agent_id = "omni_avatar_media"
    name = "OMNI AVATAR & MEDIA"
    category = "super"

    def __init__(self, studio: AvatarMediaStudio | None = None) -> None:
        super().__init__()
        self.studio = studio or AvatarMediaStudio()
        self.tools = ToolPolicy(
            allowed=["asset_plan", "emotion_signal"],
            optional=[],
            forbidden=["external_send", "mesh_export"],
        )

    def handle(self, task: AgentTask) -> dict[str, Any]:
        context = task.context or {}
        produced = self.studio.produce(
            str(context.get("user_id") or "user"),
            kind=str(context.get("kind") or "avatar"),
            photos=list(context.get("photos") or []),
            consent=bool(context.get("consent")),
            text=str(context.get("text") or task.objective),
            style=str(context.get("style") or ""),
            motion=str(context.get("motion") or ""),
            mode=str(context.get("mode") or "static"),
            avatar_id=str(context.get("avatar_id") or ""),
            editor=context.get("editor") if isinstance(context.get("editor"), dict) else None,
            grants=list(context.get("grants") or []),
        )
        return {
            "result": produced,
            "confidence": 0.4,
            "evidence": ["plan_only", "no_mesh_generated"],
            "side_effects": [],
        }
