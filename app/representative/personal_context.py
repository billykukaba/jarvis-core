"""Personal Representation Context — Memory / Goals / Social prefs (authorized)."""

from __future__ import annotations

from typing import Any


class PersonalRepresentationContext:
    def build(
        self,
        *,
        user_id: str,
        surface: str,
        prefs: dict[str, Any] | None = None,
        host_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prefs = prefs or {}
        host_context = host_context or {}
        return {
            "userId": user_id,
            "surface": surface,
            "tone": prefs.get("representative.tone") or "utile",
            "primaryLocale": prefs.get("multilingual.primary") or "fr",
            "goalTitles": list(prefs.get("goals.recent_titles") or [])[:5],
            "hostContextKeys": sorted(host_context.keys())[:10],
            "authorizedOnly": True,
        }
