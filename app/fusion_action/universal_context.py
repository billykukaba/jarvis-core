"""Universal Fusion Context adapter — NOT a new ContextEngine.

Merges:
- ContextEngine UserContext (universal user notes/topic/task/project)
- FusionSessionSnapshot (session-only Fusion facts)
- Optional language preference

Never mixes PRIVATE memory across users.
Never imports Flutter.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from app.fusion_action.privacy import FusionVisibility
from app.fusion_action.schemas import FusionSessionSnapshot


@dataclass
class FusionUniversalContext:
    """Structured context for Fusion agents — ready for FUNET bridge."""

    user_id: str = "local"
    surface: str = "fusion"  # home | chat | flow | fusion | me | ...
    fusion: FusionSessionSnapshot | None = None
    user_topic: str | None = None
    user_task: str | None = None
    user_project: str | None = None
    user_notes: str | None = None
    preferred_language: str = "fr"
    omni_enabled: bool = True
    # Explicit boundary markers for consumers
    visibility_policy: str = (
        "PRIVATE≠SHARED; session facts stay SESSION; LTM only if explicit"
    )
    extras: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        return data

    def to_session_snapshot(self) -> FusionSessionSnapshot:
        """Least-privilege Fusion session view for action planning."""
        snap = self.fusion or FusionSessionSnapshot()
        if self.preferred_language:
            snap.preferred_language = self.preferred_language
        snap.omni_enabled = self.omni_enabled
        snap.local_user = snap.local_user or self.user_id
        snap.metadata = {
            **dict(snap.metadata or {}),
            "surface": self.surface,
            "user_topic": self.user_topic,
            "user_task": self.user_task,
            "user_project": self.user_project,
            # notes stay user-scoped hint only — not auto-shared
            "has_user_notes": bool(self.user_notes),
        }
        return snap


class FusionUniversalContextBuilder:
    """Builds FusionUniversalContext by adapting ContextEngine + session."""

    def __init__(self, context_engine: Any | None = None) -> None:
        self._context_engine = context_engine

    def build(
        self,
        *,
        user_id: str = "local",
        surface: str = "fusion",
        fusion: FusionSessionSnapshot | None = None,
        preferred_language: str | None = None,
        extras: dict[str, Any] | None = None,
    ) -> FusionUniversalContext:
        user_topic = user_task = user_project = user_notes = None
        if self._context_engine is not None:
            try:
                uc = self._context_engine.get_context(user_id)
                if uc is not None:
                    user_topic = getattr(uc, "current_topic", None) or None
                    user_task = getattr(uc, "current_task", None) or None
                    user_project = getattr(uc, "current_project", None) or None
                    user_notes = getattr(uc, "notes", None) or None
            except Exception:
                pass

        lang = preferred_language or (
            fusion.preferred_language if fusion else "fr"
        )
        return FusionUniversalContext(
            user_id=user_id,
            surface=surface,
            fusion=fusion,
            user_topic=user_topic or None,
            user_task=user_task or None,
            user_project=user_project or None,
            # Private-ish user notes never auto-injected into shared fusion lists
            user_notes=user_notes or None,
            preferred_language=lang or "fr",
            omni_enabled=True if fusion is None else bool(fusion.omni_enabled),
            extras=dict(extras or {}),
        )

    def enrich_plan_context(
        self,
        snapshot: FusionSessionSnapshot | None,
        *,
        user_id: str,
        surface: str = "fusion",
    ) -> FusionSessionSnapshot:
        """Return session snapshot enriched with universal hints (safe fields only)."""
        uni = self.build(user_id=user_id, surface=surface, fusion=snapshot)
        return uni.to_session_snapshot()

    @staticmethod
    def assert_no_private_leak(
        owner_id: str, requester_id: str, visibility: str
    ) -> bool:
        if visibility == FusionVisibility.PRIVATE.value and owner_id != requester_id:
            return False
        return True
