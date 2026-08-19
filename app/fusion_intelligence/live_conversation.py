"""Live Conversation Assistant — intervene only when addressed / appropriate."""

from __future__ import annotations

import re
from typing import Any


_ADDRESSED = re.compile(
    r"\b(?:jarvis|hey\s+jarvis|ok\s+jarvis|dis\s+jarvis)\b",
    flags=re.IGNORECASE,
)


class LiveConversationAssistant:
    def should_intervene(self, question: str, *, phase: str) -> bool:
        if phase == "ended":
            return False
        q = (question or "").strip()
        if not q:
            return False
        return bool(_ADDRESSED.search(q)) or q.lower().startswith(("aide", "rappelle", "résume", "resume"))

    def assist(
        self,
        *,
        question: str,
        session: dict[str, Any],
        prefs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prefs = prefs or {}
        q = (question or "").strip()
        if not self.should_intervene(q, phase=str(session.get("phase") or "live")):
            return {
                "message": "Je reste discret — sollicitez-moi si besoin.",
                "suggestions": [],
                "intervened": False,
            }

        # Strip wake / address
        cleaned = _ADDRESSED.sub(" ", q)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,:?")
        names = session.get("participants") or []
        count = session.get("participantCount") or len(names)
        duration = session.get("durationSeconds") or 0

        suggestions: list[str] = []
        lower = cleaned.lower()
        if any(w in lower for w in ("participant", "qui", "présents", "presents")):
            msg = f"Il y a {count} participant(s) : {', '.join(names[:5]) or 'non listés'}."
        elif any(w in lower for w in ("durée", "duree", "temps", "combien")):
            mins = duration // 60
            msg = f"Session en cours depuis environ {mins} min ({duration} s)."
        elif any(w in lower for w in ("résume", "resume", "récap", "recap")):
            msg = "Je peux préparer un résumé à la fin — avec votre accord de confidentialité."
            suggestions.append("Demander un résumé en fin de Fusion")
        else:
            style = prefs.get("fusion.assist.tone") or "discret"
            msg = (
                f"Voici une aide ({style}) : "
                f"{cleaned or 'posez votre question clairement'}."
            )
            suggestions.append("Reformuler la question pour le groupe")
            if names:
                suggestions.append(f"Demander l'avis de {names[0]}")

        return {
            "message": msg,
            "suggestions": suggestions[:4],
            "intervened": True,
        }
