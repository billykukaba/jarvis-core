"""Roles of FUNET pole II. Local work on supplied values. No image, audio, or send."""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.agents import GhostwriterAgent
from app.agent_ecosystem.runtime import AgentTask
from app.group_funet import work
from app.personal_assistant.assistant import notification_priority, split_commands

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]

_KNOWN_OBJECTS = {"personne", "chat", "table", "voiture"}
_STYLES = {"professionnel": "Bonjour, ", "amical": "Salut, ", "direct": "", "poetique": "Voici, "}
_MESSAGE_TONES = {"calme": "Doucement, ", "direct": "", "chaleureux": "Avec plaisir, "}
_THEME_COLORS = {"#1a237e", "#c62828", "#000000", "#ffffff"}
_EMOTIONS = {"joie": "sourire", "colere": "froncement", "calme": "neutre"}
_REACTIONS = {"merci": "merci", "bonjour": "salut", "bravo": "bravo"}


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", body


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _text(payload: dict[str, Any]) -> str:
    value = payload.get("text")
    return value if isinstance(value, str) else ""


def scene_capture(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = {"bright": "shorter", "dark": "longer", "motion": "faster"}.get(str(payload.get("scene") or ""), "")
    return _done({"plan": plan, "accepted": bool(plan), "captured": False, "image_read": False})


def scene_segmenter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups = {"person": [], "object": [], "background": []}
    for item in payload.get("regions") or []:
        if not isinstance(item, dict):
            continue
        kind = item.get("kind")
        name = item.get("name")
        if kind in groups and isinstance(name, str) and name:
            groups[kind].append(name)
    return _done({**groups, "image_analyzed": False})


def subject_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    points = []
    for point in payload.get("points") or []:
        if isinstance(point, list) and len(point) >= 2 and _number(point[0]) and _number(point[1]):
            points.append([float(point[0]), float(point[1])])
    moved = len(points) >= 2 and points[0] != points[-1]
    return _done({"points": len(points), "moved": moved, "tracked": False})


def ar_placer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("name") or "")
    placed = bool(name) and _number(payload.get("x")) and _number(payload.get("y"))
    return _done({"name": name if placed else "", "placed": placed, "rendered": False})


def object_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    found = [item for item in _strings(payload.get("labels")) if item.lower() in _KNOWN_OBJECTS]
    return _done({"found": found, "image_analyzed": False})


def video_recommender(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    interests = set(_strings(payload.get("interests")))
    chosen = []
    for item in payload.get("videos") or []:
        if isinstance(item, dict) and item.get("topic") in interests and isinstance(item.get("id"), str):
            chosen.append(item["id"])
    return _done({"chosen": chosen, "feed_rewritten": False})


def feed_ranker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ranked = []
    for item in payload.get("videos") or []:
        if isinstance(item, dict) and isinstance(item.get("id"), str) and _number(item.get("score")):
            ranked.append((float(item["score"]), item["id"]))
    ranked.sort(reverse=True)
    return _done({"order": [item_id for _score, item_id in ranked], "feed_rewritten": False})


def anti_bubble(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    labels = _strings(payload.get("categories"))
    counts: dict[str, int] = {}
    for label in labels:
        counts[label] = counts.get(label, 0) + 1
    largest = max(counts, key=counts.get) if counts else ""
    dominated = bool(labels) and counts.get(largest, 0) / len(labels) > 0.8
    suggestion = next((item for item in _strings(payload.get("alternatives")) if item != largest), "")
    return _done({"dominated": dominated, "suggestion": suggestion if dominated else "", "feed_rewritten": False})


def feed_personalizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user_id = str(payload.get("user_id") or "")
    chosen = []
    for item in payload.get("videos") or []:
        if isinstance(item, dict) and item.get("user_id") == user_id and isinstance(item.get("id"), str):
            chosen.append(item["id"])
    return _done({"chosen": chosen, "mixed": False})


def interest_shift(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    previous = set(_strings(payload.get("previous")))
    current = set(_strings(payload.get("current")))
    return _done({"changed": previous != current and bool(previous or current), "applied": False})


def emoji_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tokens = [token for token in _text(payload).split() if token]
    return _done({"name": tokens[0] if tokens else "", "created": bool(tokens), "image_generated": False})


def emoji_3d(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    accepted = str(payload.get("style") or "") == "volume"
    return _done({"accepted": accepted, "mesh_generated": False})


def emotional_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "")
    return _done({"reaction": _EMOTIONS.get(tone, ""), "accepted": tone in _EMOTIONS, "image_generated": False})


def voice_emoji(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "")
    accepted = tone in {"joie", "calme"}
    return _done({"tone": tone if accepted else "", "accepted": accepted, "spoken": False, "audio_written": False})


def personal_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    for source, target in glossary.items():
        if isinstance(source, str) and source and isinstance(target, str) and source in text:
            text = text.replace(source, target)
    return _done({"text": text, "adapted": text != _text(payload), "image_generated": False})


def context_reaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    lowered = _text(payload).lower()
    reaction = next((name for token, name in _REACTIONS.items() if token in lowered), "")
    return _done({"reaction": reaction, "suggested": bool(reaction), "sent": False})


def emoji_library(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"names": _strings(payload.get("names")), "stored_external": False})


def emoji_export(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    target = str(payload.get("format") or "").lower()
    accepted = target in {"png", "gif", "webp"}
    return _done({"format": target if accepted else "", "accepted": accepted, "bytes_written": False, "shared": False})


def character_animator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    poses = _strings(payload.get("poses"))
    return _done({"poses": poses, "animated": False, "frames_rendered": False})


def keyframe_selector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    frames = [float(item) for item in payload.get("frames") or [] if _number(item)]
    keys = [frames[0], frames[-1]] if len(frames) >= 2 else frames
    return _done({"keys": keys, "frames_rendered": False})


def cartoon_export(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    target = str(payload.get("format") or "").lower()
    accepted = target in {"mp4", "webm"}
    return _done({"format": target if accepted else "", "accepted": accepted, "bytes_written": False, "transcoded": False})


def harassment_spotter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    target = str(payload.get("target") or "").lower()
    flagged = False
    for item in payload.get("messages") or []:
        if not isinstance(item, dict) or not isinstance(item.get("text"), str):
            continue
        lowered = item["text"].lower()
        if target and target in lowered and any(token in lowered for token in ("idiot", "imbecile")):
            flagged = True
    return _done({"flagged": flagged, "decision_made": False, "blocked": False, "accounts_banned": False})


def hate_speech_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    lowered = _text(payload).lower()
    flagged = "haine" in lowered or "hate" in lowered
    return _done({"flagged": flagged, "decision_made": False, "blocked": False})


def violence_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    labels = {item.lower() for item in _strings(payload.get("labels"))}
    return _done({"flagged": "violence" in labels, "image_analyzed": False, "decision_made": False})


def nudity_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    labels = {item.lower() for item in _strings(payload.get("labels"))}
    return _done({"flagged": "nudity" in labels, "image_analyzed": False, "decision_made": False})


def bot_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[tuple[str, str], int] = {}
    for item in payload.get("messages") or []:
        if isinstance(item, dict) and isinstance(item.get("author"), str) and isinstance(item.get("text"), str):
            key = (item["author"], item["text"])
            counts[key] = counts.get(key, 0) + 1
    flagged = any(count >= 3 for count in counts.values())
    return _done({"flagged": flagged, "accounts_banned": False})


def security_escalation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    escalated = str(payload.get("severity") or "") == "high"
    return _done({"escalated": escalated, "action_taken": False, "banned": False, "sent": False})


def screen_fit(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    width = payload.get("width")
    if not _whole(width):
        return _done({"adapted": False, "rendered": False})
    return _done({"columns": 1 if int(width) < 600 else 2, "adapted": True, "rendered": False})


def surface_opacity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    opacity = payload.get("opacity")
    accepted = _number(opacity) and 0 <= float(opacity) <= 1
    return _done({"opacity": float(opacity) if accepted else None, "accepted": accepted, "painted": False})


def visual_consistency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    colors = [item.lower() for item in _strings(payload.get("colors"))]
    consistent = bool(colors) and all(color in _THEME_COLORS for color in colors)
    return _done({"consistent": consistent, "painted": False})


def render_budget(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    effects = _strings(payload.get("effects"))
    return _done({"kept": effects[:3], "rendered": False})


def reformulator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = " ".join(_text(payload).split())
    return _done({"suggestion": text, "applied": False, "model_used": False})


def style_adapter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    style = str(payload.get("style") or "")
    prefix = _STYLES.get(style)
    text = _text(payload)
    return _done({"text": f"{prefix}{text}".strip() if prefix is not None else "", "accepted": prefix is not None, "rewritten": False})


def tone_adjuster(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "")
    prefix = _MESSAGE_TONES.get(tone)
    text = _text(payload)
    return _done({"text": f"{prefix}{text}".strip() if prefix is not None else "", "accepted": prefix is not None, "rewritten": False})


def message_translator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    changed = False
    for source, target in glossary.items():
        if isinstance(source, str) and source and isinstance(target, str) and source in text:
            text = text.replace(source, target)
            changed = True
    return _done({"text": text, "translated": changed, "model_used": False})


def writing_vocabulary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    allowed = set(_strings(payload.get("authorized")))
    text = _text(payload)
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    for source, target in glossary.items():
        if isinstance(source, str) and source in allowed and isinstance(target, str) and source in text:
            text = text.replace(source, target)
    return _done({"text": text, "adapted": text != _text(payload), "learned": False})


def text_continuation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    words = _strings(payload.get("candidates"))
    base = _text(payload).strip()
    suggestion = f"{base} {words[0]}".strip() if words else base
    return _done({"suggestion": suggestion, "applied": False, "model_used": False})


def audio_capture(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"captured": False, "audio_written": False, "samples_retained": False}
    count = len([item for item in payload.get("samples") or [] if _number(item)])
    return _done({"received": count, "captured": False, "audio_written": False, "samples_retained": False})


def speech_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = [float(item) for item in payload.get("samples") or [] if _number(item)]
    speech = sum(item != 0 for item in samples)
    return _done({"speech": speech, "silence": len(samples) - speech, "audio_written": False})


def voice_understanding(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    transcript = payload.get("transcript")
    text = transcript.strip() if isinstance(transcript, str) else ""
    kind = "command" if text else "empty"
    return _done({"kind": kind, "model_used": False, "audio_read": False})


def voice_command_reader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    transcript = payload.get("transcript") if isinstance(payload.get("transcript"), str) else ""
    return _done({"commands": split_commands(transcript), "executed": False})


def voice_segmenter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    transcript = payload.get("transcript") if isinstance(payload.get("transcript"), str) else ""
    return _done({"parts": split_commands(transcript), "audio_written": False})


def voice_interrupt(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"interrupted": bool(payload.get("interrupt")), "audio_stopped": False})


def voice_delay_reducer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    delays = [float(item) for item in payload.get("delays_ms") or [] if _number(item)]
    return _done({"chosen_ms": min(delays) if delays else None, "latency_guaranteed": False, "audio_written": False})


def message_reader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = _text(payload)
    priority = notification_priority(str(payload.get("title") or ""), text)
    kind = "question" if "?" in text else "note" if text else "empty"
    return _done({"kind": kind, "priority": priority, "sent": False})


def conversation_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    chat_id = str(payload.get("chat_id") or "")
    kept = []
    for item in payload.get("messages") or []:
        if isinstance(item, dict) and item.get("chat_id") == chat_id and isinstance(item.get("text"), str):
            kept.append(item["text"])
    return _done({"messages": kept, "disk_touched": False})


def authorized_auto_reply(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"sent": False, "reason": "not_authorized"}
    produced = GhostwriterAgent().handle(
        AgentTask(agent_id="omni_ghostwriter", objective=_text(payload) or "Réponse.", context={"mode": "suggestion"})
    )
    return _done({"draft": produced["result"]["draft"], "sent": False})


def chat_translator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    lines = []
    for line in _strings(payload.get("lines")):
        for source, target in glossary.items():
            if isinstance(source, str) and isinstance(target, str):
                line = line.replace(source, target)
        lines.append(line)
    return _done({"lines": lines, "model_used": False, "sent": False})


def chat_voice_helper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    transcript = payload.get("transcript")
    if not isinstance(transcript, str) or not transcript.strip():
        return _done({"transcript_produced": False, "audio_written": False})
    return _done({"text": transcript.strip(), "transcript_produced": True, "audio_written": False})


def media_helper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kind = str(payload.get("kind") or "")
    caption = str(payload.get("caption") or "")
    accepted = kind in {"image", "video", "audio"} and bool(caption)
    return _done({"kind": kind if accepted else "", "understood": accepted, "image_analyzed": False})


def chat_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    ready = bool(_text(payload).strip())
    return _done({"ready": ready, "sent": False, "second_brain": False})


def device_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = set(_strings(payload.get("devices_a")))
    right = set(_strings(payload.get("devices_b")))
    return _done({"only_a": sorted(left - right), "only_b": sorted(right - left), "synced": False})


def version_guard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    local = payload.get("local_version")
    remote = payload.get("remote_version")
    comparable = _whole(local) and _whole(remote)
    return _done({"newer": comparable and int(local) > int(remote), "stored_external": False})


def conflict_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"conflict": payload.get("left") != payload.get("right"), "merged": False})


def conflict_rule(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = payload.get("left")
    right = payload.get("right")
    rule = str(payload.get("rule") or "")
    if left == right:
        return _done({"chosen": left, "merged": False, "written": False})
    if rule == "local":
        return _done({"chosen": left, "merged": False, "written": False})
    if rule == "remote":
        return _done({"chosen": right, "merged": False, "written": False})
    return "BLOCKED", {"merged": False, "written": False, "reason": "no_rule"}


def resume_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    received = payload.get("received")
    expected = payload.get("expected")
    if not _whole(received) or not _whole(expected) or int(expected) < int(received):
        return _done({"remaining": None, "resumed": False, "bytes_sent": False})
    return _done({"remaining": int(expected) - int(received), "resumed": False, "bytes_sent": False})


def connection_state(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    offline = bool(payload.get("offline"))
    return _done({"available": not offline, "connected": False})


def transfer_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    local = set(_strings(payload.get("local_keys")))
    remote = set(_strings(payload.get("remote_keys")))
    return _done({"pending": sorted(local - remote), "skipped": sorted(local & remote), "bytes_sent": False})


HANDLERS: dict[str, Handler] = {
    "scene_capture": scene_capture,
    "scene_segmenter": scene_segmenter,
    "subject_tracker": subject_tracker,
    "ar_placer": ar_placer,
    "visual_effect": work.filter_blender,
    "object_detector": object_detector,
    "video_recommender": video_recommender,
    "feed_ranker": feed_ranker,
    "anti_bubble": anti_bubble,
    "feed_personalizer": feed_personalizer,
    "interest_shift": interest_shift,
    "emoji_generator": emoji_generator,
    "emoji_3d": emoji_3d,
    "facial_emoji": work.expression_extractor,
    "emotional_emoji": emotional_emoji,
    "voice_emoji": voice_emoji,
    "personal_reaction": personal_reaction,
    "context_reaction": context_reaction,
    "emoji_library": emoji_library,
    "emoji_export": emoji_export,
    "cartoon_look": work.cel_shading,
    "character_animator": character_animator,
    "scene_animator": work.background_changer,
    "keyframe_selector": keyframe_selector,
    "cartoon_render": work.batch_video_renderer,
    "cartoon_export": cartoon_export,
    "harassment_spotter": harassment_spotter,
    "hate_speech_detector": hate_speech_detector,
    "violence_detector": violence_detector,
    "nudity_detector": nudity_detector,
    "scam_detector": work.scam_bot_spotter,
    "fact_verifier": work.fake_news_cross_referencer,
    "bot_detector": bot_detector,
    "security_escalation": security_escalation,
    "screen_fit": screen_fit,
    "surface_opacity": surface_opacity,
    "visual_consistency": visual_consistency,
    "render_budget": render_budget,
    "reformulator": reformulator,
    "style_adapter": style_adapter,
    "tone_adjuster": tone_adjuster,
    "message_translator": message_translator,
    "writing_vocabulary": writing_vocabulary,
    "text_continuation": text_continuation,
    "audio_capture": audio_capture,
    "speech_detector": speech_detector,
    "voice_understanding": voice_understanding,
    "voice_command_reader": voice_command_reader,
    "voice_segmenter": voice_segmenter,
    "voice_interrupt": voice_interrupt,
    "voice_delay_reducer": voice_delay_reducer,
    "message_reader": message_reader,
    "conversation_memory": conversation_memory,
    "authorized_auto_reply": authorized_auto_reply,
    "chat_translator": chat_translator,
    "chat_voice_helper": chat_voice_helper,
    "media_helper": media_helper,
    "chat_assistant": chat_assistant,
    "device_sync": device_sync,
    "version_guard": version_guard,
    "conflict_detector": conflict_detector,
    "conflict_rule": conflict_rule,
    "transfer_queue": lambda payload: ("COMPLETED", {"order": _strings(payload.get("items")), "flushed": False, "bytes_sent": False}),
    "resume_sync": resume_sync,
    "connection_state": connection_state,
    "transfer_optimizer": transfer_optimizer,
}
