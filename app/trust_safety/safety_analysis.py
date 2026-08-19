"""Safety Analysis Engine — extensible content/event heuristics."""

from __future__ import annotations

import re
from typing import Any


_ABUSE = re.compile(
    r"\b(arnaque|scam|phishing|mot\s*de\s*passe|password|carte\s*bancaire|"
    r"hack|malware|menace|suicide\s*bomb|doxx?ing)\b",
    re.I,
)
_HARASS = re.compile(
    r"\b(insulte|harc[eè]lement|threat|kill\s*you|je\s*vais\s*te)\b",
    re.I,
)
_SPAM = re.compile(
    r"(https?://\S+){3,}|\b(gagnez?\s+\d+|crypto\s*gratuit|click\s*here)\b",
    re.I,
)


class SafetyAnalysisEngine:
    def analyze(
        self,
        *,
        text: str,
        event_type: str,
        media_type: str,
        media_hints: list[str],
        signals: list[dict[str, Any]],
    ) -> dict[str, Any]:
        findings: list[dict[str, Any]] = []
        t = text or ""

        if _ABUSE.search(t):
            findings.append(
                {
                    "id": "abuse_keyword",
                    "category": "abuse",
                    "severity": "medium",
                    "detail": "Indices de contenu potentiellement dangereux.",
                }
            )
        if _HARASS.search(t):
            findings.append(
                {
                    "id": "harassment",
                    "category": "harassment",
                    "severity": "high",
                    "detail": "Indices de harcèlement / menace.",
                }
            )
        if _SPAM.search(t):
            findings.append(
                {
                    "id": "spam",
                    "category": "spam",
                    "severity": "low",
                    "detail": "Indices de spam / liens excessifs.",
                }
            )
        for sig in signals or []:
            kind = str(sig.get("kind") or sig.get("type") or "")
            if kind in ("rate_limit", "brute_force", "unusual_login"):
                findings.append(
                    {
                        "id": f"signal_{kind}",
                        "category": "account",
                        "severity": "medium",
                        "detail": f"Signal hôte : {kind}.",
                    }
                )

        if media_type in ("image", "video", "audio") and media_hints:
            findings.append(
                {
                    "id": "media_review",
                    "category": "media",
                    "severity": "low",
                    "detail": "Média présent — pipeline content safety prêt.",
                }
            )

        return {
            "message": "Analyse de sécurité effectuée."
            if findings
            else "Aucun signal de risque notable.",
            "findings": findings,
            "eventType": event_type,
            "explain": [
                "Heuristiques extensibles — pas de décision irréversible seule.",
            ],
        }
