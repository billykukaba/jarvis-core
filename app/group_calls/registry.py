"""Five call super-agents and their fifty specialist slots.

A slot may arrange text or numbers the caller already supplied. It does not
spatialize audio, capture a screen, invent missing words, or encrypt a note.
"""

from __future__ import annotations

import math
import re
from typing import Any, Callable

from app.group_calls import work
from app.personal_assistant.assistant import session_link, summarize_messages

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _blocked(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "BLOCKED", {"connected": False, **flags}

    return handle


def _distance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    axes = [payload.get(axis) for axis in ("x", "y")]
    if not all(_number(value) for value in axes):
        return "COMPLETED", {"computed": False, "audio_processed": False}
    distance = math.hypot(float(axes[0]), float(axes[1]))
    return "COMPLETED", {
        "distance": distance,
        "pan": float(axes[0]) / distance if distance else 0.0,
        "volume": round(1 / (1 + distance), 6) if distance else 1.0,
        "computed": True,
        "audio_processed": False,
    }


def _proximity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    distance = payload.get("distance")
    if not _number(distance) or float(distance) < 0:
        return "COMPLETED", {"computed": False, "boost_applied": False}
    threshold = payload.get("threshold")
    limit = float(threshold) if _number(threshold) and float(threshold) >= 0 else 2.0
    near = float(distance) < limit
    return "COMPLETED", {"near": near, "gain": 1.5 if near else 1.0, "computed": True, "boost_applied": False}


def _latency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    video = payload.get("video_ms")
    audio = payload.get("audio_ms")
    if _number(video) and _number(audio):
        offset = float(video) - float(audio)
        return "COMPLETED", {
            "offset_ms": offset,
            "delay_ms": abs(offset),
            "computed": True,
            "aligned": False,
            "measured": False,
        }
    milliseconds = payload.get("milliseconds")
    if not _number(milliseconds) or float(milliseconds) < 0:
        return "COMPLETED", {"computed": False, "aligned": False, "measured": False}
    return "COMPLETED", {
        "delay_ms": float(milliseconds),
        "computed": True,
        "aligned": False,
        "measured": False,
    }


def _seats(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    names = _strings(payload.get("names"))
    seats = _strings(payload.get("seats"))
    pairs = [{"seat": seat, "name": name} for seat, name in zip(seats, names)]
    return "COMPLETED", {
        "pairs": pairs,
        "unassigned": names[len(seats) :],
        "assigned_live": False,
    }


def _scale(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    scale = payload.get("scale")
    if not _number(scale) or not 0 < float(scale) <= 4:
        return "COMPLETED", {"accepted": False, "applied": False}
    return "COMPLETED", {"scale": float(scale), "accepted": True, "applied": False}


def _cursors(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    points: list[dict[str, float | str]] = []
    for item in _rows(payload.get("cursors")):
        if isinstance(item.get("id"), str) and _number(item.get("x")) and _number(item.get("y")):
            points.append({"id": item["id"], "x": float(item["x"]), "y": float(item["y"])})
    return "COMPLETED", {"points": points, "tracked_live": False}


def _arbitrate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = payload.get("left")
    right = payload.get("right")
    if left == right:
        return "COMPLETED", {"chosen": left, "merged": False, "unchanged": True, "written": False}
    rule = str(payload.get("rule") or "")
    if rule == "local":
        return "COMPLETED", {"chosen": left, "merged": False, "written": False}
    if rule == "remote":
        return "COMPLETED", {"chosen": right, "merged": False, "written": False}
    return "BLOCKED", {"merged": False, "written": False, "reason": "values_differ"}


def _layers(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    local = set(_strings(payload.get("local_layers")))
    remote = set(_strings(payload.get("remote_layers")))
    return "COMPLETED", {
        "only_local": sorted(local - remote),
        "only_remote": sorted(remote - local),
        "bytes_sent": False,
    }


def _annotation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "COMPLETED", {"text": "", "stored": False}
    return "COMPLETED", {"text": str(payload.get("text") or ""), "stored": False}


def _keywords(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    lowered = text.lower()
    present = [item for item in _strings(payload.get("keywords")) if item.lower() in lowered]
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text)
    hours = re.findall(r"\b\d{1,2}h\d{0,2}\b", lowered)
    return "COMPLETED", {"present": present, "dates": dates, "hours": hours, "model_used": False}


def _decisions(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    found = _strings(payload.get("decisions"))
    text = str(payload.get("text") or "").lower()
    for token in ("accord", "decide", "décidé", "valide"):
        if token in text and token not in found:
            found.append(token)
    return "COMPLETED", {"decisions": found, "stored_external": False}


def _actions(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items: list[str] = []
    tasks: list[dict[str, str]] = []
    for line in str(payload.get("text") or "").splitlines():
        cleaned = line.strip()
        if not (cleaned.lower().startswith("action:") or cleaned.startswith("- ")):
            continue
        items.append(cleaned)
        body = cleaned.split(":", 1)[1].strip() if cleaned.lower().startswith("action:") else cleaned[2:].strip()
        parts = [part.strip() for part in body.split("|")]
        tasks.append({"title": parts[0], "owner": parts[1] if len(parts) > 1 else "", "due": parts[2] if len(parts) > 2 else ""})
    return "COMPLETED", {"items": items, "tasks": tasks, "exported": False}


def _captions(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"captions": str(payload.get("text") or "").strip(), "burned_in": False, "live": False}


def _topics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = payload.get("text")
    if not isinstance(text, str):
        return "COMPLETED", {"segments": [], "topics_inferred": False}
    segments = [part.strip() for part in text.split("\n\n") if part.strip()]
    return "COMPLETED", {"segments": segments, "topics_inferred": False}


def _summary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    lines = payload.get("lines") if isinstance(payload.get("lines"), list) else []
    body = summarize_messages([str(item) for item in lines])
    body["exported"] = False
    return "COMPLETED", body


def _tone(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or payload.get("tone") or "").lower()
    if any(token in text for token in ("bravo", "accord", "merci")):
        label = "engage"
    elif any(token in text for token in ("desaccord", "tendu", "non")):
        label = "reserve"
    elif text:
        label = "neutre"
    else:
        return "COMPLETED", {"tone": "", "analyzed": False, "model_used": False}
    return "COMPLETED", {"tone": label, "analyzed": True, "model_used": False}


def _jitter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    samples = [float(item) for item in payload.get("delays") or [] if _number(item)]
    if len(samples) < 2:
        return "COMPLETED", {"computed": False, "predicted": False, "measured_live": False}
    spread = max(samples) - min(samples)
    return "COMPLETED", {
        "spread_ms": spread,
        "unstable": spread > 20,
        "computed": True,
        "predicted": False,
        "measured_live": False,
    }


def _buffer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    depth = payload.get("depth")
    if not _whole(depth) or depth > 5000:
        return "COMPLETED", {"accepted": False, "applied": False}
    return "COMPLETED", {"depth": depth, "accepted": True, "applied": False}


def _step_down(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    width = payload.get("width")
    height = payload.get("height")
    if not _whole(width) or not _whole(height) or width < 2 or height < 2 or width % 2 or height % 2:
        return "COMPLETED", {"stepped": False, "transcoded": False}
    return "COMPLETED", {
        "width": width // 2,
        "height": height // 2,
        "stepped": True,
        "transcoded": False,
    }


def _capture(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    fps = payload.get("fps")
    accepted = isinstance(fps, int) and not isinstance(fps, bool) and fps in {30, 60}
    return "COMPLETED", {"fps": fps if accepted else None, "accepted": accepted, "captured": False, "frames_written": False}


def _gate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    user = str(payload.get("user") or "")
    editors = set(_strings(payload.get("editors")))
    viewers = set(_strings(payload.get("viewers")))
    can_edit = bool(user) and user in editors
    return "COMPLETED", {"can_view": can_edit or (bool(user) and user in viewers), "can_edit": can_edit, "granted": False}


def _export(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"exported": False, "sent": False}
    return "COMPLETED", {"tasks": _strings(payload.get("tasks")), "exported": False, "sent": False}


def _voice_first(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    bandwidth = payload.get("bandwidth_kbps")
    if not _whole(bandwidth):
        return "COMPLETED", {"priority": "", "routed": False}
    return "COMPLETED", {"priority": "voice" if int(bandwidth) < 500 else "balanced", "routed": False}


def _keyframe(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    needed = payload.get("corrupted") is True
    return "COMPLETED", {"needed": needed, "requested": False, "sent": False}


def _redundancy(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    copies = 2 if payload.get("essential") is True else 1
    return "COMPLETED", {"copies": copies, "injected": False, "bytes_sent": False}


def _heal(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    received = payload.get("packets_received")
    expected = payload.get("packets_expected")
    if not _whole(received) or not _whole(expected):
        return "COMPLETED", {"computed": False, "healed": False, "connected": False}
    report = session_link(packets_received=received, packets_expected=expected)
    return "COMPLETED", {
        "missing_packets": report["missing_packets"],
        "reconnect_after_ms": report["reconnect_after_ms"],
        "computed": True,
        "healed": False,
        "connected": False,
    }


_HANDLERS: dict[str, Handler] = {
    "pan_distance_calculator": _distance,
    "proximity_voice_booster": _proximity,
    "latency_core_aligner": _latency,
    "seat_assigner_switch": _seats,
    "scale_equalizer": _scale,
    "multi_cursor_tracker": _cursors,
    "conflict_arbitrator": _arbitrate,
    "document_layer_synchronizer": _layers,
    "annotation_permanent_saver": _annotation,
    "keyword_extractor": _keywords,
    "decision_tracker": _decisions,
    "action_item_formulator": _actions,
    "real_time_subtitle_injector": _captions,
    "topic_segmentation_matrix": _topics,
    "executive_summary_builder": _summary,
    "meeting_tone_analyzer": _tone,
    "network_jitter_predictor": _jitter,
    "buffer_depth_adapter": _buffer,
    "resolution_step_downer": _step_down,
    "connection_auto_healer": _heal,
    "permission_gatekeeper": _gate,
    "high_fps_screen_capture": _capture,
    "task_exporter_api": _export,
    "audio_priority_router": _voice_first,
    "keyframe_request_trigger": _keyframe,
    "packet_redundancy_injector": _redundancy,
    "hrtf_convolution_core": work.hrtf_convolution_core,
    "virtual_room_acoustic": work.virtual_room_acoustic,
    "headphone_tracker": work.headphone_tracker,
    "multi_channel_mixer": work.multi_channel_mixer,
    "crosstalk_canceler": work.crosstalk_canceler,
    "doppler_effect_simulator": work.doppler_effect_simulator,
    "spatial_audio_compressor": work.spatial_audio_compressor,
    "background_cutter_pro": work.background_cutter_pro,
    "virtual_table_arranger": work.virtual_table_arranger,
    "perspective_warper": work.perspective_warper,
    "global_ambient_lighter": work.global_ambient_lighter,
    "virtual_camera_pan": work.virtual_camera_pan,
    "glitch_cover_engine": work.glitch_cover_engine,
    "background_pre_loader": work.background_pre_loader,
    "multi_view_renderer": work.multi_view_renderer,
    "vector_canvas_core": work.vector_canvas_core,
    "smart_shape_recognizer": work.smart_shape_recognizer,
    "live_code_streamer": work.live_code_streamer,
    "delta_render_compressor": work.delta_render_compressor,
    "voice_diarization_core": work.voice_diarization_core,
    "secure_note_encrypter": work.secure_note_encrypter,
    "ai_frame_synthesizer": work.ai_frame_synthesizer,
    "missing_word_generator": work.missing_word_generator,
    "freeze_cover_up": work.freeze_cover_up,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "spatial_audio_3d",
        "Spatialisateur audio 3D",
        (
            "hrtf_convolution_core",
            "pan_distance_calculator",
            "virtual_room_acoustic",
            "headphone_tracker",
            "multi_channel_mixer",
            "crosstalk_canceler",
            "proximity_voice_booster",
            "doppler_effect_simulator",
            "spatial_audio_compressor",
            "latency_core_aligner",
        ),
    ),
    (
        "spatial_room",
        "Salle spatiale",
        (
            "background_cutter_pro",
            "virtual_table_arranger",
            "perspective_warper",
            "global_ambient_lighter",
            "virtual_camera_pan",
            "glitch_cover_engine",
            "seat_assigner_switch",
            "scale_equalizer",
            "background_pre_loader",
            "multi_view_renderer",
        ),
    ),
    (
        "augmented_share",
        "Partage interactif augmenté",
        (
            "vector_canvas_core",
            "multi_cursor_tracker",
            "conflict_arbitrator",
            "smart_shape_recognizer",
            "live_code_streamer",
            "document_layer_synchronizer",
            "high_fps_screen_capture",
            "permission_gatekeeper",
            "annotation_permanent_saver",
            "delta_render_compressor",
        ),
    ),
    (
        "intelligent_minutes",
        "Compte-rendu intelligent",
        (
            "voice_diarization_core",
            "keyword_extractor",
            "decision_tracker",
            "action_item_formulator",
            "real_time_subtitle_injector",
            "topic_segmentation_matrix",
            "executive_summary_builder",
            "task_exporter_api",
            "meeting_tone_analyzer",
            "secure_note_encrypter",
        ),
    ),
    (
        "video_gap_repair",
        "Réparateur vidéo anti-coupure",
        (
            "network_jitter_predictor",
            "ai_frame_synthesizer",
            "missing_word_generator",
            "freeze_cover_up",
            "audio_priority_router",
            "buffer_depth_adapter",
            "resolution_step_downer",
            "keyframe_request_trigger",
            "packet_redundancy_injector",
            "connection_auto_healer",
        ),
    ),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [
        {"super_id": super_id, "name": name, "agents": list(agents)}
        for super_id, name, agents in _SUPERS
    ]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(agents)
    return []


def run_agent(super_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id not in set(list_agents(super_id)):
        return {
            "super_id": super_id,
            "agent_id": agent_id,
            "status": "FAILED",
            "result": {"reason": "unknown_agent"},
            "external_execution": False,
        }
    status, result = _HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _rows(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
