"""Identity and granular access helpers on top of authorize()."""

from __future__ import annotations

from typing import Any

from app.sovereign_autonomy.security import authorize, permission_level

_ROLE_GRANTS = {
    "viewer": set(),
    "assistant": {"prepare"},
    "operator": {"prepare", "share"},
    "owner": {"prepare", "share", "publish", "send", "level5", "collective_learn"},
}


def role_grants(role: str) -> set[str]:
    return set(_ROLE_GRANTS.get((role or "").strip().lower(), set()))


def check_access(
    user_id: str,
    action: str,
    *,
    role: str = "viewer",
    grants: list[str] | None = None,
    confirm: bool = False,
) -> dict[str, Any]:
    if not (user_id or "").strip():
        return {
            "allowed": False,
            "reason": "identity_required",
            "user_id": "",
            "role": role,
            "level": permission_level(action),
            "executed": False,
        }
    combined = role_grants(role) | set(grants or [])
    decision = authorize(action, combined, confirm=confirm)
    return {
        "allowed": bool(decision["allowed"]),
        "reason": decision["reason"],
        "user_id": user_id,
        "role": role,
        "level": decision["level"],
        "grants": sorted(combined),
        "blind_autonomy_blocked": bool(decision["blind_autonomy_blocked"]),
        "executed": False,
    }
