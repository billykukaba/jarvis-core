"""Fusion Intelligence Suite orchestrator — ephemeral-first, consent for persist."""

from __future__ import annotations

import logging
import time
from typing import Any

from app.fusion_intelligence.context_awareness import ContextAwareness
from app.fusion_intelligence.live_conversation import LiveConversationAssistant
from app.fusion_intelligence.live_translation import LiveTranslationReady
from app.fusion_intelligence.participant_context import ParticipantContext
from app.fusion_intelligence.session_intelligence import SessionIntelligence
from app.fusion_intelligence.session_summary import SessionSummary
from app.fusion_intelligence.smart_collaboration import SmartCollaboration

logger = logging.getLogger("jarvis.fusion")

_PREF_TONE = "fusion.assist.tone"


class FusionIntelligenceSuite:
    def __init__(
        self,
        *,
        memory: Any | None = None,
        azure_translator: Any | None = None,
    ) -> None:
        self._memory = memory
        self.session = SessionIntelligence()
        self.conversation = LiveConversationAssistant()
        self.participants = ParticipantContext()
        self.summary = SessionSummary()
        self.translation = LiveTranslationReady(azure_translator=azure_translator)
        self.collaboration = SmartCollaboration()
        self.awareness = ContextAwareness()
        # Ephemeral in-process context only (cleared when process restarts)
        self._live_ctx: dict[str, dict[str, Any]] = {}

    def _prefs(self, user_id: str) -> dict[str, Any]:
        if self._memory is None:
            return {}
        try:
            return dict(self._memory.get_preferences(user_id) or {})
        except Exception:
            return {}

    def _participants_dicts(self, participants: list[Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in participants or []:
            if hasattr(p, "model_dump"):
                out.append(p.model_dump())
            elif isinstance(p, dict):
                out.append(p)
            else:
                out.append({"displayName": str(p)})
        return out

    def analyze_session(
        self,
        *,
        user_id: str,
        session_id: str,
        mode: str,
        phase: str,
        participants: list[Any],
        duration_seconds: int,
        surface: str,
        highlights: list[str] | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        plist = self._participants_dicts(participants)
        snap = self.session.snapshot(
            session_id=session_id,
            mode=mode,
            phase=phase,
            participants=plist,
            duration_seconds=duration_seconds,
            surface=surface,
            highlights=highlights,
        )
        key = f"{user_id}:{session_id or 'anon'}"
        self._live_ctx[key] = snap
        awareness = self.awareness.merge(
            session=snap, host_context=context, prefs=self._prefs(user_id)
        )
        latency = int((time.perf_counter() - started) * 1000)
        return self._envelope(
            message="État de session compris (éphémère).",
            session=snap,
            suggestions=awareness.get("suggestions") or [],
            latency=latency,
            payload={"mode": "session_analyze", "context": awareness.get("context")},
        )

    def assist(
        self,
        *,
        user_id: str,
        session_id: str,
        question: str,
        mode: str,
        phase: str,
        participants: list[Any],
        duration_seconds: int,
        surface: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        plist = self._participants_dicts(participants)
        snap = self.session.snapshot(
            session_id=session_id,
            mode=mode,
            phase=phase,
            participants=plist,
            duration_seconds=duration_seconds,
            surface=surface,
        )
        result = self.conversation.assist(
            question=question, session=snap, prefs=self._prefs(user_id)
        )
        latency = int((time.perf_counter() - started) * 1000)
        return self._envelope(
            message=str(result.get("message") or ""),
            session=snap,
            suggestions=list(result.get("suggestions") or []),
            latency=latency,
            payload={
                "mode": "assist",
                "intervened": bool(result.get("intervened")),
            },
        )

    def participant_context(
        self,
        *,
        user_id: str,
        participants: list[Any],
        question: str = "",
        session_id: str = "",
        mode: str = "video",
        phase: str = "live",
        duration_seconds: int = 0,
        surface: str = "fusion",
    ) -> dict[str, Any]:
        started = time.perf_counter()
        plist = self._participants_dicts(participants)
        snap = self.session.snapshot(
            session_id=session_id,
            mode=mode,
            phase=phase,
            participants=plist,
            duration_seconds=duration_seconds,
            surface=surface,
        )
        result = self.participants.build(plist, question=question)
        latency = int((time.perf_counter() - started) * 1000)
        return self._envelope(
            message=str(result.get("message") or ""),
            session=snap,
            suggestions=list(result.get("suggestions") or []),
            warnings=["Demande privée refusée"] if result.get("denied") else [],
            latency=latency,
            payload={"mode": "participants", "roster": result.get("roster") or []},
        )

    def summarize(
        self,
        *,
        user_id: str,
        session_id: str,
        mode: str,
        phase: str,
        participants: list[Any],
        duration_seconds: int,
        surface: str,
        highlights: list[str] | None = None,
        transcript_snippet: str = "",
        consent_persist: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        plist = self._participants_dicts(participants)
        snap = self.session.snapshot(
            session_id=session_id,
            mode=mode,
            phase=phase or "ended",
            participants=plist,
            duration_seconds=duration_seconds,
            surface=surface,
            highlights=highlights,
        )
        result = self.summary.build(
            session=snap,
            highlights=highlights,
            transcript_snippet=transcript_snippet,
            consent_persist=consent_persist,
        )
        if consent_persist and self._memory is not None:
            try:
                self._memory.remember(
                    user_id,
                    text=str(result.get("summary") or "")[:500],
                    kind="fusion_summary",
                    metadata={"sessionId": session_id, "consent": True},
                )
            except Exception:
                logger.exception("fusion summary persist failed")

        latency = int((time.perf_counter() - started) * 1000)
        return self._envelope(
            message=str(result.get("message") or ""),
            session=snap,
            summary=result.get("summary"),
            suggestions=list(result.get("suggestions") or []),
            ephemeral=bool(result.get("ephemeral", True)),
            consent_required=bool(result.get("consentRequired")),
            latency=latency,
            payload={"mode": "summary", "persisted": bool(consent_persist)},
        )

    async def translate(
        self,
        *,
        user_id: str,
        text: str,
        target_locale: str | None,
        locale: str = "fr_FR",
    ) -> dict[str, Any]:
        started = time.perf_counter()
        result = await self.translation.translate(
            text,
            target_locale=target_locale or "en",
            source_locale=locale,
        )
        latency = int((time.perf_counter() - started) * 1000)
        return self._envelope(
            message=str(result.get("message") or ""),
            translations=list(result.get("translations") or []),
            latency=latency,
            payload={
                "mode": "translate",
                "ready": True,
                "mock": result.get("mock", True),
            },
        )

    def collaborate(
        self,
        *,
        user_id: str,
        session_id: str,
        question: str,
        mode: str,
        phase: str,
        participants: list[Any],
        duration_seconds: int,
        surface: str,
        highlights: list[str] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        plist = self._participants_dicts(participants)
        snap = self.session.snapshot(
            session_id=session_id,
            mode=mode,
            phase=phase,
            participants=plist,
            duration_seconds=duration_seconds,
            surface=surface,
            highlights=highlights,
        )
        result = self.collaboration.suggest(
            session=snap, question=question, highlights=highlights
        )
        latency = int((time.perf_counter() - started) * 1000)
        return self._envelope(
            message=str(result.get("message") or ""),
            session=snap,
            suggestions=list(result.get("suggestions") or []),
            latency=latency,
            payload={"mode": "collaborate"},
        )

    def refresh_context(
        self,
        *,
        user_id: str,
        session_id: str,
        mode: str,
        phase: str,
        participants: list[Any],
        duration_seconds: int,
        surface: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        plist = self._participants_dicts(participants)
        snap = self.session.snapshot(
            session_id=session_id,
            mode=mode,
            phase=phase,
            participants=plist,
            duration_seconds=duration_seconds,
            surface=surface,
        )
        awareness = self.awareness.merge(
            session=snap, host_context=context, prefs=self._prefs(user_id)
        )
        key = f"{user_id}:{session_id or 'anon'}"
        self._live_ctx[key] = {**snap, "hostContext": awareness.get("context")}
        latency = int((time.perf_counter() - started) * 1000)
        return self._envelope(
            message=str(awareness.get("message") or ""),
            session=snap,
            latency=latency,
            payload={"mode": "context", "context": awareness.get("context")},
        )

    def record_feedback(
        self,
        *,
        user_id: str,
        kind: str,
        accepted: bool,
        suggestion: str | None = None,
        consent_persist: bool = False,
    ) -> dict[str, Any]:
        if accepted and consent_persist and self._memory is not None:
            try:
                if kind == "assist":
                    self._memory.set_preference(user_id, _PREF_TONE, "utile")
                self._memory.remember(
                    user_id,
                    text=f"fusion_feedback:{kind}:accepted",
                    kind="preference_hint",
                )
            except Exception:
                logger.exception("fusion feedback failed")
        return self._envelope(
            message="Préférence enregistrée." if accepted and consent_persist else "Suggestion ignorée.",
            ephemeral=not (accepted and consent_persist),
            payload={"accepted": accepted, "kind": kind},
        )

    def _envelope(
        self,
        *,
        message: str,
        session: dict[str, Any] | None = None,
        suggestions: list[str] | None = None,
        summary: str | None = None,
        translations: list[str] | None = None,
        warnings: list[str] | None = None,
        ephemeral: bool = True,
        consent_required: bool = False,
        latency: int = 0,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "success": True,
            "message": message,
            "suggestions": suggestions or [],
            "summary": summary,
            "translations": translations or [],
            "warnings": warnings or [],
            "session": session or {},
            "ephemeral": ephemeral,
            "autoApplied": False,
            "consentRequired": consent_required,
            "latencyMs": latency,
            "payload": payload or {},
        }
