"""Translation preferences — Memory Engine backed."""

from __future__ import annotations

from typing import Any

_PREF_PRIMARY = "multilingual.primary"
_PREF_SECONDARY = "multilingual.secondary"
_PREF_DISPLAY = "multilingual.display_mode"


class TranslationPreferences:
    def __init__(self, *, memory: Any | None = None) -> None:
        self._memory = memory

    def get(self, user_id: str) -> dict[str, Any]:
        if self._memory is None:
            return {
                "primaryLocale": "fr",
                "secondaryLocales": [],
                "displayMode": "on_demand",
            }
        try:
            prefs = dict(self._memory.get_preferences(user_id) or {})
        except Exception:
            prefs = {}
        return {
            "primaryLocale": prefs.get(_PREF_PRIMARY) or "fr",
            "secondaryLocales": list(prefs.get(_PREF_SECONDARY) or []),
            "displayMode": prefs.get(_PREF_DISPLAY) or "on_demand",
        }

    def set(
        self,
        *,
        user_id: str,
        primary_locale: str,
        secondary_locales: list[str],
        display_mode: str,
        consent_store: bool,
    ) -> dict[str, Any]:
        if not consent_store:
            return {
                "message": "Préférences non enregistrées — consentStore requis.",
                "warnings": ["consentStore manquant"],
                "payloadHints": {"stored": False},
            }
        if self._memory is not None:
            try:
                self._memory.set_preference(
                    user_id, _PREF_PRIMARY, primary_locale.split("-")[0].lower()
                )
                self._memory.set_preference(
                    user_id,
                    _PREF_SECONDARY,
                    [s.split("-")[0].lower() for s in secondary_locales][:6],
                )
                self._memory.set_preference(user_id, _PREF_DISPLAY, display_mode)
            except Exception:
                return {
                    "message": "Échec enregistrement préférences.",
                    "warnings": ["memory_error"],
                    "payloadHints": {"stored": False},
                }
        return {
            "message": "Préférences linguistiques enregistrées.",
            "suggestions": ["Traduire à la demande", "Mode côte à côte"],
            "payloadHints": {
                "stored": True,
                "primaryLocale": primary_locale,
                "displayMode": display_mode,
            },
        }
