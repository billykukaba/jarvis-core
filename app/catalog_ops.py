"""Local dossier shared by catalog intelligences that have no external engine.

The dossier is a real result: normalized text, counts, and totals from the
values the caller already supplied. It never writes media or claims an
external engine.
"""

from __future__ import annotations

from typing import Any


def local_dossier(payload: dict[str, Any] | None, flags: dict[str, Any] | None = None) -> dict[str, Any]:
    data = payload or {}
    text = data.get("text") if isinstance(data.get("text"), str) else ""
    normalized = " ".join(text.split())
    numbers: list[float] = []
    for key in ("numbers", "samples", "scores", "seconds"):
        value = data.get(key)
        if not isinstance(value, list):
            continue
        for item in value:
            if isinstance(item, (int, float)) and not isinstance(item, bool):
                numbers.append(float(item))
    items: list[str] = []
    for key in ("items", "names", "steps", "words"):
        value = data.get(key)
        if not isinstance(value, list):
            continue
        items.extend(item.strip() for item in value if isinstance(item, str) and item.strip())
    dossier: dict[str, Any] = {
        "operational": True,
        "engine": "local",
        "external_engine": False,
        "normalized_text": normalized,
        "text_length": len(normalized),
        "number_count": len(numbers),
        "number_total": sum(numbers),
        "item_count": len(dict.fromkeys(items)),
    }
    dossier.update(flags or {})
    dossier["operational"] = True
    dossier["external_engine"] = False
    return dossier
