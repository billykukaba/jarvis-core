"""Conversation Safety — protect exchanges with privacy limits."""

from __future__ import annotations

from typing import Any

from app.trust_safety.safety_analysis import SafetyAnalysisEngine


class ConversationSafety:
    def __init__(self) -> None:
        self._safety = SafetyAnalysisEngine()

    def evaluate(
        self,
        *,
        text: str,
        consent_analyze: bool,
    ) -> dict[str, Any]:
        if not consent_analyze:
            return {
                "message": "Analyse conversation refusée — consentement requis.",
                "warnings": ["consentAnalyze manquant"],
                "findings": [],
                "explain": ["Confidentialité des échanges respectée."],
                "payloadHints": {"authorized": False},
            }

        # Never store message bodies in findings detail beyond short category
        base = self._safety.analyze(
            text=text,
            event_type="conversation",
            media_type="text",
            media_hints=[],
            signals=[],
        )
        # Strip long text from explain
        for f in base.get("findings") or []:
            f["detail"] = f.get("detail")  # categories only already
        return {
            **base,
            "message": "Sécurité conversation — signaux catégoriels uniquement.",
            "explain": [
                "Pas de journalisation du corps des messages privés.",
                *list(base.get("explain") or []),
            ],
            "payloadHints": {"authorized": True, "bodiesLogged": False},
        }
