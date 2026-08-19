"""Hashtag Intelligence — topic-aware tags (never auto-inserted)."""

from __future__ import annotations

_BASE_BY_TOPIC: dict[str, tuple[str, ...]] = {
    "tech": ("#Tech", "#Innovation", "#IA", "#Digital"),
    "lifestyle": ("#Lifestyle", "#Quotidien", "#Inspiration"),
    "sport": ("#Sport", "#Motivation", "#Fitness"),
    "musique": ("#Musique", "#NewMusic", "#Vibes"),
    "food": ("#Food", "#Recette", "#Foodie"),
    "voyage": ("#Voyage", "#Travel", "#Aventure"),
    "funet": ("#FUNET", "#Flow", "#Communauté"),
    "business": ("#Business", "#Entrepreneur", "#Projet"),
    "general": ("#FUNET", "#Créateur", "#Contenu"),
}


class HashtagIntelligence:
    def suggest(
        self,
        *,
        topics: list[str],
        text: str = "",
        density: str = "medium",
    ) -> list[str]:
        tags: list[str] = ["#FUNET"]
        for topic in topics or ["general"]:
            tags.extend(_BASE_BY_TOPIC.get(topic, ()))
        # Light keyword tags from text
        for token in (text or "").lower().split():
            clean = "".join(ch for ch in token if ch.isalnum())
            if len(clean) >= 5 and clean.isalpha():
                tags.append(f"#{clean.capitalize()}")
            if len(tags) > 16:
                break

        # Dedupe preserve order
        seen: set[str] = set()
        unique: list[str] = []
        for t in tags:
            key = t.lower()
            if key not in seen:
                seen.add(key)
                unique.append(t)

        limit = {"low": 3, "medium": 6, "high": 10}.get(density, 6)
        return unique[:limit]
