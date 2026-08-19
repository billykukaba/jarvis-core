"""Multimodal Context — combine voice/text/image/memory preferences."""

from __future__ import annotations

from typing import Any


class MultimodalContext:
    def compose(
        self,
        *,
        context: dict[str, Any],
        question: str = "",
        prefs: dict[str, Any] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prefs = prefs or {}
        extra = extra or {}
        modalities = ["image" if context.get("mediaType") else None]
        if question:
            modalities.append("text")
        if extra.get("voice"):
            modalities.append("voice")
        modalities = [m for m in modalities if m]

        bundle = {
            "modalities": modalities or ["text"],
            "mediaType": context.get("mediaType"),
            "surface": context.get("surface"),
            "memoryTone": prefs.get("vision.assist.tone") or context.get("tone"),
            "accessibility": bool(context.get("accessibilityMode")),
            "question": (question or "")[:200],
            "hostContextKeys": sorted(list(extra.keys()))[:12],
        }
        return {
            "message": "Contexte multimodal assemblé.",
            "description": (
                f"Modalités actives : {', '.join(bundle['modalities'])}. "
                "Prêt pour collaboration entre moteurs JARVIS."
            ),
            "scene": {"multimodal": bundle},
            "suggestions": [
                "Analyser le média",
                "Assistance accessibilité",
                "Question visuelle (VQA)",
            ],
            "explain": [
                "Combine voix, texte, image, préférences — sans second cerveau.",
            ],
            "payloadHints": {"multimodal": bundle},
        }
