"""Optional API bearer gate. No token in logs. Open local mode when unset."""

from __future__ import annotations

import hmac
import os
from typing import Any

from fastapi import Header, HTTPException


def api_token_configured() -> bool:
    return bool(os.environ.get("OMNI_API_TOKEN", "").strip())


def access_status() -> dict[str, Any]:
    return {
        "token_required": api_token_configured(),
        "scheme": "Bearer",
        "values_exposed": False,
        "azure_used": False,
    }


def enforce_api_token(authorization: str | None = Header(default=None)) -> None:
    expected = os.environ.get("OMNI_API_TOKEN", "").strip()
    if not expected:
        return
    header = (authorization or "").strip()
    if not header.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="api_token_required")
    provided = header[7:].strip()
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="api_token_invalid")
