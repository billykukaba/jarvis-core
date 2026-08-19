"""Media Intelligence — single entry for heterogeneous media kinds."""

from __future__ import annotations

from typing import Any

from app.vision_accessibility.ocr_intelligence import OcrIntelligence
from app.vision_accessibility.scene_understanding import SceneUnderstanding
from app.vision_accessibility.vision_engine import VisionEngine


class MediaIntelligence:
    def __init__(self, *, azure_vision: Any | None = None) -> None:
        self._engine = VisionEngine(azure_vision=azure_vision)
        self._scene = SceneUnderstanding()
        self._ocr = OcrIntelligence()

    def process(self, *, context: dict[str, Any], question: str = "") -> dict[str, Any]:
        media_type = str(context.get("mediaType") or "image")
        vision = self._engine.analyze(context=context, question=question)
        scene = self._scene.understand(context=context, question=question)

        ocr = None
        if media_type in ("document", "screenshot") or "texte" in (question or "").lower():
            ocr = self._ocr.extract(context=context, question=question)

        return {
            "message": f"Intelligence média centralisée ({media_type}).",
            "description": vision.get("description"),
            "ocrText": (ocr or {}).get("ocrText"),
            "scene": scene.get("scene") or {},
            "suggestions": list(
                dict.fromkeys(
                    list(vision.get("suggestions") or [])
                    + list(scene.get("suggestions") or [])
                )
            )[:5],
            "explain": [
                "Un seul pipeline Vision & Accessibility — moteurs spécialisés pluggables.",
                *list(vision.get("explain") or [])[:1],
            ],
        }
