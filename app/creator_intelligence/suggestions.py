"""Creator Suggestions — optional complementary ideas."""

from __future__ import annotations

from typing import Any


class CreatorSuggestions:
    def propose(self, analysis: dict[str, Any], *, surface: str = "post") -> list[str]:
        topics = analysis.get("topics") or ["general"]
        topic = topics[0]
        ideas = [
            f"Ajoutez une accroche liée à « {topic} » dès la première ligne.",
            "Terminez par une question simple à votre communauté.",
        ]
        if surface == "flow":
            ideas.append("Pour Flow : accrochez dès la première seconde.")
        elif surface == "fusion":
            ideas.append("Pour Fusion : proposez une question d'ouverture aux participants.")
        else:
            ideas.append("Un détail concret (lieu, chiffre, émotion) rend le post plus vivant.")
        if analysis.get("hasMedia") and int(analysis.get("charCount") or 0) < 20:
            ideas.append("Complétez avec une légende qui explique le visuel.")
        return ideas[:4]
