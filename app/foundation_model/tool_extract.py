"""Extract structured tool proposals from OLMo free-text generations.

Parsing here ≠ authorization ≠ execution. Catalog validation stays in tool_parse.
"""

from __future__ import annotations

import json
import re
from typing import Any

from app.foundation_model.tool_catalog import known_tool_names

_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", re.DOTALL | re.IGNORECASE)
_TOOL_OBJ_RE = re.compile(
    r"\{\s*\"(?:name|tool)\"\s*:\s*\"[^\"]+\"\s*,\s*\"arguments\"\s*:\s*\{.*?\}\s*\}",
    re.DOTALL,
)
_TOOL_CALL_LINE_RE = re.compile(
    r"TOOL_CALL\s*:\s*(\{.*\})",
    re.IGNORECASE | re.DOTALL,
)


def _try_load(text: str) -> Any | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _normalize_item(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    name = str(item.get("name") or item.get("tool") or "").strip()
    if not name:
        return None
    args = item.get("arguments")
    if args is None:
        args = item.get("args") or item.get("parameters") or {}
    if not isinstance(args, dict):
        return None
    return {"name": name, "arguments": args}


def extract_tool_proposals_from_text(text: str) -> list[dict[str, Any]]:
    """Best-effort extraction of catalog-shaped tool dicts from model text."""
    if not text or not str(text).strip():
        return []
    body = str(text)
    candidates: list[Any] = []

    for match in _FENCE_RE.finditer(body):
        loaded = _try_load(match.group(1))
        if loaded is not None:
            candidates.append(loaded)

    for match in _TOOL_CALL_LINE_RE.finditer(body):
        loaded = _try_load(match.group(1).strip())
        if loaded is not None:
            candidates.append(loaded)

    # Whole-text JSON
    stripped = body.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        loaded = _try_load(stripped)
        if loaded is not None:
            candidates.append(loaded)

    for match in _TOOL_OBJ_RE.finditer(body):
        loaded = _try_load(match.group(0))
        if loaded is not None:
            candidates.append(loaded)

    known = known_tool_names()
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for cand in candidates:
        items = cand if isinstance(cand, list) else [cand]
        # Support {"tool_requests":[...]} / {"tools":[...]}
        if isinstance(cand, dict):
            for key in ("tool_requests", "tools", "tool_calls"):
                if isinstance(cand.get(key), list):
                    items = cand[key]
                    break
        for item in items:
            norm = _normalize_item(item)
            if norm is None:
                continue
            if norm["name"] not in known:
                continue
            key = json.dumps(norm, sort_keys=True, ensure_ascii=False)
            if key in seen:
                continue
            seen.add(key)
            out.append(norm)
    return out
