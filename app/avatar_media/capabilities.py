"""Capability ids for plans the avatar studio already builds.

These entries name plan kinds. The studio does not write a mesh, a frame,
or GIF bytes, and no external model is installed.
"""

from __future__ import annotations


def avatar_media_capability_specs() -> list[tuple[str, str, str]]:
    provider = "app.avatar_media"
    return [
        ("avatar_runtime", "Living avatar plan, no mesh written", provider),
        ("video_render", "Video plan, no frames written", provider),
        ("gif_export", "GIF export plan, no bytes written", provider),
    ]
