"""Smart Decision Support — propose + explain + confirm when needed."""

from __future__ import annotations

from typing import Any


class SmartDecisionSupport:
    def propose(
        self,
        *,
        permission_key: str,
        title: str,
        description: str,
        level: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        context = context or {}
        proposal = {
            "permissionKey": permission_key,
            "title": title or f"Action : {permission_key}",
            "description": description
            or "Proposition préparée par votre représentant JARVIS.",
            "hostAction": permission_key.upper(),
            "level": level,
            "contextKeys": sorted(context.keys())[:8],
        }
        needs = level != "auto" or permission_key in ("publish_post", "fusion_invite")
        return {
            "message": "Proposition prête — validation utilisateur si nécessaire.",
            "proposal": proposal,
            "requiresConfirmation": needs,
            "suggestions": [
                "Confirmer",
                "Modifier",
                "Ignorer",
            ],
            "explain": [
                f"Niveau d'autorisation actuel : {level}.",
                "Les décisions importantes restent sous votre contrôle.",
            ],
        }
