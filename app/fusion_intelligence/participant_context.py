"""Smart Participant Context — authorized roster only, no private probing."""

from __future__ import annotations

from typing import Any


_DISALLOWED = (
    "message privé",
    "dm",
    "mot de passe",
    "password",
    "adresse",
    "téléphone",
    "telephone",
)


class ParticipantContext:
    def build(
        self,
        participants: list[dict[str, Any]],
        *,
        question: str = "",
    ) -> dict[str, Any]:
        q = (question or "").lower()
        if any(x in q for x in _DISALLOWED):
            return {
                "message": "Je ne peux pas partager d'informations privées hors session.",
                "suggestions": [],
                "denied": True,
                "roster": [],
            }

        roster = []
        for p in participants[:20]:
            roster.append(
                {
                    "displayName": p.get("displayName") or p.get("name") or "Participant",
                    "role": p.get("role") or "participant",
                }
            )
        hosts = [r for r in roster if r["role"] == "host"]
        msg = (
            f"{len(roster)} participant(s) autorisé(s) dans cette Fusion"
            + (f" — hôte : {hosts[0]['displayName']}" if hosts else "")
            + "."
        )
        suggestions = []
        if len(roster) >= 2:
            suggestions.append("Équilibrer le temps de parole entre les participants")
        if not hosts and roster:
            suggestions.append("Désigner un hôte pour faciliter la session")
        return {
            "message": msg,
            "suggestions": suggestions,
            "denied": False,
            "roster": roster,
        }
