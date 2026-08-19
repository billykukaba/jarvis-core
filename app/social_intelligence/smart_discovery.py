"""Smart Discovery — contents, profiles, topics from context + memory prefs."""

from __future__ import annotations

from typing import Any

from app.social_intelligence.community import CommunityIntelligence
from app.social_intelligence.recommendation import RecommendationIntelligence
from app.social_intelligence.trend import TrendIntelligence


class SmartDiscovery:
    def __init__(self) -> None:
        self._reco = RecommendationIntelligence()
        self._trend = TrendIntelligence()
        self._community = CommunityIntelligence()

    def discover(
        self,
        *,
        context: dict[str, Any],
        public_signals: list[dict[str, Any]],
        recent_topics: list[str],
    ) -> dict[str, Any]:
        reco = self._reco.recommend(context=context, public_signals=public_signals)
        trends = self._trend.analyze(
            public_signals=public_signals, recent_topics=recent_topics
        )
        communities = self._community.suggest(topics=list(context.get("topics") or []))

        items = (reco.get("items") or [])[:4] + (trends.get("items") or [])[:2] + (
            communities.get("items") or []
        )[:2]
        return {
            "message": "Découverte intelligente — explorez à votre rythme.",
            "items": items,
            "topics": list(trends.get("topics") or [])[:6],
            "suggestions": list(
                dict.fromkeys(
                    list(reco.get("suggestions") or [])
                    + list(communities.get("suggestions") or [])
                )
            )[:6],
            "explain": [
                "Combinaison recommandations + tendances + communautés (signaux publics).",
            ],
        }
