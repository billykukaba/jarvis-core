"""Scene Understanding — structured scene descriptions."""

from __future__ import annotations

from typing import Any


class SceneUnderstanding:
    def understand(self, *, context: dict[str, Any], question: str = "") -> dict[str, Any]:
        media_type = str(context.get("mediaType") or "image")
        hints = list(context.get("hints") or [])
        a11y = bool(context.get("accessibilityMode"))

        summary = {
            "setting": "scène FUNET autorisée",
            "mediaType": media_type,
            "salient": hints[:4] or ["contenu utilisateur"],
            "peopleDetected": False,
            "textLikely": media_type in ("document", "screenshot")
            or any("txt" in h.lower() or "doc" in h.lower() for h in hints),
        }
        description = (
            f"Scène {media_type} : éléments notables — "
            f"{', '.join(summary['salient'])}."
        )
        if a11y:
            description = (
                f"Description accessibilité : {description} "
                "Aucune information privée inventée."
            )

        return {
            "message": "Compréhension de scène structurée.",
            "description": description,
            "scene": summary,
            "suggestions": [
                "Obtenir le texte (OCR)",
                "Générer un texte alternatif",
            ],
            "explain": ["Sortie exploitable par Intelligence / Creator / Action."],
        }
