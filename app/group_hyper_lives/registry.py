"""Five hyper-live super-agents and their fifty specialist slots.

A slot may count or arrange values the caller already supplied. It does not
open a stream, cut a camera, render a room, or send a broadcast.
"""

from __future__ import annotations

from typing import Any, Callable

from app.group_hyper_lives import work
from app.personal_assistant.assistant import session_link

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _blocked(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "BLOCKED", {"connected": False, **flags}

    return handle


def _layout(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    participants = [item for item in payload.get("participants") or [] if isinstance(item, str) and item.strip()]
    if participants:
        count = len(participants)
        columns = 1 if count <= 1 else 2 if count <= 4 else 3
        rows = (count + columns - 1) // columns
        return "COMPLETED", {"rows": rows, "columns": columns, "cells": rows * columns, "computed": True, "rendered": False}
    rows = payload.get("rows")
    columns = payload.get("columns")
    if not _whole(rows) or not _whole(columns) or rows == 0 or columns == 0 or rows * columns > 64:
        return "COMPLETED", {"computed": False, "rendered": False}
    return "COMPLETED", {"cells": rows * columns, "computed": True, "rendered": False}


def _ping(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    delays = [float(item) for item in payload.get("delays_ms") or [] if _number(item) and float(item) >= 0]
    if len(delays) >= 2:
        slowest = max(delays)
        return "COMPLETED", {
            "slowest_ms": slowest,
            "hold_ms": [slowest - item for item in delays],
            "computed": True,
            "measured": False,
        }
    milliseconds = payload.get("milliseconds")
    if not _number(milliseconds) or float(milliseconds) < 0:
        return "COMPLETED", {"computed": False, "measured": False}
    return "COMPLETED", {"delay_ms": float(milliseconds), "computed": True, "measured": False}


def _balance(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    areas: list[tuple[int, int, int]] = []
    for item in payload.get("resolutions") or []:
        if not isinstance(item, dict) or not _whole(item.get("width")) or not _whole(item.get("height")):
            continue
        width = int(item["width"])
        height = int(item["height"])
        if width and height:
            areas.append((width * height, width, height))
    if not areas:
        return "COMPLETED", {"balanced": False, "transcoded": False}
    _area, width, height = min(areas)
    return "COMPLETED", {"width": width, "height": height, "balanced": True, "transcoded": False}


def _hype(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    scores = [float(item) for item in payload.get("scores") or [] if _number(item)]
    total = sum(scores)
    peak = total >= 5
    return "COMPLETED", {"total": total, "effect": "pulse" if peak else "", "animation_played": False, "sensed": False}


def _lower_third(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    name = str(payload.get("name") or payload.get("text") or "")
    return "COMPLETED", {"text": name, "profile": str(payload.get("profile") or ""), "rendered": False}


def _pip(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"slot": str(payload.get("slot") or ""), "rendered": False}


def _overlays(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    labels = [item.strip() for item in payload.get("labels") or [] if isinstance(item, str) and item.strip()]
    videos = [item.strip() for item in payload.get("videos") or [] if isinstance(item, str) and item.strip()]
    graphics = [item.strip() for item in payload.get("graphics") or [] if isinstance(item, str) and item.strip()]
    return "COMPLETED", {"labels": labels, "videos": videos, "graphics": graphics, "video_compiled": False}


def _merge(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    messages = [item.strip() for item in payload.get("messages") or [] if isinstance(item, str) and item.strip()]
    return "COMPLETED", {"messages": messages, "fetched": False, "sent": False}


def _dedupe(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    comments = payload.get("comments") if isinstance(payload.get("comments"), list) else []
    seen: set[str] = set()
    unique: list[str] = []
    for item in comments:
        if isinstance(item, str) and item not in seen:
            seen.add(item)
            unique.append(item)
    supplied = len([item for item in comments if isinstance(item, str)])
    removed = supplied - len(unique)
    return "COMPLETED", {"comments": unique, "removed": removed, "suspicious": removed > 0}


def _highlight(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    keywords = [item.lower() for item in payload.get("keywords") or [] if isinstance(item, str) and item.strip()]
    matched = [
        item
        for item in payload.get("comments") or []
        if isinstance(item, str) and any(keyword in item.lower() for keyword in keywords)
    ]
    return "COMPLETED", {"matches": matched, "model_used": False}


def _poll(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    counts: dict[str, int] = {}
    for vote in payload.get("votes") or []:
        if isinstance(vote, str) and vote.strip():
            counts[vote] = counts.get(vote, 0) + 1
    return "COMPLETED", {"counts": counts, "live_connection": False}


def _throttle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    count = payload.get("count")
    limit = payload.get("limit")
    if not _whole(count) or not _whole(limit):
        return "COMPLETED", {"computed": False, "dropped": False}
    return "COMPLETED", {"over_limit": count > limit, "computed": True, "dropped": False}


def _threads(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {}
    questions: list[str] = []
    discussion: list[str] = []
    for item in payload.get("messages") or []:
        if not isinstance(item, dict):
            continue
        thread = item.get("thread")
        text = item.get("text")
        if not isinstance(text, str):
            continue
        if isinstance(thread, str):
            groups.setdefault(thread, []).append(text)
        if thread == "question" or "?" in text:
            questions.append(text)
        else:
            discussion.append(text)
    return "COMPLETED", {"threads": groups, "questions": questions, "discussion": discussion, "fetched": False}


def _coordinates(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    point = {axis: payload.get(axis) for axis in ("x", "y", "z")}
    if not all(_number(value) for value in point.values()):
        return "COMPLETED", {"synced": False}
    return "COMPLETED", {"point": {axis: float(value) for axis, value in point.items()}, "synced": False}


def _bitrate(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    bitrate = payload.get("bitrate")
    if not _whole(bitrate) or bitrate == 0:
        return "COMPLETED", {"shifted": False}
    suggested = int(bitrate) // 2 if payload.get("network") == "faible" else int(bitrate)
    return "COMPLETED", {"bitrate": int(bitrate), "suggested": suggested, "shifted": False}


def _loss(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    received = payload.get("packets_received")
    expected = payload.get("packets_expected")
    if not _whole(received) or not _whole(expected):
        return "COMPLETED", {"computed": False, "concealed": False, "packets_captured": False}
    report = session_link(packets_received=received, packets_expected=expected)
    missing = report["missing_packets"]
    return "COMPLETED", {
        "missing_packets": missing,
        "plan": "hold_last" if missing else "",
        "computed": True,
        "concealed": False,
        "packets_captured": False,
    }


def _keyframe(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    interval = payload.get("interval")
    if not _whole(interval) or not 1 <= interval <= 300:
        return "COMPLETED", {"applied": False}
    return "COMPLETED", {"interval": interval, "applied": False}


def _host(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    successor = str(payload.get("successor") or "").strip()
    ready = payload.get("disconnected") is True and bool(successor)
    return "COMPLETED", {"successor": successor if ready else "", "ready": ready, "switched": False}


def _broadcast(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    viewers = [item.strip() for item in payload.get("viewers") or [] if isinstance(item, str) and item.strip()]
    return "COMPLETED", {"viewers": viewers, "targets": len(viewers), "sent": False, "distributed": False}


def _ads(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    rule = str(payload.get("rule") or "")
    position = payload.get("position_s")
    allowed = rule in {"preroll", "midroll"} and _number(position) and float(position) >= 0
    return "COMPLETED", {"cue_s": float(position) if allowed else None, "injected": False}


def _moderator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    decision = str(payload.get("decision") or "")
    streams = [item.strip() for item in payload.get("streams") or [] if isinstance(item, str) and item.strip()]
    accepted = decision in {"masquer", "avertir"} and bool(streams)
    return "COMPLETED", {
        "streams": streams if accepted else [],
        "accepted": accepted,
        "executed": False,
        "accounts_changed": False,
    }


def _udp(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    accepted = str(payload.get("transport") or "") == "udp"
    return "COMPLETED", {"accepted": accepted, "routed": False, "socket_opened": False}


def _edge(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    regions = [item.strip() for item in payload.get("regions") or [] if isinstance(item, str) and item.strip()]
    return "COMPLETED", {"region": regions[0] if regions else "", "routed": False, "cached": False}


def _thermal(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    celsius = payload.get("celsius")
    if not _number(celsius):
        return "COMPLETED", {"computed": False, "sensor_read": False, "hardware_changed": False}
    hot = float(celsius) >= 80
    return "COMPLETED", {
        "hot": hot,
        "load_percent": 50 if hot else 100,
        "computed": True,
        "sensor_read": False,
        "hardware_changed": False,
    }


_HANDLERS: dict[str, Handler] = {
    "dynamic_layout_matrix": _layout,
    "ping_compensator": _ping,
    "resolution_balancer": _balance,
    "hype_metric_sensor": _hype,
    "lower_third_painter": _lower_third,
    "picture_in_picture_router": _pip,
    "directorial_overlay_compiler": _overlays,
    "chat_merger_core": _merge,
    "comment_deduplicator": _dedupe,
    "highlight_comment_spotter": _highlight,
    "real_time_live_pollster": _poll,
    "chat_speed_throttle": _throttle,
    "qa_thread_organizer": _threads,
    "object_coordinate_syncer": _coordinates,
    "adaptive_bitrate_shifter": _bitrate,
    "packet_loss_concealer": _loss,
    "keyframe_interval_tuner": _keyframe,
    "thermal_throttle_guard": _thermal,
    "host_switch_controller": _host,
    "multi_target_broadcaster": _broadcast,
    "ad_break_injector": _ads,
    "moderator_command_router": _moderator,
    "udp_fast_route": _udp,
    "global_edge_cache_router": _edge,
    "audio_clock_syncer": work.audio_clock_syncer,
    "multi_stream_stitcher": work.multi_stream_stitcher,
    "background_audio_leveler": work.background_audio_leveler,
    "seamless_joiner": work.seamless_joiner,
    "video_bitrate_squeezer": work.video_bitrate_squeezer,
    "speaker_focus_tracker": work.speaker_focus_tracker,
    "gaze_action_analyzer": work.gaze_action_analyzer,
    "automated_camera_cutter": work.automated_camera_cutter,
    "live_replay_clipper": work.live_replay_clipper,
    "lighting_balance_inspector": work.lighting_balance_inspector,
    "gift_animation_trigger": work.gift_animation_trigger,
    "audience_voice_connector": work.audience_voice_connector,
    "interaction_sentiment_mapper": work.interaction_sentiment_mapper,
    "shared_room_visualizer": work.shared_room_visualizer,
    "chroma_key_virtual": work.chroma_key_virtual,
    "spatial_shadow_generator": work.spatial_shadow_generator,
    "interactive_ar_banner": work.interactive_ar_banner,
    "hand_gesture_interactor": work.hand_gesture_interactor,
    "depth_map_alignment": work.depth_map_alignment,
    "avatar_transformation_engine": work.avatar_transformation_engine,
    "physics_sync_matrix": work.physics_sync_matrix,
    "spatial_texture_downscaler": work.spatial_texture_downscaler,
    "codec_h266_speedmaster": work.codec_h266_speedmaster,
    "intra_frame_optimizer": work.intra_frame_optimizer,
    "dynamic_quantizer": work.dynamic_quantizer,
    "hardware_acceleration_link": work.hardware_acceleration_link,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "fusion_multi_flux",
        "Fusion multi-flux",
        (
            "audio_clock_syncer",
            "multi_stream_stitcher",
            "dynamic_layout_matrix",
            "ping_compensator",
            "resolution_balancer",
            "host_switch_controller",
            "background_audio_leveler",
            "seamless_joiner",
            "video_bitrate_squeezer",
            "multi_target_broadcaster",
        ),
    ),
    (
        "virtual_director",
        "Réalisateur virtuel",
        (
            "speaker_focus_tracker",
            "gaze_action_analyzer",
            "automated_camera_cutter",
            "hype_metric_sensor",
            "lower_third_painter",
            "live_replay_clipper",
            "lighting_balance_inspector",
            "ad_break_injector",
            "picture_in_picture_router",
            "directorial_overlay_compiler",
        ),
    ),
    (
        "multilateral_interaction",
        "Interaction multilatérale",
        (
            "chat_merger_core",
            "comment_deduplicator",
            "highlight_comment_spotter",
            "gift_animation_trigger",
            "real_time_live_pollster",
            "audience_voice_connector",
            "chat_speed_throttle",
            "moderator_command_router",
            "interaction_sentiment_mapper",
            "qa_thread_organizer",
        ),
    ),
    (
        "spatial_overlay",
        "Incrustation spatialisée",
        (
            "shared_room_visualizer",
            "object_coordinate_syncer",
            "chroma_key_virtual",
            "spatial_shadow_generator",
            "interactive_ar_banner",
            "hand_gesture_interactor",
            "depth_map_alignment",
            "avatar_transformation_engine",
            "physics_sync_matrix",
            "spatial_texture_downscaler",
        ),
    ),
    (
        "ultra_low_latency",
        "Compresseur ultra-faible latence",
        (
            "codec_h266_speedmaster",
            "intra_frame_optimizer",
            "dynamic_quantizer",
            "hardware_acceleration_link",
            "adaptive_bitrate_shifter",
            "packet_loss_concealer",
            "udp_fast_route",
            "keyframe_interval_tuner",
            "thermal_throttle_guard",
            "global_edge_cache_router",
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
