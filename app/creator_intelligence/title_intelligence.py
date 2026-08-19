"""Title Intelligence — faithful hooks/titles when useful."""

from __future__ import annotations


class TitleIntelligence:
    def suggest(self, text: str, *, topics: list[str] | None = None) -> list[str]:
        source = (text or "").strip()
        if not source:
            return ["Une idée claire pour ta communauté"]

        first = source.split(".")[0].strip()
        words = first.split()
        short = " ".join(words[:8])
        if short and short[-1] not in ".!?":
            short_title = short
        else:
            short_title = short.rstrip(".!?")

        titles = [
            short_title[:60] if short_title else "Nouveau moment FUNET",
            f"{short_title} — en bref" if short_title else "En bref",
        ]
        if topics:
            titles.append(f"{topics[0].capitalize()} : {short_title[:40]}")
        # Unique
        seen: set[str] = set()
        out: list[str] = []
        for t in titles:
            t = t.strip()
            if t and t.lower() not in seen:
                seen.add(t.lower())
                out.append(t)
        return out[:3]
