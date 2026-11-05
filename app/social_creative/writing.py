"""Local writing assistance.

Style comes from the existing personality catalog through speak().
No language-model weights are loaded. Sensitive actions stay blocked.
"""

from __future__ import annotations

import re
from typing import Any

from app.personality.registry import speak

_FILLER = re.compile(
    r"\b(euh+|heu+|genre|en gros|du coup|voilà|voila|quoi)\b",
    re.IGNORECASE,
)
_SPACES = re.compile(r"\s+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def _clean(text: str) -> str:
    cleaned = _FILLER.sub(" ", text)
    cleaned = _SPACES.sub(" ", cleaned).strip(" ,;")
    return cleaned


def _tu_vous(text: str, address: str) -> str:
    if address == "tu":
        return (
            text.replace("Vous êtes", "Tu es")
            .replace("vous êtes", "tu es")
            .replace("Veuillez", "Merci de")
            .replace("veuillez", "merci de")
        )
    return (
        text.replace("Tu es", "Vous êtes")
        .replace("tu es", "vous êtes")
        .replace(" ton ", " votre ")
        .replace(" ta ", " votre ")
        .replace(" tes ", " vos ")
    )


def _outline(text: str) -> str:
    parts = [part.strip() for part in _SENTENCE.split(text) if part.strip()]
    if not parts:
        return "- (aucun point)"
    return "\n".join(f"- {part.rstrip('.')}" for part in parts[:8])


def _shorten(text: str) -> str:
    parts = [part.strip() for part in _SENTENCE.split(text) if part.strip()]
    if not parts:
        return text
    keep = parts[: max(1, min(2, len(parts)))]
    return " ".join(keep)


def assist_draft(
    text: str,
    *,
    mode: str = "improve",
    profile: str = "Le Majordome d'Élite",
    address: str = "vous",
    language: str = "fr",
) -> dict[str, Any]:
    source = " ".join(str(text or "").split())
    if not source:
        return {
            "mode": mode or "improve",
            "source": "",
            "draft": "",
            "styled": "",
            "profile": profile,
            "address": address,
            "changed": False,
            "model_used": False,
            "published": False,
            "sent": False,
            "invented": False,
            "reason": "empty",
        }
    choice = mode if mode in {"improve", "shorten", "formal", "casual", "outline"} else "improve"
    working = _clean(source)
    if choice == "outline":
        draft = _outline(working)
    elif choice == "shorten":
        draft = _shorten(working)
    elif choice == "formal":
        draft = _tu_vous(working, "vous")
    elif choice == "casual":
        draft = _tu_vous(working, "tu")
    else:
        draft = working
        if not draft.endswith((".", "!", "?")):
            draft = f"{draft}."

    spoken = speak({
        "text": draft,
        "profile": profile,
        "address": address if address in {"tu", "vous"} else "vous",
        "language": language or "fr",
        "confirmed": True,
    })
    styled = str(spoken.get("result", {}).get("text") or draft)
    return {
        "mode": choice,
        "source": source,
        "draft": draft,
        "styled": styled,
        "profile": spoken.get("result", {}).get("profile") or profile,
        "address": address if address in {"tu", "vous"} else "vous",
        "family": spoken.get("result", {}).get("family") or "",
        "changed": draft != source or styled != source,
        "model_used": False,
        "published": False,
        "sent": False,
        "invented": False,
        "writing_copilot": "local_rules",
        "reason": "",
    }
