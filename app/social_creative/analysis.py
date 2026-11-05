"""Local social and conversation analysis.

Reuses personal_assistant and group_social helpers. Does not invent messages,
fetch a network, or call an external language model.
"""

from __future__ import annotations

from typing import Any

from app.personal_assistant.assistant import suspicious_message, summarize_messages

_REQUEST = ("peux-tu", "pourrais-tu", "est-ce que tu", "can you", "could you", "aide-moi", "help me")
_CONFLICT = ("dispute", "désaccord", "desaccord", "conflit", "argument", "tension")
_COLLAB = ("ensemble", "collabor", "équipe", "equipe", "on fait", "nous")
_CREATIVE = ("idée", "idee", "créatif", "creatif", "histoire", "scénario", "scenario", "storyboard")
_POSITIVE = ("merci", "bravo", "super", "génial", "genial", "content", "heureuse", "heureux")
_NEGATIVE = ("triste", "énervé", "enerve", "colère", "colere", "déçu", "decu", "fatigue")


def analyze_conversation(
    messages: list[str] | None = None,
    *,
    edges: list[dict[str, Any]] | None = None,
    interests: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    cleaned = [item.strip() for item in (messages or []) if isinstance(item, str) and item.strip()]
    joined = " ".join(cleaned).casefold()
    summary = summarize_messages(cleaned, limit=4)
    risks = suspicious_message(joined)
    intents: list[str] = []
    if any(token in joined for token in _REQUEST):
        intents.append("request")
    if any(token in joined for token in _CREATIVE):
        intents.append("creative")
    if any(token in joined for token in _COLLAB):
        intents.append("collaborative")
    if any(token in joined for token in _CONFLICT):
        intents.append("conflict_risk")
    if not intents and cleaned:
        intents.append("exchange")

    mood = "neutral"
    if any(token in joined for token in _NEGATIVE):
        mood = "tense"
    elif any(token in joined for token in _POSITIVE):
        mood = "positive"

    graph: dict[str, Any] = {"used": False, "links": [], "count": 0}
    if edges:
        from app.group_social.registry import relationship_graph

        status, body = relationship_graph({"edges": edges})
        graph = {
            "used": status == "COMPLETED",
            "links": list(body.get("links") or []),
            "count": int(body.get("count") or 0),
            "fetched": False,
        }

    interest_view: dict[str, Any] = {"used": False, "groups": {}}
    if interests:
        from app.group_social.registry import interest_graph

        status, body = interest_graph({"interests": interests})
        interest_view = {
            "used": status == "COMPLETED",
            "groups": dict(body.get("groups") or {}),
            "inferred": False,
        }

    return {
        "message_count": len(cleaned),
        "summary": summary.get("summary") or "",
        "intents": intents,
        "mood": mood,
        "safety": {
            "flagged": bool(risks.get("flagged")),
            "reasons": list(risks.get("reasons") or []),
            "blocked_automatically": False,
        },
        "relationship_graph": graph,
        "interest_graph": interest_view,
        "model_used": False,
        "invented": False,
        "external_send": False,
    }


def extract_draft(utterance: str) -> str:
    markers = (
        ":",
        " — ",
        " - ",
        "texte ",
        "message ",
        "mail ",
        "suivant",
    )
    lowered = utterance.casefold()
    for marker in markers:
        index = lowered.find(marker.casefold())
        if index >= 0:
            tail = utterance[index + len(marker) :].strip(" :\"'«»")
            if len(tail) >= 8:
                return tail
    words = utterance.split()
    if len(words) >= 8:
        return utterance.strip()
    return ""


def detect_writing_request(utterance: str) -> str:
    text = utterance.casefold()
    if any(token in text for token in ("raccourcis", "raccourcir", "plus court", "shorten")):
        return "shorten"
    if any(token in text for token in ("plus formel", "tutoiement non", "vouvoiement", "formal")):
        return "formal"
    if any(token in text for token in ("plus simple", "décontract", "decontract", "tutoiement", "casual")):
        return "casual"
    if any(token in text for token in ("plan", "outline", "structure", "points clés", "points cles")):
        return "outline"
    if any(
        token in text
        for token in (
            "rédige",
            "redige",
            "reformule",
            "améliore",
            "ameliore",
            "écris",
            "ecris",
            "draft",
            "message pour",
            "mail",
        )
    ):
        return "improve"
    return ""
