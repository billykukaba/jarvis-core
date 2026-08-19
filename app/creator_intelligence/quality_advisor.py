"""Content Quality Advisor — constructive scores, never blocks publish."""

from __future__ import annotations

from typing import Any


class ContentQualityAdvisor:
    def evaluate(self, analysis: dict[str, Any], text: str) -> dict[str, float]:
        chars = int(analysis.get("charCount") or 0)
        words = int(analysis.get("wordCount") or 0)
        clarity = 0.4
        if 20 <= chars <= 280:
            clarity = 0.85
        elif chars > 280:
            clarity = 0.7
        elif chars > 0:
            clarity = 0.55

        coherence = 0.75 if analysis.get("topics") else 0.5
        if len(analysis.get("topics") or []) >= 2:
            coherence = 0.65  # slightly mixed topics

        readability = 0.8 if words <= 60 else 0.6
        if words == 0 and analysis.get("hasMedia"):
            readability = 0.55

        engagement = 0.5
        if analysis.get("hasQuestion"):
            engagement += 0.2
        if analysis.get("hasCallToAction"):
            engagement += 0.2
        if analysis.get("hasMedia"):
            engagement += 0.1
        engagement = min(engagement, 1.0)

        overall = round((clarity + coherence + readability + engagement) / 4, 2)
        return {
            "clarity": round(clarity, 2),
            "coherence": round(coherence, 2),
            "readability": round(readability, 2),
            "engagement": round(engagement, 2),
            "overall": overall,
        }

    def tips(self, scores: dict[str, float]) -> list[str]:
        tips: list[str] = []
        if scores.get("clarity", 1) < 0.6:
            tips.append("Clarifiez l'idée principale en une phrase.")
        if scores.get("engagement", 1) < 0.6:
            tips.append("Ajoutez une question ouverte pour inviter les réactions.")
        if scores.get("readability", 1) < 0.65:
            tips.append("Raccourcissez un peu pour améliorer la lisibilité.")
        if not tips:
            tips.append("Bonne base — affinez le ton si vous le souhaitez.")
        return tips
