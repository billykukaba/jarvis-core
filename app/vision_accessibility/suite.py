"""Vision & Accessibility Suite orchestrator."""

from __future__ import annotations

import logging
import time
from typing import Any

from app.vision_accessibility.accessibility_assist import AccessibilityAssistant
from app.vision_accessibility.media_context import MediaContextEngine
from app.vision_accessibility.media_intelligence import MediaIntelligence
from app.vision_accessibility.multimodal_context import MultimodalContext
from app.vision_accessibility.ocr_intelligence import OcrIntelligence
from app.vision_accessibility.scene_understanding import SceneUnderstanding
from app.vision_accessibility.vision_assistant import VisionAssistant
from app.vision_accessibility.vision_engine import VisionEngine
from app.vision_accessibility.vqa import VisualQuestionAnswering

logger = logging.getLogger("jarvis.vision")

_PREF_A11Y = "vision.accessibility.enabled"
_PREF_TONE = "vision.assist.tone"
_PREF_LAST_ALT = "vision.last_alt_style"


class VisionAccessibilitySuite:
    def __init__(
        self,
        *,
        memory: Any | None = None,
        azure_vision: Any | None = None,
    ) -> None:
        self._memory = memory
        self._azure = azure_vision
        self.media_context = MediaContextEngine()
        self.vision_engine = VisionEngine(azure_vision=azure_vision)
        self.scene = SceneUnderstanding()
        self.ocr = OcrIntelligence()
        self.vqa = VisualQuestionAnswering(azure_vision=azure_vision)
        self.accessibility = AccessibilityAssistant()
        self.media_intel = MediaIntelligence(azure_vision=azure_vision)
        self.multimodal_engine = MultimodalContext()
        self.assistant = VisionAssistant(azure_vision=azure_vision)

    def _prefs(self, user_id: str) -> dict[str, Any]:
        if self._memory is None:
            return {}
        try:
            return dict(self._memory.get_preferences(user_id) or {})
        except Exception:
            return {}

    def _media_list(self, media: list[Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for m in media or []:
            if hasattr(m, "model_dump"):
                out.append(m.model_dump())
            elif isinstance(m, dict):
                # Never keep base64 if host mistakenly sent it
                cleaned = {k: v for k, v in m.items() if k not in ("bytes", "base64", "image_base64")}
                out.append(cleaned)
        return out

    def _guard(self, *, consent_analyze: bool) -> dict[str, Any] | None:
        if consent_analyze:
            return None
        return self._envelope(
            message="Analyse visuelle refusée : consentement requis.",
            warnings=["consentAnalyze manquant"],
            explain=["JARVIS n'analyse un média que lorsque c'est autorisé."],
            latency=0,
            payload={"mode": "denied", "authorized": False},
        )

    def _ctx(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        return self.media_context.build(
            user_id=kwargs["user_id"],
            surface=kwargs.get("surface") or "post",
            media_type=kwargs.get("media_type") or "image",
            media_hints=list(kwargs.get("media_hints") or []),
            media=self._media_list(kwargs.get("media") or []),
            prefs=self._prefs(kwargs["user_id"]),
            accessibility_mode=bool(kwargs.get("accessibility_mode")),
        )

    def analyze(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.vision_engine.analyze(
            context=ctx, question=str(kwargs.get("question") or "")
        )
        return self._from_module(result, started, mode="analyze")

    def scene_understand(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.scene.understand(
            context=ctx, question=str(kwargs.get("question") or "")
        )
        return self._from_module(result, started, mode="scene")

    def ocr_extract(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.ocr.extract(
            context=ctx, question=str(kwargs.get("question") or "")
        )
        return self._from_module(result, started, mode="ocr")

    def visual_qa(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.vqa.answer(
            context=ctx, question=str(kwargs.get("question") or "")
        )
        return self._from_module(result, started, mode="vqa")

    def accessibility_assist(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        ctx["accessibilityMode"] = True
        result = self.accessibility.assist(
            context=ctx, question=str(kwargs.get("question") or "")
        )
        return self._from_module(result, started, mode="accessibility")

    def alt_text(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.accessibility.alt_text(context=ctx)
        return self._from_module(result, started, mode="alt_text")

    def media_process(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.media_intel.process(
            context=ctx, question=str(kwargs.get("question") or "")
        )
        return self._from_module(result, started, mode="media")

    def multimodal(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.multimodal_engine.compose(
            context=ctx,
            question=str(kwargs.get("question") or ""),
            prefs=self._prefs(kwargs["user_id"]),
            extra=dict(kwargs.get("context") or {}),
        )
        return self._from_module(result, started, mode="multimodal")

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        denied = self._guard(consent_analyze=bool(kwargs.get("consent_analyze")))
        if denied:
            return denied
        ctx = self._ctx(kwargs)
        result = self.assistant.assist(
            context=ctx, question=str(kwargs.get("question") or "")
        )
        return self._from_module(result, started, mode="assist")

    def record_feedback(
        self,
        *,
        user_id: str,
        kind: str,
        accepted: bool,
        suggestion: str | None = None,
        consent_personalize: bool = False,
    ) -> dict[str, Any]:
        if accepted and consent_personalize and self._memory is not None:
            try:
                self._memory.set_preference(user_id, _PREF_A11Y, True)
                self._memory.set_preference(user_id, _PREF_TONE, "clair")
                if suggestion:
                    self._memory.set_preference(
                        user_id, _PREF_LAST_ALT, suggestion[:80]
                    )
            except Exception:
                logger.exception("vision feedback failed")
        return self._envelope(
            message="Préférence enregistrée."
            if accepted and consent_personalize
            else "Suggestion ignorée.",
            latency=0,
            payload={"accepted": accepted, "kind": kind},
        )

    def _from_module(
        self, result: dict[str, Any], started: float, *, mode: str
    ) -> dict[str, Any]:
        return self._envelope(
            message=str(result.get("message") or ""),
            description=result.get("description"),
            ocr_text=result.get("ocrText"),
            alt_text=result.get("altText"),
            captions=list(result.get("captions") or []),
            suggestions=list(result.get("suggestions") or []),
            warnings=list(result.get("warnings") or []),
            explain=list(result.get("explain") or []),
            scene=dict(result.get("scene") or {}),
            latency=int((time.perf_counter() - started) * 1000),
            payload={
                "mode": mode,
                "authorized": True,
                "bytesLogged": False,
                **dict(result.get("payloadHints") or {}),
            },
        )

    def _envelope(
        self,
        *,
        message: str,
        description: str | None = None,
        ocr_text: str | None = None,
        alt_text: str | None = None,
        captions: list[str] | None = None,
        suggestions: list[str] | None = None,
        warnings: list[str] | None = None,
        explain: list[str] | None = None,
        scene: dict[str, Any] | None = None,
        latency: int = 0,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "success": True,
            "message": message,
            "description": description,
            "ocrText": ocr_text,
            "altText": alt_text,
            "captions": captions or [],
            "suggestions": suggestions or [],
            "warnings": warnings or [],
            "explain": explain or [],
            "scene": scene or {},
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": latency,
            "payload": payload or {},
        }
