"""HITL policy for sensitive actions — Core decides, host shows UI."""

from __future__ import annotations

from app.action_engine.schemas import ActionSpec

# Defaults beyond ActionSpec.requires_confirmation
_ALWAYS_CONFIRM: frozenset[str] = frozenset(
    {
        "CREATE_POST",
        "LOGOUT",
        "DELETE",
        "WIPE_MEMORY",
    }
)


def requires_confirmation(spec: ActionSpec | None, action_id: str) -> bool:
    if spec is not None and spec.requires_confirmation:
        return True
    return action_id in _ALWAYS_CONFIRM


def permission_allowed(
    spec: ActionSpec,
    *,
    context: dict | None,
) -> bool:
    """Lightweight gate — hosts may send auth flags in context."""
    ctx = context or {}
    perms = set(spec.permissions or ())
    if not perms or perms == {"authenticated"}:
        # Default: allow unless host explicitly marks unauthenticated.
        if ctx.get("authenticated") is False:
            return False
        return True
    for perm in perms:
        if perm == "authenticated":
            if ctx.get("authenticated") is False:
                return False
            continue
        flag = ctx.get(f"perm_{perm}") or ctx.get("permissions")
        if isinstance(flag, (list, tuple, set)) and perm not in flag:
            return False
        if flag is False:
            return False
    return True
