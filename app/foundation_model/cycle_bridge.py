"""Bridge OLMo / collaboration replies into the existing cognitive cycle as a signal."""

from __future__ import annotations

from typing import Any

from app.foundation_model.collaboration import assist_collaborative, env_allows_olmo_in_cycle


def assist_with_foundation(
    core: Any,
    user_id: str,
    utterance: str,
    *,
    history: list[str] | None = None,
    sensitive_execute: bool = False,
    grants: list[str] | None = None,
    proposed_tools: list[Any] | None = None,
    call_olmo: bool | None = None,
    reinterpret_with_olmo: bool = False,
) -> dict[str, Any]:
    """A10.5: collaborative assist through CognitiveSuperCore.run_sync (no second brain)."""
    if call_olmo is None:
        call_olmo = env_allows_olmo_in_cycle()
    return assist_collaborative(
        core,
        user_id,
        utterance,
        history=history,
        sensitive_execute=sensitive_execute,
        grants=grants,
        proposed_tools=proposed_tools,
        call_olmo=call_olmo,
        reinterpret_with_olmo=reinterpret_with_olmo,
    )
