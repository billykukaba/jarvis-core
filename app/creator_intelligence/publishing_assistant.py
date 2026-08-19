"""Publishing Assistant — optional pre-publish checklist (never blocks)."""

from __future__ import annotations

from typing import Any


class PublishingAssistant:
    def review(self, analysis: dict[str, Any], text: str) -> list[str]:
        warnings: list[str] = []
        chars = int(analysis.get("charCount") or 0)
        words = int(analysis.get("wordCount") or 0)
        has_media = bool(analysis.get("hasMedia"))
        empty = bool(analysis.get("empty"))

        if empty:
            warnings.append("Ajoutez un texte ou un média avant de publier.")
        elif chars < 12 and not has_media:
            warnings.append("La description est très courte — un détail en plus peut aider.")
        if words > 0 and words < 4 and has_media:
            warnings.append("Une légende courte accompagne bien l'image ou la vidéo.")
        if not analysis.get("hasCallToAction") and chars >= 40:
            warnings.append("Une question ou un appel à l'action peut augmenter l'engagement.")
        if analysis.get("mediaType") == "video" and chars < 8:
            warnings.append("Pour une vidéo, une accroche texte aide le public à comprendre.")
        if not warnings:
            warnings.append("Prêt à publier — les suggestions restent facultatives.")
        return warnings[:5]
