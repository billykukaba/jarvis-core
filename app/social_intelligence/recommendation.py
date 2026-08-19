"""Recommendation Intelligence — explainable, personalized, never auto-applied."""

from __future__ import annotations

from typing import Any


_CATALOG: tuple[dict[str, Any], ...] = (
    {"id": "flow_tech", "kind": "content", "label": "Flow tech & créateurs", "topics": ("tech", "ia", "funet")},
    {"id": "tendance_lifestyle", "kind": "topic", "label": "Lifestyle du moment", "topics": ("lifestyle", "quotidien")},
    {"id": "creator_music", "kind": "creator", "label": "Créateurs musique", "topics": ("musique",)},
    {"id": "community_startup", "kind": "community", "label": "Communauté startups", "topics": ("business", "tech")},
    {"id": "sport_highlights", "kind": "content", "label": "Highlights sport", "topics": ("sport",)},
    {"id": "food_creators", "kind": "creator", "label": "Créateurs cuisine", "topics": ("food",)},
    {"id": "voyage_discovert", "kind": "content", "label": "Voyage & découverte", "topics": ("voyage",)},
    {"id": "funet_community", "kind": "community", "label": "Communauté FUNET", "topics": ("funet", "general")},
)


class RecommendationIntelligence:
    def recommend(
        self,
        *,
        context: dict[str, Any],
        public_signals: list[dict[str, Any]],
    ) -> dict[str, Any]:
        user_topics = {t.lower() for t in (context.get("topics") or [])}
        items: list[dict[str, Any]] = []
        explain: list[str] = []

        # Prefer host public signals first
        for sig in public_signals[:8]:
            label = sig.get("label") or sig.get("id") or "Signal"
            items.append(
                {
                    "id": sig.get("id") or label,
                    "kind": sig.get("kind") or "topic",
                    "label": label,
                    "reason": "Basé sur l'activité publique que vous avez autorisée.",
                }
            )
            explain.append(f"Signal public : {label}")

        for entry in _CATALOG:
            overlap = user_topics.intersection(entry["topics"])
            if overlap or not user_topics:
                reason = (
                    f"Correspond à vos centres d'intérêt : {', '.join(sorted(overlap))}."
                    if overlap
                    else "Suggestion générale FUNET (aucun intérêt mémorisé)."
                )
                items.append(
                    {
                        "id": entry["id"],
                        "kind": entry["kind"],
                        "label": entry["label"],
                        "reason": reason,
                    }
                )
                explain.append(reason)
            if len(items) >= 8:
                break

        # Dedupe by id
        seen: set[str] = set()
        unique: list[dict[str, Any]] = []
        for it in items:
            key = str(it.get("id"))
            if key in seen:
                continue
            seen.add(key)
            unique.append(it)

        return {
            "message": "Recommandations personnalisées — suggestions uniquement.",
            "items": unique[:8],
            "suggestions": [i["label"] for i in unique[:5]],
            "explain": explain[:6],
        }
