"""Context Memory Assist — helpers for MemoryPersonalizationEngine (Étape 15).

Not a second store: pure functions / lightweight semantic scoring over the
same STM/LTM/context bundles owned by MemoryPersonalizationEngine.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any

from app.memory_personalization.engine import _norm


def bag_vector(text: str, *, dims: int = 64) -> list[float]:
    """Cheap hashed bag-of-words embedding (no paid LLM / no heavy deps)."""
    vec = [0.0] * dims
    tokens = [t for t in _norm(text).split() if len(t) > 1]
    if not tokens:
        return vec
    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % dims
        sign = 1.0 if (h >> 8) & 1 else -1.0
        vec[idx] += sign
    # L2 normalize
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=False))


def score_text_match(query: str, candidate: str) -> float:
    """Hybrid: token overlap + hashed embedding cosine."""
    q = _norm(query)
    c = _norm(candidate)
    if not q or not c:
        return 0.0
    qt = set(q.split())
    ct = set(c.split())
    if not qt:
        return 0.0
    overlap = len(qt & ct) / len(qt)
    emb = cosine(bag_vector(q), bag_vector(c))
    # Exact substring boost
    substr = 0.25 if q in c else 0.0
    return min(1.0, 0.45 * overlap + 0.45 * max(0.0, emb) + substr)


_PREF_DARK = re.compile(
    r"(?:je\s+prefer|prefère|prefere).*(?:mode\s+)?sombre|dark\s+mode|"
    r"toujours\s+le\s+mode\s+sombre",
    flags=re.IGNORECASE,
)
_PREF_LIGHT = re.compile(
    r"(?:je\s+prefer|prefère|prefere).*(?:mode\s+)?clair|light\s+mode",
    flags=re.IGNORECASE,
)


def detect_preference_utterance(text: str) -> dict[str, Any] | None:
    n = _norm(text)
    if _PREF_DARK.search(n) or "mode sombre" in n:
        return {"key": "theme", "value": "dark", "label": "mode sombre"}
    if _PREF_LIGHT.search(n) or "mode clair" in n:
        return {"key": "theme", "value": "light", "label": "mode clair"}
    return None


def extract_contact_hint(text: str, payload: dict[str, Any] | None = None) -> str | None:
    payload = payload or {}
    for key in ("query", "user", "contact", "to", "username"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    m = re.search(
        r"(?:cherche|trouve|repond(?:re|s)?\s+a|message\s+(?:a|pour))\s+([a-z0-9_.\-]+)",
        _norm(text),
    )
    if m:
        return m.group(1)
    return None
