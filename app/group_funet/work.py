"""Local FUNET jobs for slots that only returned an empty dossier.

They use values the caller already supplied. They do not read an image,
write a video, fetch a feed, send a push, or check a real signature.
"""

from __future__ import annotations

import re
from typing import Any

_INSULTS = ("idiot", "imbecile", "haine")
_CLICKBAIT = ("incroyable", "choc", "tu ne croiras", "secret")
_HOURS = re.compile(r"\b\d{1,2}h\d{0,2}\b")
_TONES = {
    "professionnel": "Bonjour, ",
    "amical": "Salut, ",
    "poetique": "Voici, ",
    "direct": "",
}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _numbers(value: Any) -> list[float]:
    if not isinstance(value, list):
        return []
    return [float(item) for item in value if _number(item)]


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", body


def depth_estimator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    depths = _numbers(payload.get("depths"))
    if not depths:
        return _done({"depth_computed": False, "image_read": False})
    return _done({"min": min(depths), "max": max(depths), "depth_computed": True, "image_read": False})


def mesh_painter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    texture = str(payload.get("texture") or "")
    return _done({"texture": texture, "applied": bool(texture), "mesh_generated": False})


def skeletal_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    joints = [item for item in payload.get("joints") or [] if isinstance(item, dict) and isinstance(item.get("name"), str)]
    return _done({"count": len(joints), "tracked": False, "samples_taken": False})


def cinematic_blur(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    radius = payload.get("radius")
    accepted = _number(radius) and 0 <= float(radius) <= 20
    return _done({"radius": float(radius) if accepted else None, "accepted": accepted, "rendered": False})


def particle_emitter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kind = str(payload.get("kind") or "")
    count = payload.get("count")
    accepted = kind in {"rain", "spark", "neon"} and _whole(count)
    return _done({"kind": kind if accepted else "", "count": count if accepted else 0, "rendered": False})


def occlusion_handler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    front = payload.get("front") if isinstance(payload.get("front"), str) else ""
    back = payload.get("back") if isinstance(payload.get("back"), str) else ""
    return _done({"order": [front, back] if front and back else [], "computed": bool(front and back)})


def lighting_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    brightness = payload.get("brightness")
    if not _number(brightness):
        return _done({"level": "", "synced": False})
    value = float(brightness)
    level = "low" if value < 0.3 else "high" if value > 0.7 else "mid"
    return _done({"level": level, "synced": False})


def stabilization_smoother(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = _numbers(payload.get("offsets"))
    if not samples:
        return _done({"mean": None, "stabilized": False})
    return _done({"mean": sum(samples) / len(samples), "stabilized": False})


def filter_blender(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = _numbers(payload.get("left"))
    right = _numbers(payload.get("right"))
    if len(left) != 3 or len(right) != 3:
        return _done({"color": [], "blended": False})
    return _done({"color": [(left[index] + right[index]) / 2 for index in range(3)], "blended": True})


def gpu_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tasks = _strings(payload.get("tasks"))
    return _done({"kept": tasks[:1], "queued": tasks[1:], "gpu_used": False})


def prefetch_streamer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"next": _strings(payload.get("items"))[:3], "bytes_fetched": False})


def audio_match_indexer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tempo = payload.get("tempo")
    matches = []
    if _number(tempo):
        for item in payload.get("tracks") or []:
            if isinstance(item, dict) and item.get("tempo") == tempo and isinstance(item.get("title"), str):
                matches.append(item["title"])
    return _done({"matches": matches, "indexed": False})


def trend_catalyst(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts = payload.get("counts") if isinstance(payload.get("counts"), dict) else {}
    ranked = [(int(value), key) for key, value in counts.items() if isinstance(key, str) and _whole(value)]
    ranked.sort(reverse=True)
    return _done({"top": ranked[0][1] if ranked else "", "trend_fetched": False, "injected": False})


def interaction_vectorizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    likes = payload.get("likes")
    shares = payload.get("shares")
    comments = payload.get("comments")
    if not all(_whole(item) for item in (likes, shares, comments)):
        return _done({"score": None, "vectors_written": False})
    return _done({"score": int(likes) + 2 * int(shares) + int(comments), "vectors_written": False})


def face_caricaturer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    label = str(payload.get("label") or "")
    return _done({"label": label, "image_generated": False})


def prompt_to_vector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tokens = str(payload.get("text") or "").split()
    return _done({"tokens": tokens, "vector_written": False})


def animation_looper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    frames = _strings(payload.get("frames"))
    loop = frames + frames[:1] if frames else []
    return _done({"loop": loop, "gif_written": False})


def background_extractor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    subject = str(payload.get("subject") or "")
    return _done({"subject": subject, "kept": bool(subject), "image_written": False})


def emoji_palette_injector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = _strings(payload.get("names"))
    return _done({"names": names, "keyboard_installed": False, "image_written": False})


def expression_extractor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    label = str(payload.get("label") or "")
    accepted = label in {"smile", "neutral", "frown"}
    return _done({"label": label if accepted else "", "accepted": accepted, "face_analyzed": False})


def sticker_share_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    size = payload.get("size_kb")
    ready = _number(size) and 0 <= float(size) <= 50
    return _done({"ready": ready, "shared": False})


def contour_vectorizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    points = payload.get("points") if isinstance(payload.get("points"), list) else []
    return _done({"count": len(points), "vector_written": False})


def cel_shading(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    colors = _strings(payload.get("colors"))
    return _done({"colors": colors, "rendered": False})


def keyframe_interpolator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    frames = _numbers(payload.get("frames"))
    if len(frames) < 2:
        return _done({"midpoint": None, "frames_rendered": False})
    return _done({"midpoint": (frames[0] + frames[1]) / 2, "frames_rendered": False})


def cartoon_audio_synth(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    pitch = payload.get("pitch")
    accepted = _number(pitch) and 0.5 <= float(pitch) <= 2
    return _done({"pitch": float(pitch) if accepted else None, "accepted": accepted, "audio_written": False})


def foley_sound(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    action = str(payload.get("action") or "")
    sounds = {"pas": "pas_cartoon", "saut": "boing"}
    return _done({"sound": sounds.get(action, ""), "audio_written": False})


def background_changer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("background") or "")
    return _done({"background": name, "accepted": bool(name), "image_written": False})


def lip_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    video = payload.get("video_ms")
    audio = payload.get("audio_ms")
    if not _number(video) or not _number(audio):
        return _done({"offset_ms": None, "aligned": False})
    return _done({"offset_ms": float(video) - float(audio), "aligned": True})


def framerate_switch(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    fps = payload.get("fps")
    accepted = isinstance(fps, int) and not isinstance(fps, bool) and fps in {24, 60}
    return _done({"fps": fps if accepted else None, "accepted": accepted, "transcoded": False})


def visual_artefact_filter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = _numbers(payload.get("samples"))
    if len(samples) < 3:
        return _done({"kept": samples, "frames_rendered": False})
    ordered = sorted(abs(item) for item in samples)
    limit = ordered[len(ordered) // 2] * 3 or 1.0
    kept = [item for item in samples if abs(item) <= limit]
    return _done({"kept": kept, "removed": len(samples) - len(kept), "frames_rendered": False})


def batch_video_renderer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    clips = _strings(payload.get("clips"))
    return _done({"order": clips, "frames_rendered": False, "published": False})


def text_toxicity_filter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    lowered = text.lower()
    found = [token for token in _INSULTS if token in lowered]
    masked = text
    for token in found:
        masked = re.sub(token, "…", masked, flags=re.IGNORECASE)
    return _done({"text": masked, "flagged": bool(found), "decision_made": False, "blocked": False, "model_used": False})


def nudity_violence_scanner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    labels = {item.lower() for item in _strings(payload.get("labels"))}
    flagged = bool(labels.intersection({"nudity", "violence"}))
    return _done({"flagged": flagged, "image_analyzed": False, "decision_made": False})


def fake_news_cross_referencer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    claim = str(payload.get("claim") or "").strip().lower()
    sources = _strings(payload.get("sources"))
    supported = bool(claim) and any(claim in source.lower() for source in sources)
    return _done({"supported": supported, "searched": False, "official_source_fetched": False})


def clickbait_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    title = str(payload.get("title") or "").lower()
    flagged = "!!" in title or any(token in title for token in _CLICKBAIT)
    return _done({"flagged": flagged, "visibility_reduced": False})


def scam_bot_spotter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    messages = _strings(payload.get("messages"))
    counts: dict[str, int] = {}
    for message in messages:
        counts[message] = counts.get(message, 0) + 1
    repeated = [message for message, count in counts.items() if count >= 3]
    return _done({"repeated": repeated, "flagged": bool(repeated), "accounts_banned": False})


def deepfake_flagger(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    blinks = payload.get("blink_rate")
    flagged = _number(blinks) and float(blinks) == 0
    return _done({"flagged": flagged, "image_analyzed": False})


def copyright_sentinel(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    title = str(payload.get("title") or "")
    registry = set(_strings(payload.get("registry")))
    return _done({"matched": title in registry and bool(title), "blocked": False})


def contextual_warner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    topic = str(payload.get("topic") or "")
    known = topic in {"sante", "science", "histoire"}
    return _done({"label": topic if known else "", "warned": known, "published": False})


def report_aggregator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[str, int] = {}
    for reason in _strings(payload.get("reports")):
        counts[reason] = counts.get(reason, 0) + 1
    return _done({"counts": counts, "action_taken": False})


def auto_ban_trigger(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "BLOCKED", {"banned": False, "accounts_changed": False}


def premium_theme(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    theme = str(payload.get("theme") or "")
    return _done({"theme": theme if theme == "bleu_sombre" else "", "accepted": theme == "bleu_sombre", "rendered": False})


def bubble_corner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    position = str(payload.get("position") or "")
    radius = {"first": 16, "middle": 8, "last": 16}.get(position)
    return _done({"radius": radius, "accepted": radius is not None, "rendered": False})


def emotion_color(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    tone = str(payload.get("tone") or "").lower()
    color = "#c62828" if tone in {"urgent", "colere"} else "#1a237e" if tone else ""
    return _done({"color": color, "image_written": False})


def elastic_spring(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    distance = payload.get("distance")
    stiffness = payload.get("stiffness")
    if not _number(distance) or not _number(stiffness):
        return _done({"offset": None, "rendered": False})
    return _done({"offset": float(distance) * float(stiffness), "rendered": False})


def tail_remover(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    successive = bool(payload.get("successive"))
    return _done({"tail": not successive, "rendered": False})


def gradient_text(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    colors = _strings(payload.get("colors"))
    return _done({"colors": colors[:2], "accepted": len(colors) >= 2, "painted": False})


def micro_interaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    pressed = bool(payload.get("pressed"))
    return _done({"state": "pressed" if pressed else "idle", "rendered": False})


def contrast_adjuster(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    luminance = payload.get("luminance")
    if not _number(luminance):
        return _done({"text_color": "", "painted": False})
    return _done({"text_color": "#000000" if float(luminance) > 0.5 else "#ffffff", "painted": False})


def typing_animator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    typing = bool(payload.get("typing"))
    return _done({"frames": 3 if typing else 0, "rendered": False})


def layout_sizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    width = payload.get("width")
    columns = width if _whole(width) and int(width) > 0 else 1
    lines = max(1, (len(text) + columns - 1) // columns) if text else 0
    return _done({"lines": lines, "rendered": False})


def grammar_structurer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    cleaned = " ".join(text.split())
    return _done({"text": cleaned, "rewritten": cleaned != text, "model_used": False})


def next_word_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _done({"words": _strings(payload.get("candidates"))[:3], "model_used": False})


def punctuation_auto_placer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").strip()
    if not text:
        return _done({"text": "", "changed": False, "model_used": False})
    changed = text[-1] not in ".?!"
    return _done({"text": text + "." if changed else text, "changed": changed, "model_used": False})


def contextual_synonym_finder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    suggestions = []
    for source, target in glossary.items():
        if isinstance(source, str) and source and isinstance(target, str) and source in text:
            suggestions.append({"from": source, "to": target})
    return _done({"suggestions": suggestions, "model_used": False})


def tone_variants(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    variants = {tone: f"{prefix}{text}".strip() for tone, prefix in _TONES.items()}
    return _done({"variants": variants, "rewritten": False})


def ultra_compression(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    size = payload.get("size_kb")
    if not _number(size) or float(size) < 0:
        return _done({"size_kb": None, "audio_written": False})
    return _done({"size_kb": float(size) / 2, "audio_written": False})


def noise_canceler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = visual_artefact_filter(payload)
    body["audio_written"] = False
    body.pop("frames_rendered", None)
    return status, body


def instant_transcriptor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    transcript = payload.get("transcript")
    if not isinstance(transcript, str) or not transcript.strip():
        return _done({"transcript_produced": False})
    return _done({"text": transcript.strip(), "transcript_produced": True})


def dead_air_clipper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = _numbers(payload.get("samples"))
    start = 0
    end = len(samples)
    while start < end and samples[start] == 0:
        start += 1
    while end > start and samples[end - 1] == 0:
        end -= 1
    return _done({"kept": samples[start:end], "audio_written": False})


def waveform_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = _numbers(payload.get("samples"))
    if not samples:
        return _done({"min": None, "max": None, "image_written": False})
    return _done({"min": min(samples), "max": max(samples), "image_written": False})


def playback_speed(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rate = payload.get("rate")
    accepted = _number(rate) and float(rate) in {1.5, 2.0}
    return _done({"rate": float(rate) if accepted else None, "accepted": accepted, "audio_processed": False})


def voice_identity_matcher(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = payload.get("left")
    right = payload.get("right")
    if not _number(left) or not _number(right):
        return _done({"matched": False, "samples_retained": False})
    return _done({"matched": abs(float(left) - float(right)) <= 5, "samples_retained": False})


def audio_chunk_packetizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    chunks = payload.get("chunks") if isinstance(payload.get("chunks"), list) else []
    return _done({"packets": len(chunks), "packets_written": False})


def pitch_leveler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = _numbers(payload.get("samples"))
    leveled = [max(-1.0, min(1.0, item)) for item in samples]
    return _done({"samples": leveled, "audio_written": False})


def vocal_tag_extractor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    hours = _HOURS.findall(text)
    return _done({"hours": hours, "extracted": bool(hours)})


def calendar_linker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    slots = _strings(payload.get("slots"))
    return _done({"slots": slots, "linked": False})


def information_retriever(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    key = str(payload.get("key") or "")
    facts = payload.get("facts") if isinstance(payload.get("facts"), dict) else {}
    value = facts.get(key) if isinstance(facts.get(key), str) else ""
    return _done({"value": value, "found": bool(value), "searched": False})


def handshake_synchronizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    message_id = str(payload.get("message_id") or "")
    return _done({"message_id": message_id, "accepted": bool(message_id), "connected": False})


def media_compression_sync(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    size = payload.get("size_kb")
    if not _number(size) or float(size) < 0:
        return _done({"size_kb": None, "compressed": False})
    return _done({"size_kb": float(size) / 2, "compressed": False})


def websocket_maintainer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    state = str(payload.get("state") or "")
    return _done({"state": state if state in {"open", "closed"} else "", "connected": False})


def cryptographic_verifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = payload.get("signature")
    right = payload.get("expected")
    return _done({"equal": isinstance(left, str) and left != "" and left == right, "verified": False, "signature_checked": False})
