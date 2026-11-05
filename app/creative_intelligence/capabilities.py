"""Capability ids registered on the OMNI cognitive registry."""

from __future__ import annotations


def creative_capability_specs() -> list[tuple[str, str, str]]:
    provider = "app.creative_intelligence"
    return [
        ("omni_creative_intelligence", "Creative intelligence pipeline", provider),
        ("omni_real_video", "Real video job pipeline, model not installed", provider),
        ("omni_storyboard", "Storyboard planning", provider),
        ("omni_cinematic_camera", "Cinematic camera planning", provider),
        ("omni_media_quality", "Media quality checks on production plans", provider),
    ]
