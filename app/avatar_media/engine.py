"""OMNI Avatar & Media — plans, not rendered pixels.

A living avatar is a 3D asset runtime.
A video is a media render.
A GIF is an animated export.
None of those are produced here: no mesh, frame, or GIF bytes are written.
"""

from __future__ import annotations

import hashlib
from typing import Any

from app.agent_ecosystem.agents import DirectorAgent, EmotionAgent, ForgeAgent, MaestroAgent, VfxAgent, VoiceAgent
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.contracts import new_id

_TRAITS = (
    "face_shape",
    "proportions",
    "eyes",
    "nose",
    "mouth",
    "jaw",
    "skin",
    "hair",
    "facial_marks",
    "morphology",
)

_LIBRARY = {
    "laugh": ("haha", "😂", "mdr", "rire"),
    "cry": ("😭", "nooon", "nooon", "pleure"),
    "clap": ("bravo", "👏", "applaud"),
    "think": ("🤔", "réfléch"),
    "shock": ("😱", "surpris"),
    "heart": ("❤", "❤️", "amour"),
    "energy": ("🔥", "énergie"),
}

_MOTIONS = {
    "rire": "laugh",
    "applaud": "clap",
    "salu": "wave",
    "dans": "dance",
    "réfléch": "think",
    "reflech": "think",
    "surpris": "surprise",
}


def _task(agent_id: str, objective: str, **context: Any) -> AgentTask:
    return AgentTask(agent_id=agent_id, objective=objective, context=context)


def _agent_plan(agent: Any, objective: str, **context: Any) -> dict[str, Any]:
    output = agent.handle(_task(agent.agent_id, objective, **context))
    result = output.get("result") if isinstance(output, dict) else {}
    return {"agent_id": agent.agent_id, "result": result}


def _scores() -> dict[str, dict[str, Any]]:
    names = (
        "quality",
        "identity",
        "temporal",
        "anatomy",
        "lighting",
        "audio",
        "continuity",
        "artifact",
        "face",
        "body",
        "hair",
        "texture",
        "rig",
        "animation",
        "expression",
    )
    return {name: {"value": None, "measured": False} for name in names}


class AvatarMediaStudio:
    def __init__(self) -> None:
        self.assets: dict[str, dict[str, Any]] = {}
        self.emoji_cache: dict[str, dict[str, Any]] = {}
        self.forge = ForgeAgent()
        self.director = DirectorAgent()
        self.maestro = MaestroAgent()
        self.vfx = VfxAgent()
        self.voice = VoiceAgent()
        self.emotion = EmotionAgent()

    def produce(
        self,
        user_id: str,
        *,
        kind: str = "avatar",
        photos: list[str] | None = None,
        consent: bool = False,
        text: str = "",
        style: str = "",
        motion: str = "",
        mode: str = "static",
        avatar_id: str = "",
        editor: dict[str, Any] | None = None,
        observations: dict[str, float] | None = None,
        grants: list[str] | None = None,
    ) -> dict[str, Any]:
        photos = [item for item in (photos or []) if item]
        if kind in {"avatar", "gif", "video", "animation", "emoji"} and not consent:
            return self._blocked(user_id, "consent_required")
        if kind == "avatar":
            return self._avatar(user_id, photos, mode, style, observations)
        if kind == "animation":
            return self._animation(user_id, avatar_id, motion or text, editor or {})
        if kind == "gif":
            return self._export(user_id, avatar_id, "gif_export", motion or text)
        if kind == "video":
            return self._video(user_id, avatar_id or text, grants or [])
        if kind == "photo":
            return self._photo(user_id, text or style)
        if kind == "animation_studio":
            return self._animation_studio(user_id, text)
        if kind == "emoji":
            return self.react(user_id, text, avatar_id=avatar_id, consent=consent)
        return self._blocked(user_id, "unknown_kind")

    def react(self, user_id: str, text: str, *, avatar_id: str = "", consent: bool = False) -> dict[str, Any]:
        cue = self._library_hit(text)
        emotion = self.emotion.handle(
            _task("omni_emotion", text, signals={"text_cue": cue or "unmatched"})
        )
        if cue:
            cached = self.emoji_cache.get(cue)
            if cached is None:
                cached = self._emoji_asset(cue, generated=False)
                self.emoji_cache[cue] = cached
            reaction = dict(cached)
            reaction["reused"] = True
            reaction["generated"] = False
        else:
            reaction = self._emoji_asset("custom", generated=True)
            reaction["reused"] = False
            reaction["concept"] = text.strip()[:80]
        if avatar_id:
            asset = self.assets.get(avatar_id)
            if asset is None or asset["owner_id"] != user_id:
                return self._blocked(user_id, "avatar_not_owned")
            reaction["kind"] = "living_avatar_reaction"
            reaction["avatar_id"] = avatar_id
            reaction["media_kind"] = "avatar_runtime"
        reaction["emotion"] = emotion.get("result")
        reaction["owner_id"] = user_id
        reaction["mesh_generated"] = False
        reaction["frames_rendered"] = False
        reaction["gif_bytes_written"] = False
        return reaction

    def load(self, user_id: str, asset_id: str) -> dict[str, Any] | None:
        asset = self.assets.get(asset_id)
        if asset is None or asset["owner_id"] != user_id:
            return None
        return asset

    def delete(self, user_id: str, asset_id: str) -> bool:
        asset = self.assets.get(asset_id)
        if asset is None or asset["owner_id"] != user_id:
            return False
        del self.assets[asset_id]
        return True

    def _avatar(
        self,
        user_id: str,
        photos: list[str],
        mode: str,
        style: str,
        observations: dict[str, float] | None,
    ) -> dict[str, Any]:
        digest = hashlib.sha256("|".join([user_id, *photos]).encode()).hexdigest()[:16]
        for asset in self.assets.values():
            if asset.get("identity_digest") == digest and asset["owner_id"] == user_id:
                reused = dict(asset)
                reused["rebuilt"] = False
                if style:
                    reused["wardrobe"] = style
                    reused["identity_id"] = asset["identity_id"]
                return reused
        forge = _agent_plan(self.forge, "personal avatar")
        identity = self._identity(photos, observations)
        asset_id = new_id("avatar")
        record = {
            "asset_id": asset_id,
            "identity_id": new_id("identity"),
            "identity_digest": digest,
            "owner_id": user_id,
            "kind": "living_avatar_asset",
            "media_kind": "avatar_runtime",
            "mode": "animated" if mode == "animated" else "static",
            "photos": photos,
            "photo_count": len(photos),
            "identity": identity,
            "wardrobe": style,
            "pipeline": [
                "photo_master",
                "identity_extraction",
                "face_reconstruction",
                "body_estimation",
                "hair_reconstruction",
                "material",
                "model_plan",
                "rig_plan",
                "facial_rig_plan",
                "living_runtime",
            ],
            "forge": forge,
            "rig_applied": False,
            "mesh_generated": False,
            "frames_rendered": False,
            "gif_bytes_written": False,
            "video_rendered": False,
            "model_installed": False,
            "identity_identical": False,
            "external_model_required": True,
            "encryption_applied": False,
            "isolation": "user_id",
            "rebuilt": True,
            "scores": _scores(),
            "specialists": ["omni_3d_forge"],
        }
        self.assets[asset_id] = record
        return record

    def _animation(self, user_id: str, avatar_id: str, utterance: str, editor: dict[str, Any]) -> dict[str, Any]:
        asset = self.load(user_id, avatar_id)
        if asset is None:
            return self._blocked(user_id, "avatar_not_owned")
        motion = "original"
        lowered = utterance.lower()
        for token, name in _MOTIONS.items():
            if token in lowered:
                motion = name
                break
        plan = {
            "asset_id": asset["asset_id"],
            "identity_id": asset["identity_id"],
            "kind": "motion_plan",
            "media_kind": "avatar_runtime",
            "intent": utterance,
            "motion": motion,
            "channels": ["body", "face", "hands"],
            "timing": "planned",
            "editor": {
                "duration": editor.get("duration"),
                "speed": editor.get("speed"),
                "intensity": editor.get("intensity"),
                "amplitude": editor.get("amplitude"),
                "emotion": editor.get("emotion"),
                "repeat": editor.get("repeat"),
                "gaze": editor.get("gaze"),
                "camera": editor.get("camera"),
            },
            "applied_to_mesh": False,
            "mesh_generated": False,
            "frames_rendered": False,
            "gif_bytes_written": False,
            "mode": "animated",
        }
        asset["last_motion"] = plan
        asset["mode"] = "animated"
        return plan

    def _export(self, user_id: str, avatar_id: str, media_kind: str, label: str) -> dict[str, Any]:
        asset = self.load(user_id, avatar_id)
        if asset is None:
            return self._blocked(user_id, "avatar_not_owned")
        motion = asset.get("last_motion") or self._animation(user_id, avatar_id, label or "saluer", {})
        return {
            "kind": media_kind,
            "media_kind": media_kind,
            "source_asset_id": asset["asset_id"],
            "motion": motion.get("motion"),
            "distinct_from_avatar": True,
            "mesh_generated": False,
            "frames_rendered": False,
            "gif_bytes_written": False,
            "video_rendered": False,
            "bytes_written": False,
            "external_model_required": True,
        }

    def _video(self, user_id: str, brief: str, grants: list[str]) -> dict[str, Any]:
        roles = [
            _agent_plan(self.director, brief),
            _agent_plan(self.forge, brief),
            _agent_plan(self.maestro, brief),
            _agent_plan(self.vfx, brief),
            _agent_plan(self.voice, brief),
        ]
        return {
            "kind": "video_render",
            "media_kind": "video_render",
            "production_mode": [
                "writer",
                "director",
                "cinematographer",
                "animator",
                "editor",
                "vfx",
                "sound",
                "colorist",
                "quality",
            ],
            "specialists": [item["agent_id"] for item in roles],
            "roles": roles,
            "published": "publish" in grants,
            "executed_external": False,
            "frames_rendered": False,
            "mesh_generated": False,
            "gif_bytes_written": False,
            "model_installed": False,
            "scores": _scores(),
            "owner_id": user_id,
        }

    def _photo(self, user_id: str, brief: str) -> dict[str, Any]:
        return {
            "kind": "photo_plan",
            "media_kind": "photo_plan",
            "pipeline": ["composition", "lighting", "material", "detail", "color", "retouch", "quality"],
            "specialists": ["omni_vfx"],
            "vfx": _agent_plan(self.vfx, brief or "portrait"),
            "pixels_written": False,
            "frames_rendered": False,
            "mesh_generated": False,
            "scores": _scores(),
            "owner_id": user_id,
        }

    def _animation_studio(self, user_id: str, brief: str) -> dict[str, Any]:
        return {
            "kind": "animation_plan",
            "media_kind": "animation_plan",
            "styles": ["cartoon", "stylized_3d", "cinematic"],
            "continuity": "character_id_required",
            "specialists": [
                item["agent_id"]
                for item in (
                    _agent_plan(self.director, brief or "court métrage"),
                    _agent_plan(self.maestro, brief or "court métrage"),
                    _agent_plan(self.vfx, brief or "court métrage"),
                )
            ],
            "frames_rendered": False,
            "mesh_generated": False,
            "scores": _scores(),
            "owner_id": user_id,
        }

    def _emoji_asset(self, cue: str, *, generated: bool) -> dict[str, Any]:
        return {
            "asset_id": f"emoji-{cue}",
            "kind": "emoji_asset" if not generated else "emoji_concept",
            "media_kind": "emoji_runtime",
            "cue": cue,
            "generated": generated,
            "reused": not generated,
            "channels": ["face", "eyes", "mouth", "gesture"],
            "mesh_generated": False,
            "frames_rendered": False,
            "gif_bytes_written": False,
            "external_model_required": True,
            "scores": _scores(),
        }

    def _library_hit(self, text: str) -> str:
        lowered = text.lower()
        for cue, tokens in _LIBRARY.items():
            if any(token in lowered for token in tokens):
                return cue
        return ""

    def _identity(self, photos: list[str], observations: dict[str, float] | None) -> dict[str, Any]:
        traits = {}
        for trait in _TRAITS:
            if observations and trait in observations:
                traits[trait] = {
                    "status": "estimated",
                    "confidence": observations[trait],
                    "invented": False,
                }
            elif photos:
                traits[trait] = {"status": "not_measured", "confidence": None, "invented": False}
            else:
                traits[trait] = {"status": "unobserved", "confidence": None, "invented": False}
        return {"traits": traits, "reference_count": len(photos), "identical_claimed": False}

    def _blocked(self, user_id: str, reason: str) -> dict[str, Any]:
        return {
            "status": "BLOCKED",
            "reason": reason,
            "owner_id": user_id,
            "mesh_generated": False,
            "frames_rendered": False,
            "gif_bytes_written": False,
            "executed_external": False,
        }
