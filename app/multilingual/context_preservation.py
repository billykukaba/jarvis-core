"""Context Preservation Engine — keep intent across translation turns."""

from __future__ import annotations

from typing import Any


class ContextPreservationEngine:
    def preserve(
        self,
        *,
        text: str,
        source_locale: str,
        target_locale: str,
        host_context: dict[str, Any] | None = None,
        prefs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        host_context = host_context or {}
        prefs = prefs or {}
        keys = sorted(host_context.keys())[:12]
        return {
            "intentHint": "communication",
            "sourceLocale": source_locale,
            "targetLocale": target_locale,
            "hostContextKeys": keys,
            "memoryPrimary": prefs.get("multilingual.primary"),
            "continuity": True,
            "textPreview": (text or "")[:80],
        }
