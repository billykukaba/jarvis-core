"""In-memory goal store — isolated by owner / participants."""

from __future__ import annotations

import time
import uuid
from typing import Any


class GoalStore:
    def __init__(self) -> None:
        self._by_id: dict[str, dict[str, Any]] = {}

    def upsert(
        self,
        *,
        user_id: str,
        goal_id: str | None,
        title: str,
        description: str,
        status: str,
        priority: str,
        progress: float | None,
        steps: list[dict[str, Any]],
        participants: list[dict[str, Any]],
        visibility: str,
    ) -> dict[str, Any]:
        gid = goal_id or f"g_{uuid.uuid4().hex[:10]}"
        existing = self._by_id.get(gid)
        if existing and not self.can_access(user_id, existing):
            raise PermissionError("Accès refusé à cet objectif.")

        owner = (existing or {}).get("ownerId") or user_id
        if existing and owner != user_id and visibility == "private":
            raise PermissionError("Seul le propriétaire peut modifier un objectif privé.")

        parts = list(participants or [])
        if not any(p.get("userId") == owner for p in parts):
            parts.insert(0, {"userId": owner, "role": "owner", "displayName": None})

        normalized_steps = []
        for i, s in enumerate(steps or []):
            normalized_steps.append(
                {
                    "id": s.get("id") or f"s{i+1}",
                    "title": s.get("title") or f"Étape {i+1}",
                    "done": bool(s.get("done")),
                    "assigneeId": s.get("assigneeId"),
                }
            )

        if progress is None and normalized_steps:
            done = sum(1 for s in normalized_steps if s["done"])
            progress = round(100.0 * done / len(normalized_steps), 1)
        elif progress is None:
            progress = float((existing or {}).get("progress") or 0)

        goal = {
            "id": gid,
            "ownerId": owner,
            "title": title or (existing or {}).get("title") or "Objectif",
            "description": description
            if description
            else (existing or {}).get("description") or "",
            "status": status or (existing or {}).get("status") or "active",
            "priority": priority or (existing or {}).get("priority") or "medium",
            "progress": float(progress),
            "steps": normalized_steps
            if normalized_steps
            else list((existing or {}).get("steps") or []),
            "participants": parts,
            "visibility": visibility
            if visibility
            else (existing or {}).get("visibility") or "private",
            "updatedAt": time.time(),
        }
        self._by_id[gid] = goal
        return dict(goal)

    def get(self, goal_id: str) -> dict[str, Any] | None:
        g = self._by_id.get(goal_id)
        return dict(g) if g else None

    def delete(self, *, user_id: str, goal_id: str) -> bool:
        g = self._by_id.get(goal_id)
        if not g:
            return False
        if g.get("ownerId") != user_id:
            raise PermissionError("Seul le propriétaire peut supprimer l'objectif.")
        del self._by_id[goal_id]
        return True

    def list_for(self, user_id: str) -> list[dict[str, Any]]:
        out = []
        for g in self._by_id.values():
            if self.can_access(user_id, g):
                out.append(dict(g))
        out.sort(key=lambda x: x.get("updatedAt") or 0, reverse=True)
        return out

    def can_access(self, user_id: str, goal: dict[str, Any]) -> bool:
        if goal.get("ownerId") == user_id:
            return True
        if goal.get("visibility") != "collaborative":
            return False
        return any(p.get("userId") == user_id for p in (goal.get("participants") or []))
