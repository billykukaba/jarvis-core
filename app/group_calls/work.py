"""Local call jobs. No audio is written, no screen is captured, no word is invented."""

from __future__ import annotations

import ast
from typing import Any

_ROOMS = {"small": 20.0, "medium": 40.0, "large": 80.0}
_PLACES = {"bureau", "plage", "lounge"}
_SHAPES = {"carre": "rectangle", "rond": "cercle", "triangle": "triangle"}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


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


def hrtf_convolution_core(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    azimuth = payload.get("azimuth")
    if not _number(azimuth):
        return _done({"left": None, "right": None, "audio_written": False})
    side = max(-1.0, min(1.0, float(azimuth) / 90))
    return _done({"left": (1 - side) / 2, "right": (1 + side) / 2, "audio_written": False})


def virtual_room_acoustic(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    size = str(payload.get("size") or "")
    return _done({"reverb_ms": _ROOMS.get(size), "accepted": size in _ROOMS, "audio_written": False})


def headphone_tracker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    yaw = payload.get("yaw")
    if not _number(yaw):
        return _done({"side": "", "tracked": False, "samples_taken": False})
    value = float(yaw)
    side = "left" if value < -10 else "right" if value > 10 else "center"
    return _done({"side": side, "tracked": False, "samples_taken": False})


def multi_channel_mixer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    levels = _numbers(payload.get("levels"))
    total = sum(levels)
    return _done({"level": min(total, 1.0), "clipped": total > 1, "audio_written": False})


def crosstalk_canceler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = payload.get("left")
    right = payload.get("right")
    if not _number(left) or not _number(right):
        return _done({"leak": None, "audio_written": False})
    return _done({"leak": abs(float(left) - float(right)), "audio_written": False})


def doppler_effect_simulator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    speed = payload.get("speed")
    if not _number(speed):
        return _done({"shift": None, "audio_written": False})
    return _done({"shift": float(speed) * 0.01, "audio_written": False})


def spatial_audio_compressor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = _numbers(payload.get("samples"))
    limited = [max(-1.0, min(1.0, item)) for item in samples]
    return _done({"samples": limited, "audio_written": False})


def background_cutter_pro(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    subject = str(payload.get("subject") or "")
    return _done({"subject": subject, "kept": bool(subject), "image_written": False})


def virtual_table_arranger(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = _strings(payload.get("names"))
    return _done({"seats": len(names), "rendered": False})


def perspective_warper(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    angle = payload.get("angle")
    accepted = _number(angle) and -45 <= float(angle) <= 45
    return _done({"angle": float(angle) if accepted else None, "accepted": accepted, "rendered": False})


def global_ambient_lighter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    skin = payload.get("skin")
    room = payload.get("room")
    if not _number(skin) or not _number(room):
        return _done({"difference": None, "rendered": False})
    return _done({"difference": round(abs(float(skin) - float(room)), 6), "rendered": False})


def virtual_camera_pan(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    degrees = payload.get("degrees")
    accepted = _number(degrees) and 0 <= float(degrees) <= 360
    return _done({"degrees": float(degrees) if accepted else None, "accepted": accepted, "rendered": False})


def glitch_cover_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    score = payload.get("edge_score")
    needed = _number(score) and float(score) > 0.5
    return _done({"needed": needed, "covered": False})


def background_pre_loader(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    style = str(payload.get("style") or "")
    return _done({"style": style if style in _PLACES else "", "accepted": style in _PLACES, "bytes_fetched": False})


def multi_view_renderer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    viewer = str(payload.get("viewer") or "")
    names = _strings(payload.get("names"))
    view = [name for name in names if name != viewer]
    return _done({"view": view, "frames_rendered": False})


def vector_canvas_core(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    strokes = payload.get("strokes") if isinstance(payload.get("strokes"), list) else []
    return _done({"count": len(strokes), "vector_written": False})


def smart_shape_recognizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    sketch = str(payload.get("sketch") or "").lower()
    shape = _SHAPES.get(sketch, "")
    return _done({"shape": shape, "recognized": bool(shape), "image_read": False})


def live_code_streamer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    source = payload.get("source")
    if not isinstance(source, str) or len(source) > 4000:
        return "BLOCKED", {"executed": False, "streamed": False}
    try:
        ast.parse(source)
    except SyntaxError:
        return _done({"valid": False, "executed": False, "streamed": False})
    return _done({"valid": True, "executed": False, "streamed": False})


def delta_render_compressor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    changed = _strings(payload.get("changed"))
    return _done({"count": len(changed), "compressed": False, "rendered": False, "bytes_sent": False})


def voice_diarization_core(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    turns = []
    for line in str(payload.get("text") or "").splitlines():
        if ":" not in line:
            continue
        speaker, said = line.split(":", 1)
        if speaker.strip() and said.strip():
            turns.append({"speaker": speaker.strip(), "text": said.strip()})
    return _done({"turns": turns, "audio_read": False, "speakers_detected": bool(turns)})


def secure_note_encrypter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    return _done({"length": len(text), "encrypted": False, "ciphertext": None})


def ai_frame_synthesizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    gap = payload.get("gap_ms")
    needed = _number(gap) and float(gap) > 0
    return _done({"needed": needed, "frames_rendered": False, "invented": False})


def missing_word_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    return _done({"gaps": text.count("..."), "suggestion": text.replace("...", "[inaudible]"), "words_invented": False})


def freeze_cover_up(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    frozen = bool(payload.get("frozen"))
    return _done({"plan": "hold_last" if frozen else "", "covered": False, "frames_rendered": False})
