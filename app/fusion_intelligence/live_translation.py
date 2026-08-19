"""Live Translation Ready — seam to Étape 10 Multilingual Suite.

Fusion keeps this adapter; full multilingual logic lives in app/multilingual/.
"""

from __future__ import annotations

from typing import Any


class LiveTranslationReady:
    """Delegates to MultilingualSuite when available; mock fallback otherwise."""

    def __init__(self, azure_translator: Any | None = None) -> None:
        self._azure = azure_translator
        self._suite: Any | None = None

    def _get_suite(self) -> Any | None:
        if self._suite is not None:
            return self._suite
        try:
            from app.services.engine_registry import multilingual_suite

            self._suite = multilingual_suite
        except Exception:
            self._suite = None
        return self._suite

    async def translate(
        self,
        text: str,
        *,
        target_locale: str = "en",
        source_locale: str = "fr",
    ) -> dict[str, Any]:
        suite = self._get_suite()
        if suite is not None:
            result = suite.translate(
                user_id="fusion_session",
                text=text,
                target_locale=target_locale,
                source_locale=source_locale,
                surface="fusion",
            )
            return {
                "message": result.get("message") or "",
                "translations": list(result.get("translations") or []),
                "ready": True,
                "mock": bool((result.get("payload") or {}).get("mock", True)),
                "targetLocale": result.get("targetLocale") or target_locale,
            }

        cleaned = (text or "").strip()
        if not cleaned:
            return {
                "message": "Aucun texte à traduire.",
                "translations": [],
                "ready": True,
            }
        target = (target_locale or "en").replace("_", "-").split("-")[0]
        return {
            "message": "Traduction prête (fallback Fusion).",
            "translations": [f"[{target}] {cleaned}"],
            "ready": True,
            "mock": True,
            "targetLocale": target,
        }
