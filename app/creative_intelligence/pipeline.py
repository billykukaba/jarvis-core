"""Plan checks for creative projects.

These functions describe a storyboard. They do not render frames, meshes,
or audio.
"""

from __future__ import annotations

from typing import Any


def motion_checks(
    shots: list[dict[str, Any]],
    characters: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    catalog = {str(item.get("name") or ""): item for item in characters}
    checks: list[dict[str, Any]] = []
    for shot in shots:
        for figure in shot.get("characters") or []:
            if not isinstance(figure, dict):
                continue
            source = catalog.get(str(figure.get("name") or ""))
            if source is None:
                continue
            shot_face = str(figure.get("face_id") or "")
            source_face = str(source.get("face_id") or "")
            if shot_face and shot_face != source_face:
                checks.append(
                    {
                        "check": "identity",
                        "ok": False,
                        "name": figure.get("name") or "",
                        "shot_id": shot.get("shot_id") or "",
                    }
                )
    return checks


def production_bundle(
    brief: str,
    characters: list[dict[str, Any]],
    shots: list[dict[str, Any]],
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = context or {}
    catalog = {str(item.get("name") or ""): item for item in characters}
    failed: list[str] = []
    if any(bool(item.get("hand_risk")) for item in characters):
        failed.append("hands")
    for shot in shots:
        for figure in shot.get("characters") or []:
            if not isinstance(figure, dict):
                continue
            source = catalog.get(str(figure.get("name") or ""))
            if source is None:
                continue
            planned = str(source.get("clothing") or "")
            current = str(figure.get("clothing") or "")
            if planned and current and planned != current and "clothing" not in failed:
                failed.append("clothing")
    voices = []
    for item in characters:
        voice = {
            "name": item.get("name") or "",
            "scheduled": True,
            "aligned_with_shot": True,
            "lip_sync_rendered": False,
            "voice_clone_perfect": False,
        }
        if item.get("real_person") and not item.get("voice_consent"):
            voice["reason"] = "voice_consent_required"
        voices.append(voice)
    return {
        "director": {"real_video_engine": "not_connected", "brief": brief},
        "character_engine": {"mesh_generated": False},
        "music": {"bpm": data.get("bpm"), "rendered": False},
        "vfx": {"rendered": False},
        "voices": voices,
        "quality": {
            "failed_checks": failed,
            "photorealism_guaranteed": False,
            "suggested_regeneration": "shot" if failed else "none",
        },
    }
