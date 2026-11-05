"""Chat privacy boundary helpers — NOT a PrivacyEngine / MemoryEngine.

Levels: PRIVATE / SHARED / SESSION / PERSISTENT.
Conversations must not auto-persist to MemoryEngine.
"""

from __future__ import annotations

from enum import Enum
from typing import Any


class ChatVisibility(str, Enum):
    PRIVATE = "PRIVATE"
    SHARED = "SHARED"
    SESSION = "SESSION"
    PERSISTENT = "PERSISTENT"


def can_read(
    visibility: ChatVisibility | str,
    *,
    requester_id: str,
    owner_id: str | None,
    is_conversation_participant: bool,
) -> bool:
    vis = (
        visibility
        if isinstance(visibility, ChatVisibility)
        else ChatVisibility(str(visibility))
    )
    if vis in {ChatVisibility.PRIVATE, ChatVisibility.PERSISTENT}:
        return bool(owner_id) and requester_id == owner_id
    if vis in {ChatVisibility.SHARED, ChatVisibility.SESSION}:
        return is_conversation_participant
    return False


def deny_private_leak_message() -> str:
    return (
        "Accès refusé : les éléments privés d'une autre conversation "
        "ne sont pas accessibles."
    )


def filter_visible(
    facts: list[dict[str, Any]],
    *,
    requester_id: str,
    is_participant: bool,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for fact in facts:
        vis = fact.get("visibility", ChatVisibility.SESSION.value)
        owner = fact.get("owner_id")
        if can_read(
            vis,
            requester_id=requester_id,
            owner_id=owner,
            is_conversation_participant=is_participant,
        ):
            out.append(fact)
    return out
