"""Fusion privacy boundary helpers — NOT a PrivacyEngine.

Visibility levels for Fusion data. Enforces isolation between
PRIVATE / SHARED / SESSION / PERSISTENT without duplicating OMNI security.
"""

from __future__ import annotations

from enum import Enum
from typing import Any


class FusionVisibility(str, Enum):
    PRIVATE = "PRIVATE"
    SHARED = "SHARED"
    SESSION = "SESSION"
    PERSISTENT = "PERSISTENT"


class FusionContextLevel(str, Enum):
    SESSION = "SESSION"
    USER = "USER"
    SHARED = "SHARED"
    PRIVATE = "PRIVATE"


def can_read(
    visibility: FusionVisibility | str,
    *,
    requester_id: str,
    owner_id: str | None,
    is_session_participant: bool,
    role: str = "participant",
) -> bool:
    """Return whether requester may read a datum with given visibility."""
    vis = (
        visibility
        if isinstance(visibility, FusionVisibility)
        else FusionVisibility(str(visibility))
    )
    role_n = (role or "participant").lower().replace("-", "_")

    if vis == FusionVisibility.PRIVATE:
        return bool(owner_id) and requester_id == owner_id

    if vis == FusionVisibility.PERSISTENT:
        # Long-term memory is always user-scoped via MemoryEngine keys.
        return bool(owner_id) and requester_id == owner_id

    if vis == FusionVisibility.SHARED:
        return is_session_participant

    if vis == FusionVisibility.SESSION:
        # Session facts visible to participants; Host/Co-host see all session.
        if not is_session_participant:
            return False
        return True

    return False


def can_export(
    *,
    role: str,
    visibility: FusionVisibility | str,
    requester_id: str,
    owner_id: str | None,
    is_session_participant: bool,
) -> bool:
    """Export of PRIVATE/PERSISTENT never allowed for others; Host may export SHARED/SESSION."""
    vis = (
        visibility
        if isinstance(visibility, FusionVisibility)
        else FusionVisibility(str(visibility))
    )
    role_n = (role or "participant").lower().replace("-", "_")
    if vis in {FusionVisibility.PRIVATE, FusionVisibility.PERSISTENT}:
        return bool(owner_id) and requester_id == owner_id
    if not is_session_participant:
        return False
    if role_n in {"host", "cohost", "co_host"}:
        return True
    # Participant may export only shared/session items they can read
    return can_read(
        vis,
        requester_id=requester_id,
        owner_id=owner_id,
        is_session_participant=is_session_participant,
        role=role,
    )


def deny_private_leak_message() -> str:
    return (
        "Je ne peux pas partager d'informations privées d'un autre utilisateur. "
        "Cette donnée n'est pas accessible dans le contexte partagé de la Fusion."
    )


def classify_store_payload(
    text: str,
    *,
    explicit_remember: bool,
    shared: bool,
) -> FusionVisibility:
    """Choose visibility — never auto-promote private → shared/persistent."""
    if explicit_remember and not shared:
        return FusionVisibility.PERSISTENT
    if shared:
        return FusionVisibility.SHARED
    return FusionVisibility.SESSION


def filter_visible(
    items: list[dict[str, Any]],
    *,
    requester_id: str,
    is_session_participant: bool,
    role: str,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in items:
        vis = item.get("visibility", FusionVisibility.SESSION.value)
        owner = item.get("owner_id")
        if can_read(
            vis,
            requester_id=requester_id,
            owner_id=owner,
            is_session_participant=is_session_participant,
            role=role,
        ):
            out.append(item)
    return out
