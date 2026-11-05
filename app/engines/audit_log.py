"""Technical journal for engines and connectors.

Private values are redacted. Secret environment values are never logged.
"""

from __future__ import annotations

import re
from typing import Any

_SECRET_NAMES = (
    "API_KEY",
    "SECRET",
    "TOKEN",
    "PASSWORD",
    "PASSWD",
    "PRIVATE",
    "CREDENTIAL",
    "AZURE",
    "OPENAI",
)
_ENTRIES: list[dict[str, Any]] = []


def redact_text(value: str) -> str:
    text = value or ""
    text = re.sub(
        r"(?i)(password|passwd|mot[\s_-]*de[\s_-]*passe|api[_-]?key|token|secret)\s*[:=]\s*\S+",
        r"\1=[REDACTED]",
        text,
    )
    text = re.sub(r"(?i)bearer\s+[a-z0-9\-\._~+/]+=*", "bearer [REDACTED]", text)
    return text


def redact_mapping(payload: dict[str, Any] | None) -> dict[str, Any]:
    safe: dict[str, Any] = {}
    for key, value in (payload or {}).items():
        upper = str(key).upper()
        if any(token in upper for token in _SECRET_NAMES):
            safe[key] = "[REDACTED]"
            continue
        if isinstance(value, str):
            safe[key] = redact_text(value)
        elif isinstance(value, dict):
            safe[key] = redact_mapping(value)
        elif isinstance(value, list):
            safe[key] = [
                redact_mapping(item) if isinstance(item, dict) else redact_text(item) if isinstance(item, str) else item
                for item in value
            ]
        else:
            safe[key] = value
    return safe


def record(event: str, *, component: str = "engines", detail: dict[str, Any] | None = None) -> dict[str, Any]:
    entry = {
        "event": str(event or ""),
        "component": str(component or "engines"),
        "detail": redact_mapping(detail),
        "private_leak": False,
    }
    _ENTRIES.append(entry)
    if len(_ENTRIES) > 200:
        del _ENTRIES[:-200]
    return dict(entry)


def recent(limit: int = 20) -> list[dict[str, Any]]:
    count = max(0, min(int(limit), 200))
    return [dict(item) for item in _ENTRIES[-count:]]


def clear() -> None:
    _ENTRIES.clear()
