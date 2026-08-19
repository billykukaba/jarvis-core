"""Smart Suggestions — optional next steps from prefs / goal state."""

from __future__ import annotations

from typing import Any


class SmartSuggestions:
    def suggest(
        self,
        *,
        goals: list[dict[str, Any]],
        prefs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prefs = prefs or {}
        tone = prefs.get("goals.assist.tone") or "utile"
        ideas: list[str] = []
        if not goals:
            ideas = [
                "Créer un premier objectif simple",
                "Découper en 3 étapes max",
                "Activer un rappel discret",
            ]
        else:
            active = [g for g in goals if g.get("status") != "done"]
            if active:
                g = active[0]
                ideas.append(f"Avancer sur « {g.get('title')} »")
                steps = [s for s in (g.get("steps") or []) if not s.get("done")]
                if steps:
                    ideas.append(f"Prochaine étape : {steps[0].get('title')}")
                else:
                    ideas.append("Planifier 2–3 étapes concrètes")
                if float(g.get("progress") or 0) < 30:
                    ideas.append("Réduire la portée pour démarrer plus vite")
            ideas.append("Partager en collaboratif uniquement si utile")

        return {
            "message": f"Suggestions ({tone}) — facultatives.",
            "suggestions": ideas[:5],
            "explain": [
                "S'appuie sur Memory prefs + état des objectifs autorisés.",
                "Jamais auto-appliquées.",
            ],
        }
