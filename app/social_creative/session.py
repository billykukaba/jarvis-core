"""A6 entry that reuses the existing cognitive cycle.

Social analysis and writing drafts become CycleInput signals. They never
open a second orchestrator or a private memory store.
"""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.continuity import communication
from app.cognitive_super_core.orchestration import CycleInput
from app.social_creative.analysis import analyze_conversation, detect_writing_request, extract_draft
from app.social_creative.writing import assist_draft


class SocialCreativeAssist:
    def __init__(self, core: Any) -> None:
        self.core = core

    def turn(
        self,
        user_id: str,
        utterance: str,
        *,
        messages: list[str] | None = None,
        draft: str = "",
        mode: str = "",
        edges: list[dict[str, Any]] | None = None,
        interests: list[dict[str, Any]] | None = None,
        sensitive_execute: bool = False,
    ) -> dict[str, Any]:
        return assist_turn(
            self.core,
            user_id,
            utterance,
            messages=messages,
            draft=draft,
            mode=mode,
            edges=edges,
            interests=interests,
            sensitive_execute=sensitive_execute,
        )


def assist_turn(
    core: Any,
    user_id: str,
    utterance: str,
    *,
    messages: list[str] | None = None,
    draft: str = "",
    mode: str = "",
    edges: list[dict[str, Any]] | None = None,
    interests: list[dict[str, Any]] | None = None,
    sensitive_execute: bool = False,
) -> dict[str, Any]:
    text = utterance.strip()
    history = list(messages or [])
    if text and (not history or history[-1] != text):
        history = [*history, text]
    analysis = analyze_conversation(history, edges=edges, interests=interests)
    settings = communication(core, user_id)
    writing_mode = mode.strip() or detect_writing_request(text)
    source_draft = draft.strip()
    if not source_draft and writing_mode:
        source_draft = extract_draft(text)
    writing = None
    if source_draft and writing_mode:
        writing = assist_draft(
            source_draft,
            mode=writing_mode,
            profile=str(settings.get("profile") or "Le Majordome d'Élite"),
            address=str(settings.get("address") or "vous"),
            language=str(settings.get("language") or "fr"),
        )
    signal = {
        "analysis": analysis,
        "writing": writing,
        "authorizes_action": False,
        "model_used": False,
        "published": False,
        "sent": False,
    }
    cycle = core.run_sync(
        CycleInput(
            utterance=text or "Analyse cette conversation.",
            user_id=user_id,
            history=history[:-1] if history else [],
            signals={"social_creative": signal},
            sensitive_execute=sensitive_execute,
        )
    )
    return {
        "status": cycle.get("status"),
        "capability_id": cycle.get("capability_id"),
        "user_visible": cycle.get("user_visible") or "",
        "reply": cycle.get("reply"),
        "authorized_action": bool(cycle.get("authorized_action")),
        "social_creative": cycle.get("social_creative") or _public_signal(signal),
        "analysis": analysis,
        "writing": writing,
        "model_used": False,
        "published": False,
        "sent": False,
        "invented": False,
    }


def _public_signal(signal: dict[str, Any]) -> dict[str, Any]:
    writing = signal.get("writing") if isinstance(signal.get("writing"), dict) else None
    analysis = signal.get("analysis") if isinstance(signal.get("analysis"), dict) else {}
    return {
        "intents": list(analysis.get("intents") or []),
        "mood": analysis.get("mood") or "neutral",
        "safety_flagged": bool((analysis.get("safety") or {}).get("flagged")),
        "draft": (writing or {}).get("draft") or "",
        "styled": (writing or {}).get("styled") or "",
        "mode": (writing or {}).get("mode") or "",
        "model_used": False,
        "published": False,
        "sent": False,
        "authorizes_action": False,
    }
