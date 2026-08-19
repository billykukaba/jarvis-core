"""Language Detection Engine — text (voice-ready via STT text)."""

from __future__ import annotations

import re
from typing import Any


_FR = re.compile(
    r"\b(le|la|les|des|une|est|bonjour|merci|quoi|comment|avec|pour|dans)\b",
    re.I,
)
_EN = re.compile(
    r"\b(the|and|is|are|hello|thanks|what|how|with|for|this|that)\b",
    re.I,
)
_ES = re.compile(
    r"\b(el|la|los|las|hola|gracias|qué|como|para|con|esta)\b",
    re.I,
)
_LN = re.compile(r"\b(mbote|mingi|malamu|nazali|oyo)\b", re.I)
_SW = re.compile(r"\b(habari|asante|sana|jambo|karibu)\b", re.I)


class LanguageDetectionEngine:
    def detect(self, text: str, *, hint: str | None = None) -> dict[str, Any]:
        cleaned = (text or "").strip()
        if hint:
            code = hint.replace("_", "-").split("-")[0].lower()
            return {
                "detectedLocale": code,
                "confidence": 0.9,
                "message": f"Langue indiquée : {code}.",
            }
        if not cleaned:
            return {
                "detectedLocale": "und",
                "confidence": 0.0,
                "message": "Aucun texte à détecter.",
            }

        scores = {
            "fr": len(_FR.findall(cleaned)),
            "en": len(_EN.findall(cleaned)),
            "es": len(_ES.findall(cleaned)),
            "ln": len(_LN.findall(cleaned)),
            "sw": len(_SW.findall(cleaned)),
        }
        best = max(scores, key=scores.get)
        conf = min(0.95, 0.35 + 0.15 * scores[best]) if scores[best] else 0.4
        if scores[best] == 0:
            # Default French for FUNET primary audience when ambiguous
            best = "fr"
            conf = 0.35

        return {
            "detectedLocale": best,
            "confidence": round(conf, 2),
            "message": f"Langue détectée : {best}.",
            "scores": scores,
        }
