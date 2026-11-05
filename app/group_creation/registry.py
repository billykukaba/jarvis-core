"""Pôle III. Fourteen creation super-intelligences, each with ten roles.

Roles call the avatar studio, the creative studio, or the existing
forge, director, maestro and effects agents. They organize traits,
motion, emoji, shots and music. They do not write a mesh, a frame,
a GIF, a photo or an audio file.
"""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.agents import GhostwriterAgent
from app.agent_ecosystem.runtime import AgentTask
from app.avatar_media.engine import _LIBRARY, _MOTIONS, AvatarMediaStudio
from app.creative_intelligence.engine import CreativeStudio
from app.group_funet import pole as funet_pole
from app.group_funet import work as funet_work
from app.group_personal import pole as personal_pole
from app.group_personal import work as personal_work

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_STUDIO = AvatarMediaStudio()
_CREATIVE = CreativeStudio()
_POSES = {"debout", "assis", "salut"}
_MATERIALS = {"tissu", "metal", "bois"}
_SHOTS = {"large", "moyen", "serre"}
_ENVIRONMENTS = {"pluie", "soleil", "nuit"}
_LICENSES = {"personnel", "partage", "commercial"}
_EXPORTS = {"glb", "fbx"}


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body.setdefault("mesh_generated", False)
    body.setdefault("frames_rendered", False)
    body.setdefault("pixels_written", False)
    body.setdefault("gif_bytes_written", False)
    body.setdefault("audio_written", False)
    body.setdefault("bytes_written", False)
    return "COMPLETED", body


def _blocked(reason: str) -> tuple[str, dict[str, Any]]:
    return "BLOCKED", {
        "reason": reason,
        "mesh_generated": False,
        "frames_rendered": False,
        "pixels_written": False,
        "gif_bytes_written": False,
        "audio_written": False,
        "bytes_written": False,
        "published": False,
    }


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _consent(payload: dict[str, Any]) -> bool:
    return payload.get("consent") is True


def _copy(status: str, body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done(dict(body)) if status == "COMPLETED" else (status, dict(body))


def _observations(payload: dict[str, Any]) -> dict[str, float] | None:
    raw = payload.get("observations")
    if not isinstance(raw, dict):
        return None
    return {key: float(value) for key, value in raw.items() if isinstance(key, str) and _number(value)}


def _avatar(payload: dict[str, Any]) -> dict[str, Any] | None:
    if not _consent(payload):
        return None
    return _STUDIO.produce(
        str(payload.get("user_id") or "owner"),
        kind="avatar",
        photos=_strings(payload.get("photos")),
        consent=True,
        style=str(payload.get("style") or ""),
        mode=str(payload.get("mode") or "static"),
        observations=_observations(payload),
    )


def _trait(record: dict[str, Any], name: str) -> dict[str, Any]:
    trait = record["identity"]["traits"][name]
    return {"status": trait["status"], "confidence": trait["confidence"], "invented": trait["invented"]}


def _motion_name(text: str) -> str:
    lowered = text.lower()
    for token, name in _MOTIONS.items():
        if token in lowered:
            return name
    return ""


def _cue(text: str) -> str:
    lowered = text.lower()
    for cue, tokens in _LIBRARY.items():
        if any(token in lowered for token in tokens):
            return cue
    return ""


def _lerp(start: list[Any], end: list[Any], t: float) -> list[float]:
    return [round(float(left) + (float(right) - float(left)) * t, 6) for left, right in zip(start, end)]


def _agent(agent: Any, objective: str, **context: Any) -> dict[str, Any]:
    produced = agent.handle(AgentTask(agent_id=agent.agent_id, objective=objective, context=context))
    result = produced.get("result") if isinstance(produced, dict) else {}
    return result if isinstance(result, dict) else {}


def _project(payload: dict[str, Any]) -> dict[str, Any]:
    characters = [item for item in payload.get("characters") or [] if isinstance(item, dict)]
    return _CREATIVE.create_project(str(payload.get("user_id") or "owner"), str(payload.get("text") or ""), characters)


def photo_to_avatar(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    return _done({
        "asset_id": record["asset_id"],
        "photo_count": record["photo_count"],
        "rebuilt": record["rebuilt"],
        "external_model_required": True,
        "model_installed": False,
        "identity_identical": False,
    })


def identity_preservation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    name = str(payload.get("trait") or "eyes")
    trait = _trait(record, name)
    trait["trait_status"] = trait.pop("status")
    return _done({**trait, "identical_claimed": False, "external_model_required": True, "model_installed": False})


def face_reconstruction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return identity_preservation({**payload, "trait": str(payload.get("trait") or "eyes")})


def body_reconstruction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return identity_preservation({**payload, "trait": "morphology"})


def identity_3d(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    return _done({"pipeline": record["pipeline"], "organized": "model_plan" in record["pipeline"], "external_model_required": True, "model_installed": False})


def clothing_identity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    return _done({"wardrobe": record["wardrobe"], "applied_to_mesh": False, "external_model_required": True})


def hair_identity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return identity_preservation({**payload, "trait": "hair"})


def skin_texture(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return identity_preservation({**payload, "trait": "skin"})


def avatar_profile(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    return _done({"owner_id": record["owner_id"], "mode": record["mode"], "disk_touched": False, "external_model_required": True})


def avatar_security(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    allowed = str(payload.get("requester") or "") == record["owner_id"]
    return _done({"allowed": allowed, "encryption_applied": False, "external_model_required": True})


def facial_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_pole.facial_expression(payload)
    body["external_model_required"] = True
    return _copy(status, body)


def eye_movement(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.eye_tracker(payload)
    body["camera_used"] = False
    return _copy(status, body)


def micro_expressions(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*personal_work.micro_expression(payload))


def lip_sync_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.lip_sync(payload))


def gesture_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*personal_work.gesture_binder(payload))


def body_motion(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*personal_pole.body_movement(payload))


def breathing_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*personal_work.breathing_simulator(payload))


def _spring(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    force = payload.get("force")
    stiffness = payload.get("stiffness")
    if not _number(force) or not _number(stiffness) or float(stiffness) <= 0:
        return _done({"displacement": None, "simulated": False})
    return _done({"displacement": round(float(force) / float(stiffness), 6), "simulated": False})


def hair_physics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _spring(payload)


def cloth_physics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _spring(payload)


def emotion_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"motion": _motion_name(str(payload.get("text") or "")), "applied_to_mesh": False, "external_model_required": True})


def animation_library(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return _done({"motions": sorted(set(_MOTIONS.values())), "stored_external": False})


def motion_retargeting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = set(_strings(payload.get("source")))
    target = set(_strings(payload.get("target")))
    return _done({"mapped": sorted(source & target), "applied_to_mesh": False})


def mocap_reader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    markers = payload.get("markers") if isinstance(payload.get("markers"), list) else []
    return _done({"count": len(markers), "captured": False, "device_connected": False})


def gesture_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return gesture_animation(payload)


def dance_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"motion": _motion_name(str(payload.get("text") or "danser")), "external_model_required": True})


def action_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    poses = _strings(payload.get("poses"))
    return _done({"poses": poses, "count": len(poses), "executed": False})


def pose_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("pose") or "")
    return _done({"pose": name if name in _POSES else "", "accepted": name in _POSES})


def motion_interpolation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    start = payload.get("start") if isinstance(payload.get("start"), list) else []
    end = payload.get("end") if isinstance(payload.get("end"), list) else []
    t = payload.get("t")
    if not start or not end or not _number(t):
        return _done({"point": [], "frames_rendered": False})
    return _done({"point": _lerp(start, end, float(t))})


def physics_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*personal_work.physics_step(payload))


def animation_export(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    target = str(payload.get("format") or "").lower()
    return _done({"format": target if target in _EXPORTS else "", "accepted": target in _EXPORTS})


def _forge_stage(stage: str) -> tuple[str, dict[str, Any]]:
    result = _agent(_STUDIO.forge, stage)
    return _done({"present": stage in result.get("stages", []), "external_model_required": True, "model_installed": False})


def gaussian_splatting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    status, body = _forge_stage("nerf_or_gaussian_splatting")
    body["splats_written"] = False
    return status, body


def nerf_views(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    views = payload.get("views") if isinstance(payload.get("views"), list) else []
    status, body = _forge_stage("nerf_or_gaussian_splatting")
    body["views"] = len(views)
    body["reconstructed"] = False
    return status, body


def neural_mesh(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return _forge_stage("rigging")


def reconstruction_3d(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = _forge_stage("photogrammetry")
    body["photo_count"] = len(_strings(payload.get("photos")))
    body["reconstructed"] = False
    return status, body


def object_scanner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("object") or "")
    return _done({"object": name, "accepted": bool(name), "scanned": False, "device_connected": False})


def texture_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.texture_streamer(payload)
    body["pixels_written"] = False
    return _copy(status, body)


def material_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("material") or "")
    return _done({"material": name if name in _MATERIALS else "", "accepted": name in _MATERIALS})


def scene_lighting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*personal_work.dynamic_lighting(payload))


def scene_physics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return physics_animation(payload)


def export_3d(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return animation_export(payload)


def emoji_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _blocked("consent_required")
    text = str(payload.get("text") or "")
    reaction = _STUDIO.react(str(payload.get("user_id") or "owner"), text)
    return _done({
        "cue": reaction.get("cue", ""),
        "generated": reaction.get("generated", False),
        "image_generated": False,
        "external_model_required": True,
        "model_installed": False,
    })


def emoji_3d(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_pole.emoji_3d(payload))


def face_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_work.expression_extractor(payload)
    body["image_generated"] = False
    return _copy(status, body)


def emotion_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_pole.emotional_emoji(payload)
    body["image_generated"] = False
    return _copy(status, body)


def motion_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.animation_looper(payload))


def voice_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_pole.voice_emoji(payload))


def reaction_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"cue": _cue(str(payload.get("text") or "")), "sent": False, "image_generated": False})


def emoji_context(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_pole.context_reaction(payload)
    body["image_generated"] = False
    return _copy(status, body)


def personalized_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_pole.personal_reaction(payload)
    body["image_generated"] = False
    return _copy(status, body)


def emoji_library(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_pole.emoji_library(payload))


def reaction_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"cue": _cue(str(payload.get("text") or "")), "prediction_is_fact": False, "sent": False})


def reaction_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return reaction_emoji(payload)


def gif_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_pole.emoji_export(payload))


def emoji_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return reaction_emoji(payload)


def avatar_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    reaction = _STUDIO.react(record["owner_id"], str(payload.get("text") or ""), avatar_id=record["asset_id"])
    return _done({
        "kind": reaction.get("kind", ""),
        "cue": reaction.get("cue", ""),
        "external_model_required": True,
        "model_installed": False,
    })


def sticker_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.sticker_share_optimizer(payload))


def emotional_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return emotion_emoji(payload)


def chat_context_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return emoji_context(payload)


def realtime_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    delay = payload.get("delay_ms")
    ready = _number(delay) and 0 <= float(delay) <= 200
    return _done({"ready": ready, "sent": False})


def reaction_safety(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    flagged = any(token in text for token in ("idiot", "haine", "imbecile"))
    return _done({"flagged": flagged, "accepted": not flagged, "sent": False, "accounts_banned": False})


def gif_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.animation_looper(payload))


def face_gif(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_work.expression_extractor(payload)
    body["gif_bytes_written"] = False
    return _copy(status, body)


def avatar_gif(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    exported = _STUDIO.produce(record["owner_id"], kind="gif", consent=True, avatar_id=record["asset_id"], text=str(payload.get("text") or "saluer"))
    return _done({
        "distinct_from_avatar": exported.get("distinct_from_avatar", False),
        "motion": exported.get("motion", ""),
        "external_model_required": True,
    })


def motion_gif(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"motion": _motion_name(str(payload.get("text") or "")), "external_model_required": True})


def meme_gif(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    caption = str(payload.get("caption") or "")
    return _done({"caption": caption, "image_generated": False})


def loop_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return gif_generator(payload)


def background_removal(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_work.background_extractor(payload)
    body["pixels_written"] = False
    return _copy(status, body)


def gif_compression(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_work.ultra_compression(payload)
    body["bytes_written"] = False
    body["gif_bytes_written"] = False
    return _copy(status, body)


def sticker_export(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return gif_reaction(payload)


def gif_library(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = _strings(payload.get("names"))
    return _done({"names": names, "count": len(names), "stored_external": False})


def image_enhancement(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = funet_work.visual_artefact_filter(payload)
    body["pixels_written"] = False
    return _copy(status, body)


def generative_fill(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    region = payload.get("region") if isinstance(payload.get("region"), list) else []
    return _done({"region": region, "filled": False, "external_model_required": True, "model_installed": False})


def photo_background(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.background_changer(payload))


def photo_lighting(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return scene_lighting(payload)


def photo_clothing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("clothing") or "")
    return _done({"clothing": name, "accepted": bool(name), "image_written": False})


def face_editing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _blocked("consent_required")
    trait = str(payload.get("trait") or "")
    allowed = set(_strings(payload.get("authorized")))
    accepted = bool(trait) and trait in allowed
    return _done({"trait": trait if accepted else "", "accepted": accepted, "edited": False, "external_model_required": True})


def object_removal(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = _strings(payload.get("objects"))
    return _done({"removed": names, "image_written": False})


def photo_scene(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = _STUDIO.produce(str(payload.get("user_id") or "owner"), kind="photo", text=str(payload.get("text") or ""))
    return _done({"pipeline": plan["pipeline"], "prepared": "quality" in plan["pipeline"], "external_model_required": True, "model_installed": False})


def style_transfer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.style_swapper(payload)
    body["external_model_required"] = True
    return _copy(status, body)


def photo_quality(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    sharpness = payload.get("sharpness")
    accepted = _number(sharpness) and float(sharpness) >= 0.5
    return _done({"accepted": accepted, "pixels_rewritten": False})


def text_to_video(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = _agent(_STUDIO.director, str(payload.get("text") or ""))
    return _done({
        "scene": result.get("scene", ""),
        "real_video_engine": result.get("real_video_engine", "not_connected"),
        "photorealism_guaranteed": False,
        "external_model_required": True,
        "model_installed": False,
    })


def image_to_video(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    image_id = str(payload.get("image_id") or "")
    return _done({"image_id": image_id, "animated": False, "external_model_required": True, "model_installed": False})


def human_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = _avatar(payload)
    if record is None:
        return _blocked("consent_required")
    return _done({"identity_identical": False, "external_model_required": True, "model_installed": False})


def video_scene(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    shots = [item for item in payload.get("shots") or [] if isinstance(item, dict)]
    shots.sort(key=lambda item: float(item["at"]) if _number(item.get("at")) else 0)
    return _done({"order": [str(item.get("name") or "") for item in shots]})


def camera_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    shot = str(payload.get("shot") or "")
    return _done({"shot": shot if shot in _SHOTS else "", "accepted": shot in _SHOTS})


def video_dialogue(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    lines = _strings(payload.get("lines"))
    return _done({"lines": lines, "count": len(lines), "spoken": False})


def video_lip_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return lip_sync_animation(payload)


def video_continuity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    identities = [str(item.get("character_id")) for item in payload.get("shots") or [] if isinstance(item, dict) and item.get("character_id")]
    coherent = len(set(identities)) == 1 and bool(identities)
    return _done({"coherent": coherent})


def video_editing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    clips = _strings(payload.get("clips"))
    return _done({"order": clips, "edited": False})


def video_quality(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    height = payload.get("height")
    accepted = _number(height) and float(height) >= 720
    return _done({"accepted": accepted, "photorealism_guaranteed": False})


def cartoon_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return style_transfer(payload)


def character_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_pole.character_animator(payload))


def scene_animation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    scenes = _strings(payload.get("scenes"))
    return _done({"scenes": scenes, "count": len(scenes)})


def animation_keyframes(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_pole.keyframe_selector(payload))


def animation_interpolation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.keyframe_interpolator(payload))


def animation_audio(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.cartoon_audio_synth(payload))


def animation_foley(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_work.foley_sound(payload))


def animation_lip_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return lip_sync_animation(payload)


def animation_rendering(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = _agent(_STUDIO.maestro, str(payload.get("text") or "court metrage"))
    stages = result.get("stages") or []
    return _done({"prepared": "RENDER" in stages, "rendered": False, "external_model_required": True, "model_installed": False})


def animation_export_role(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*funet_pole.cartoon_export(payload))


def storyboard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    project = _project(payload)
    if project["status"] == "BLOCKED":
        blocked = _blocked("consent_required")
        blocked[1]["model_installed"] = False
        return blocked
    shots = project["versions"][0]["scenes"][0]["shots"]
    return _done({
        "cameras": [shot["camera"] for shot in shots],
        "photorealism_guaranteed": False,
        "model_installed": False,
        "disk_touched": False,
    })


def shot_planner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = storyboard(payload)
    if status != "COMPLETED":
        return status, body
    return _done({"count": len(body["cameras"]), "disk_touched": False, "model_installed": False})


def camera_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = _agent(_STUDIO.director, str(payload.get("text") or "plan"), resolution=payload.get("resolution") or "unspecified")
    metrics = result.get("quality_metrics") or {}
    return _done({"resolution": metrics.get("resolution_target"), "photorealism_guaranteed": False, "model_installed": False})


def actor_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return body_motion(payload)


def lighting_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return scene_lighting(payload)


def scene_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = _agent(_STUDIO.director, str(payload.get("text") or ""))
    return _done({"scene": result.get("scene", ""), "photorealism_guaranteed": False, "model_installed": False})


def editing_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return video_editing(payload)


def music_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = _agent(_STUDIO.maestro, str(payload.get("text") or "theme"))
    return _done({"prepared": "AUDIO" in (result.get("stages") or []), "rendered": False})


def vfx_director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    events = payload.get("events") if isinstance(payload.get("events"), list) else []
    result = _agent(_STUDIO.vfx, "effets", director_events=events)
    return _done({"effects": result.get("effects") or [], "rendered": False})


def final_cut(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    clips = _strings(payload.get("clips"))
    return _done({"order": clips, "ready": bool(clips), "published": False})


def music_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    notes = [int(item) for item in payload.get("notes") or [] if isinstance(item, int) and not isinstance(item, bool)]
    return _done({"notes": notes, "count": len(notes)})


def song_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    sections = _strings(payload.get("sections"))
    return _done({"sections": sections, "count": len(sections)})


def melody(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    notes = [int(item) for item in payload.get("notes") or [] if isinstance(item, int) and not isinstance(item, bool)]
    intervals = [notes[index] - notes[index - 1] for index in range(1, len(notes))]
    return _done({"intervals": intervals})


def harmony(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    notes = [int(item) for item in payload.get("notes") or [] if isinstance(item, int) and not isinstance(item, bool)]
    return _done({"count": len(notes), "chord": len(notes) >= 3})


def rhythm(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    bpm = payload.get("bpm")
    accepted = _number(bpm) and 40 <= float(bpm) <= 240
    return _done({"bpm": float(bpm) if accepted else None, "accepted": accepted})


def lyrics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    produced = GhostwriterAgent().handle(AgentTask(agent_id="omni_ghostwriter", objective=text or "Paroles.", context={"mode": "suggestion"}))
    draft = produced["result"]
    return _done({"draft": draft["draft"], "sung": False, "sent": draft["sent"]})


def maestro_voice(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").strip()
    return _done({"ready": bool(text), "spoken": False})


def multi_track(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tracks = _strings(payload.get("tracks"))
    return _done({"tracks": tracks, "count": len(tracks), "mixed": False})


def mixing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    levels = [float(item) for item in payload.get("levels") or [] if _number(item)]
    return _done({"balanced": bool(levels) and max(levels) <= 1, "mixed": False})


def mastering(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    peak = payload.get("peak")
    needs_limit = _number(peak) and float(peak) > 1
    return _done({"needs_limit": needs_limit, "limited": False})


def particle_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    count = payload.get("count")
    return _done({"count": int(count) if isinstance(count, int) and not isinstance(count, bool) and count >= 0 else 0, "rendered": False})


def fluid_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    viscosity = payload.get("viscosity")
    accepted = _number(viscosity) and float(viscosity) >= 0
    return _done({"viscosity": float(viscosity) if accepted else None, "accepted": accepted, "simulated": False})


def fire_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    intensity = payload.get("intensity")
    accepted = _number(intensity) and 0 <= float(intensity) <= 1
    return _done({"intensity": float(intensity) if accepted else None, "accepted": accepted, "rendered": False})


def smoke_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    density = payload.get("density")
    accepted = _number(density) and 0 <= float(density) <= 1
    return _done({"density": float(density) if accepted else None, "accepted": accepted, "rendered": False})


def lighting_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return scene_lighting(payload)


def environment_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("name") or "")
    return _done({"name": name if name in _ENVIRONMENTS else "", "accepted": name in _ENVIRONMENTS, "rendered": False})


def motion_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    speed = payload.get("speed")
    accepted = _number(speed) and float(speed) >= 0
    return _done({"speed": float(speed) if accepted else None, "accepted": accepted, "rendered": False})


def cinematic_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return scene_director(payload)


def ar_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not _consent(payload):
        return _blocked("consent_required")
    anchor = str(payload.get("anchor") or "")
    return _done({"anchor": anchor, "placed": False, "camera_used": False, "rendered": False})


def realtime_fx(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_work.frame_rate_locker(payload)
    body["rendered"] = False
    return _copy(status, body)


def creative_planner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.personal_assistant.assistant import split_commands

    steps = split_commands(str(payload.get("text") or ""))
    return _done({"steps": steps, "count": len(steps), "executed": False})


def asset_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = _strings(payload.get("names"))
    return _done({"names": names, "count": len(names), "stored_external": False})


def version_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    versions = [item for item in payload.get("versions") or [] if isinstance(item, dict) and _number(item.get("version"))]
    versions.sort(key=lambda item: float(item["version"]))
    return _done({"order": [int(item["version"]) if float(item["version"]).is_integer() else item["version"] for item in versions], "written": False})


def creative_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _copy(*personal_pole.authorized_context_keeper(payload))


def quality_control(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    failed = payload.get("failed")
    accepted = isinstance(failed, int) and not isinstance(failed, bool) and failed == 0
    return _done({"accepted": accepted, "published": False})


def render_queue(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    clips = _strings(payload.get("clips"))
    return _done({"order": clips, "started": False})


def collaboration(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    users = _strings(payload.get("users"))
    return _done({"users": users, "count": len(users), "sent": False})


def publishing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    grants = _strings(payload.get("grants"))
    if "publish" not in grants:
        return _blocked("grant_required")
    return _done({"prepared": True, "published": False, "sent": False})


def rights_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    license_name = str(payload.get("license") or "")
    return _done({
        "license": license_name if license_name in _LICENSES else "",
        "accepted": license_name in _LICENSES,
        "commercial": license_name == "commercial",
        "transferred": False,
    })


def creative_marketplace(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    title = str(payload.get("title") or "")
    price = payload.get("price")
    accepted = bool(title) and _number(price) and float(price) >= 0
    return _done({"title": title if accepted else "", "accepted": accepted, "listed": False, "published": False})


HANDLERS: dict[str, Handler] = {
    "cre_photo_to_avatar": photo_to_avatar,
    "cre_identity_preservation": identity_preservation,
    "cre_face_reconstruction": face_reconstruction,
    "cre_body_reconstruction": body_reconstruction,
    "cre_identity_3d": identity_3d,
    "cre_clothing_identity": clothing_identity,
    "cre_hair_identity": hair_identity,
    "cre_skin_texture": skin_texture,
    "cre_avatar_profile": avatar_profile,
    "cre_avatar_security": avatar_security,
    "cre_facial_animation": facial_animation,
    "cre_eye_movement": eye_movement,
    "cre_micro_expressions": micro_expressions,
    "cre_lip_sync_animation": lip_sync_animation,
    "cre_gesture_animation": gesture_animation,
    "cre_body_motion": body_motion,
    "cre_breathing_animation": breathing_animation,
    "cre_hair_physics": hair_physics,
    "cre_cloth_physics": cloth_physics,
    "cre_emotion_animation": emotion_animation,
    "cre_animation_library": animation_library,
    "cre_motion_retargeting": motion_retargeting,
    "cre_mocap_reader": mocap_reader,
    "cre_gesture_generation": gesture_generation,
    "cre_dance_generation": dance_generation,
    "cre_action_generation": action_generation,
    "cre_pose_generator": pose_generator,
    "cre_motion_interpolation": motion_interpolation,
    "cre_physics_animation": physics_animation,
    "cre_animation_export": animation_export,
    "cre_gaussian_splatting": gaussian_splatting,
    "cre_nerf_views": nerf_views,
    "cre_neural_mesh": neural_mesh,
    "cre_reconstruction_3d": reconstruction_3d,
    "cre_object_scanner": object_scanner,
    "cre_texture_generator": texture_generator,
    "cre_material_generator": material_generator,
    "cre_scene_lighting": scene_lighting,
    "cre_scene_physics": scene_physics,
    "cre_export_3d": export_3d,
    "cre_emoji_generator": emoji_generator,
    "cre_emoji_3d": emoji_3d,
    "cre_face_emoji": face_emoji,
    "cre_emotion_emoji": emotion_emoji,
    "cre_motion_emoji": motion_emoji,
    "cre_voice_emoji": voice_emoji,
    "cre_reaction_emoji": reaction_emoji,
    "cre_emoji_context": emoji_context,
    "cre_personalized_emoji": personalized_emoji,
    "cre_emoji_library": emoji_library,
    "cre_reaction_predictor": reaction_predictor,
    "cre_reaction_generator": reaction_generator,
    "cre_gif_reaction": gif_reaction,
    "cre_emoji_reaction": emoji_reaction,
    "cre_avatar_reaction": avatar_reaction,
    "cre_sticker_reaction": sticker_reaction,
    "cre_emotional_reaction": emotional_reaction,
    "cre_chat_context_reaction": chat_context_reaction,
    "cre_realtime_reaction": realtime_reaction,
    "cre_reaction_safety": reaction_safety,
    "cre_gif_generator": gif_generator,
    "cre_face_gif": face_gif,
    "cre_avatar_gif": avatar_gif,
    "cre_motion_gif": motion_gif,
    "cre_meme_gif": meme_gif,
    "cre_loop_engine": loop_engine,
    "cre_background_removal": background_removal,
    "cre_gif_compression": gif_compression,
    "cre_sticker_export": sticker_export,
    "cre_gif_library": gif_library,
    "cre_image_enhancement": image_enhancement,
    "cre_generative_fill": generative_fill,
    "cre_photo_background": photo_background,
    "cre_photo_lighting": photo_lighting,
    "cre_photo_clothing": photo_clothing,
    "cre_face_editing": face_editing,
    "cre_object_removal": object_removal,
    "cre_photo_scene": photo_scene,
    "cre_style_transfer": style_transfer,
    "cre_photo_quality": photo_quality,
    "cre_text_to_video": text_to_video,
    "cre_image_to_video": image_to_video,
    "cre_human_generation": human_generation,
    "cre_video_scene": video_scene,
    "cre_camera_generation": camera_generation,
    "cre_video_dialogue": video_dialogue,
    "cre_video_lip_sync": video_lip_sync,
    "cre_video_continuity": video_continuity,
    "cre_video_editing": video_editing,
    "cre_video_quality": video_quality,
    "cre_cartoon_animation": cartoon_animation,
    "cre_character_animation": character_animation,
    "cre_scene_animation": scene_animation,
    "cre_animation_keyframes": animation_keyframes,
    "cre_animation_interpolation": animation_interpolation,
    "cre_animation_audio": animation_audio,
    "cre_animation_foley": animation_foley,
    "cre_animation_lip_sync": animation_lip_sync,
    "cre_animation_rendering": animation_rendering,
    "cre_cartoon_export": animation_export_role,
    "cre_storyboard": storyboard,
    "cre_shot_planner": shot_planner,
    "cre_camera_director": camera_director,
    "cre_actor_director": actor_director,
    "cre_lighting_director": lighting_director,
    "cre_scene_director": scene_director,
    "cre_editing_director": editing_director,
    "cre_music_director": music_director,
    "cre_vfx_director": vfx_director,
    "cre_final_cut": final_cut,
    "cre_music_generation": music_generation,
    "cre_song_generation": song_generation,
    "cre_melody": melody,
    "cre_harmony": harmony,
    "cre_rhythm": rhythm,
    "cre_lyrics": lyrics,
    "cre_maestro_voice": maestro_voice,
    "cre_multi_track": multi_track,
    "cre_mixing": mixing,
    "cre_mastering": mastering,
    "cre_particle_fx": particle_fx,
    "cre_fluid_fx": fluid_fx,
    "cre_fire_fx": fire_fx,
    "cre_smoke_fx": smoke_fx,
    "cre_lighting_fx": lighting_fx,
    "cre_environment_fx": environment_fx,
    "cre_motion_fx": motion_fx,
    "cre_cinematic_fx": cinematic_fx,
    "cre_ar_fx": ar_fx,
    "cre_realtime_fx": realtime_fx,
    "cre_creative_planner": creative_planner,
    "cre_asset_manager": asset_manager,
    "cre_version_manager": version_manager,
    "cre_creative_memory": creative_memory,
    "cre_quality_control": quality_control,
    "cre_render_queue": render_queue,
    "cre_collaboration": collaboration,
    "cre_publishing": publishing,
    "cre_rights_manager": rights_manager,
    "cre_creative_marketplace": creative_marketplace,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("cre_personal_avatar", "OMNI Personal Avatar", tuple(list(HANDLERS)[0:10])),
    ("cre_living_avatar", "OMNI Living Avatar", tuple(list(HANDLERS)[10:20])),
    ("cre_avatar_animation", "OMNI Avatar Animation", tuple(list(HANDLERS)[20:30])),
    ("cre_3d_forge", "OMNI 3D Forge", tuple(list(HANDLERS)[30:40])),
    ("cre_living_emoji", "OMNI Living Emoji", tuple(list(HANDLERS)[40:50])),
    ("cre_chat_reaction", "OMNI Chat Reaction", tuple(list(HANDLERS)[50:60])),
    ("cre_gif_studio", "OMNI GIF Studio", tuple(list(HANDLERS)[60:70])),
    ("cre_photo_studio", "OMNI Photo Studio", tuple(list(HANDLERS)[70:80])),
    ("cre_video_studio", "OMNI Video Studio", tuple(list(HANDLERS)[80:90])),
    ("cre_animation_studio", "OMNI Animation Studio", tuple(list(HANDLERS)[90:100])),
    ("cre_director", "OMNI Director", tuple(list(HANDLERS)[100:110])),
    ("cre_maestro", "OMNI Maestro", tuple(list(HANDLERS)[110:120])),
    ("cre_vfx", "OMNI VFX", tuple(list(HANDLERS)[120:130])),
    ("cre_production", "OMNI Creative Production", tuple(list(HANDLERS)[130:140])),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [{"super_id": super_id, "name": name, "agents": list(agents)} for super_id, name, agents in _SUPERS]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(agents)
    return []


def run_agent(super_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id not in set(list_agents(super_id)):
        return {"super_id": super_id, "agent_id": agent_id, "status": "FAILED", "result": {"reason": "unknown_agent"}, "external_execution": False}
    status, result = HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)
