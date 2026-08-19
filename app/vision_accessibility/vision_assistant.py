"""Vision Assistant — unified Q&A / routing over Vision & Accessibility."""

from __future__ import annotations

import re
from typing import Any

from app.vision_accessibility.accessibility_assist import AccessibilityAssistant
from app.vision_accessibility.media_intelligence import MediaIntelligence
from app.vision_accessibility.ocr_intelligence import OcrIntelligence
from app.vision_accessibility.vqa import VisualQuestionAnswering


class VisionAssistant:
    def __init__(self, *, azure_vision: Any | None = None) -> None:
        self._vqa = VisualQuestionAnswering(azure_vision=azure_vision)
        self._ocr = OcrIntelligence()
        self._a11y = AccessibilityAssistant()
        self._media = MediaIntelligence(azure_vision=azure_vision)

    def assist(self, *, context: dict[str, Any], question: str = "") -> dict[str, Any]:
        q = (question or "").lower()
        if re.search(r"accessib|alt\s*text|lect(?:eur|ure)|aveugle|malvoyant", q):
            return self._a11y.assist(context=context, question=question)
        if re.search(r"texte|ocr|écrit|lire", q):
            return self._ocr.extract(context=context, question=question)
        if question.strip():
            return self._vqa.answer(context=context, question=question)
        return self._media.process(context=context, question=question)
