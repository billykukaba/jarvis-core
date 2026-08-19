"""Progress Engine — compute advancement and next actions."""

from __future__ import annotations

from typing import Any


class ProgressEngine:
    def track(self, goal: dict[str, Any]) -> dict[str, Any]:
        steps = list(goal.get("steps") or [])
        if steps:
            done = sum(1 for s in steps if s.get("done"))
            percent = round(100.0 * done / len(steps), 1)
            next_actions = [s["title"] for s in steps if not s.get("done")][:3]
        else:
            percent = float(goal.get("progress") or 0)
            next_actions = ["Ajouter des étapes", "Mettre à jour la progression"]

        status = goal.get("status") or "active"
        if percent >= 100:
            status_hint = "Objectif terminé — félicitations."
        elif percent >= 50:
            status_hint = "Bonne progression — continuer à votre rythme."
        else:
            status_hint = "Début de parcours — une petite étape suffit."

        return {
            "message": status_hint,
            "progressPercent": percent,
            "goal": {**goal, "progress": percent, "status": status},
            "steps": steps,
            "suggestions": next_actions,
            "explain": [
                f"{sum(1 for s in steps if s.get('done'))}/{len(steps) or 0} étapes terminées."
                if steps
                else "Progression manuelle."
            ],
        }
