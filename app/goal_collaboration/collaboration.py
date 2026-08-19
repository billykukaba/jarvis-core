"""Collaboration Engine — participants / roles / shared progress (user-controlled)."""

from __future__ import annotations

from typing import Any


class CollaborationEngine:
    def match(
        self,
        *,
        goal: dict[str, Any] | None,
        participants: list[dict[str, Any]],
        user_id: str,
    ) -> dict[str, Any]:
        goal = goal or {}
        visibility = goal.get("visibility") or "private"
        if visibility != "collaborative" and not participants:
            return {
                "message": "Passez l'objectif en collaboratif pour inviter des participants.",
                "suggestions": ["Rendre collaboratif", "Inviter un coéquipier"],
                "explain": ["Aucune fuite : privé par défaut."],
                "warnings": [],
            }

        names = []
        for p in participants:
            if p.get("userId") == user_id:
                continue
            names.append(p.get("displayName") or p.get("userId") or "participant")

        suggestions = [
            f"Clarifier le rôle de {n}" for n in names[:3]
        ] or ["Ajouter un participant avec son accord"]

        return {
            "message": "Collaboration suggérée — chaque décision reste aux utilisateurs.",
            "suggestions": suggestions,
            "goal": {
                **goal,
                "visibility": "collaborative" if participants else visibility,
                "participants": participants
                or list(goal.get("participants") or []),
            },
            "explain": [
                "Accès limité aux participants autorisés.",
                "Pas d'invitation silencieuse.",
            ],
        }

    def ensure_access(self, *, user_id: str, goal: dict[str, Any]) -> bool:
        if goal.get("ownerId") == user_id:
            return True
        if goal.get("visibility") != "collaborative":
            return False
        return any(
            p.get("userId") == user_id for p in (goal.get("participants") or [])
        )
