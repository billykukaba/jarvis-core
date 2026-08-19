"""Intelligent Polyglot Mode — multi-language in one conversation."""

from __future__ import annotations

from typing import Any

from app.multilingual.language_detection import LanguageDetectionEngine


class IntelligentPolyglotMode:
    def __init__(self) -> None:
        self._detect = LanguageDetectionEngine()
        # sessionId -> list of locales seen
        self._sessions: dict[str, list[str]] = {}

    def process(
        self,
        *,
        session_id: str,
        text: str,
        target_locale: str,
    ) -> dict[str, Any]:
        det = self._detect.detect(text)
        locale = str(det.get("detectedLocale") or "und")
        sid = session_id or "default"
        history = list(self._sessions.get(sid) or [])
        switched = bool(history) and history[-1] != locale and locale != "und"
        if locale != "und":
            history.append(locale)
            self._sessions[sid] = history[-12:]

        return {
            "message": (
                f"Changement de langue détecté ({history[-2]} → {locale})."
                if switched
                else f"Mode polyglotte actif — langue courante : {locale}."
            ),
            "detectedLocale": locale,
            "switched": switched,
            "sessionLocales": list(dict.fromkeys(history)),
            "targetLocale": target_locale,
            "suggestions": [
                f"Traduire vers {target_locale}",
                "Conserver le contexte de session",
            ],
            "explain": [
                "Polyglotte : adapte le traitement sans perdre le fil.",
            ],
            "payloadHints": {
                "polyglot": True,
                "switched": switched,
                "sessionLocales": list(dict.fromkeys(history)),
            },
        }
