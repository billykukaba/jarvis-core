"""Wake Word System — Core owns activation policy.

Device may stream partial transcripts; Core decides if the phrase is a wake.
Always-on mic capture remains on the host (low power); this module is the brain.
"""

from __future__ import annotations

import re
import unicodedata


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").strip().lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = text.replace("'", " ").replace("\u2019", " ").replace("-", " ")
    return re.sub(r"\s+", " ", text).strip()


class WakeWordSystem:
    """Detects activation phrases without requiring a physical button."""

    DEFAULT_PHRASES: tuple[str, ...] = (
        "hey jarvis",
        "ok jarvis",
        "dis jarvis",
        "bonjour jarvis",
        "bonsoir jarvis",
        "jarvis",
    )

    def __init__(self, phrases: tuple[str, ...] | None = None) -> None:
        raw = phrases or self.DEFAULT_PHRASES
        self._phrases = tuple(
            sorted({p.strip() for p in raw if p.strip()}, key=len, reverse=True)
        )

    def is_wake(self, text: str) -> bool:
        n = _norm(text)
        if not n:
            return False
        for phrase in self._phrases:
            p = _norm(phrase)
            if not p:
                continue
            if n == p or n.startswith(p + " ") or f" {p} " in f" {n} ":
                return True
        return False

    def strip_wake_prefix(self, text: str) -> str:
        """Remove leading wake phrase so the remainder can be executed."""
        n_raw = (text or "").strip()
        for phrase in self._phrases:
            pattern = re.compile(
                rf"^\s*{re.escape(phrase)}\s*[,:]?\s*",
                re.IGNORECASE,
            )
            stripped = pattern.sub("", n_raw, count=1).strip()
            if stripped != n_raw:
                return stripped
        return n_raw

    def acknowledge(self) -> str:
        return "Oui ? Je vous écoute."
