"""Caption Intelligence — reformulate without changing creator intent."""

from __future__ import annotations

import re


class CaptionIntelligence:
    def improve(
        self,
        text: str,
        *,
        style: str | None = None,
        preferred_style: str | None = None,
    ) -> list[str]:
        source = (text or "").strip()
        if not source:
            return [
                "Accroche courte. Détail utile. Appel à l'action simple.",
            ]

        tone = (style or preferred_style or "naturel").lower()
        polished = self._polish(source)
        variants = [polished]

        if tone in {"pro", "professionnel"}:
            variants.append(self._pro(polished))
        elif tone in {"amusant", "fun"}:
            variants.append(f"{polished} ✨")
        elif tone in {"court", "short"}:
            variants.append(self._shorten(polished))
        else:
            variants.append(self._natural(polished))

        # Keep unique, preserve intent
        seen: set[str] = set()
        out: list[str] = []
        for v in variants:
            key = v.strip()
            if key and key not in seen:
                seen.add(key)
                out.append(key)
        return out[:4]

    def _polish(self, text: str) -> str:
        t = re.sub(r"\s+", " ", text).strip()
        t = t.replace(" ,", ",").replace(" .", ".")
        if t and t[0].islower():
            t = t[0].upper() + t[1:]
        if t and t[-1] not in ".!?…":
            t = f"{t}."
        return t

    def _pro(self, text: str) -> str:
        return text.replace("!", ".").replace("  ", " ").strip()

    def _natural(self, text: str) -> str:
        if "!" in text or "?" in text:
            return text
        return f"{text.rstrip('.')} — qu'en pensez-vous ?"

    def _shorten(self, text: str) -> str:
        words = text.split()
        if len(words) <= 12:
            return text
        return " ".join(words[:12]).rstrip(".,;") + "…"
