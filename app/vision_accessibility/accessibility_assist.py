"""Accessibility Assistant — alt text, captions, speak-friendly descriptions."""

from __future__ import annotations

from typing import Any


class AccessibilityAssistant:
    def assist(self, *, context: dict[str, Any], question: str = "") -> dict[str, Any]:
        media_type = str(context.get("mediaType") or "image")
        hints = list(context.get("hints") or [])
        name = hints[0] if hints else media_type

        alt = f"Médias FUNET ({media_type})"
        if hints:
            alt = f"{media_type.capitalize()} : {', '.join(hints[:2])}"
        if len(alt) > 120:
            alt = alt[:117] + "…"

        caption = (
            f"Description vocale : contenu {media_type} nommé « {name} ». "
            "Vous pouvez demander plus de détails."
        )
        nav_hint = "Utilisez Jarvis vocalement pour décrire, lire le texte ou ignorer."

        return {
            "message": "Assistance accessibilité prête — suggestions uniquement.",
            "altText": alt,
            "description": caption,
            "captions": [caption, nav_hint],
            "suggestions": [
                alt,
                "Lire la description à voix haute",
                "Extraire le texte visible",
            ],
            "explain": [
                "Textes adaptés à la lecture vocale et aux lecteurs d'écran.",
                "Jamais d'auto-application — l'utilisateur reste maître.",
            ],
        }

    def alt_text(self, *, context: dict[str, Any]) -> dict[str, Any]:
        base = self.assist(context=context)
        return {
            "message": "Texte alternatif suggéré.",
            "altText": base.get("altText"),
            "description": base.get("altText"),
            "suggestions": [base.get("altText") or "Médias FUNET"],
            "captions": list(base.get("captions") or [])[:1],
            "explain": ["Court, factuel, sans inventer de détails privés."],
        }
