"""Abuse Detection — abnormal / abusive patterns, minimize false positives."""

from __future__ import annotations

from typing import Any


class AbuseDetection:
    def detect(
        self,
        *,
        text: str,
        signals: list[dict[str, Any]],
        findings: list[dict[str, Any]],
    ) -> dict[str, Any]:
        abuse = [f for f in findings if f.get("category") in ("abuse", "harassment", "spam")]
        rate = any(
            str(s.get("kind") or "").lower() in ("rate_limit", "flood")
            for s in signals or []
        )
        extra: list[dict[str, Any]] = []
        if rate:
            extra.append(
                {
                    "id": "flood",
                    "category": "abuse",
                    "severity": "medium",
                    "detail": "Volume anormal signalé.",
                }
            )

        # Soften single weak spam-only hits (false positive reduction)
        if len(abuse) == 1 and abuse[0].get("category") == "spam" and not rate:
            abuse[0]["severity"] = "low"
            note = "Signal spam isolé — faible confiance (anti faux positifs)."
        else:
            note = "Détection abusive pondérée."

        merged = abuse + extra
        return {
            "message": note,
            "findings": merged,
            "explain": [
                "Évolutif — privilégie la prudence sur les faux positifs.",
                "Ne déclenche jamais seul une sanction irréversible.",
            ],
            "payloadHints": {"abuseCount": len(merged)},
        }
