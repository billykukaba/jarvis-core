"""Capability ids for the existing cognitive registry."""

from __future__ import annotations


def social_creative_capability_specs() -> list[tuple[str, str, str]]:
    provider = "app.social_creative"
    return [
        ("omni_social_assist", "Social context and writing assistance", provider),
        ("omni_conversation_analysis", "Local conversation analysis", provider),
        ("omni_writing_assist", "Local draft and style assistance", provider),
    ]
