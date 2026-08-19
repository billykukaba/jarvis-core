"""Generic host integration contracts for JARVIS Core.

Hosts (FUNET, future apps) implement these intents locally.
JARVIS Core emits action codes; it never imports host UI.
"""

from __future__ import annotations

from typing import Any, Protocol

# Canonical action codes hosts should understand (extend per host catalog).
GENERIC_HOST_INTENTS: tuple[str, ...] = (
    "navigate",
    "search_user",
    "create_content",
    "open_conversation",
    "prepare_live",
    "get_current_user_context",
    "get_public_social_insights",
    "get_notifications",
)


class HostCapabilities(Protocol):
    """Capabilities a host injects into the live Jarvis Core turn loop."""

    def process_turn(
        self,
        *,
        user_id: str,
        text: str,
        source: str,
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Run one host-aware assistant turn; return the standard envelope."""
        ...


class HostActionExecutor(Protocol):
    """Optional host-side executor for generic intents returned by Core."""

    def execute(self, intent: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute a host intent; return {success, message, payload}."""
        ...
