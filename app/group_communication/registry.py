"""Pôle V. Five communication super-intelligences, each with ten roles.

Chat, live, spatial audio, collaboration, and meetings call the catalogs
already in OMNI. Nothing here opens a stream, captures a screen, writes
audio, or exports a task.
"""

from __future__ import annotations

from typing import Any, Callable

from app.group_calls.registry import run_agent as run_calls
from app.group_funet.registry import run_agent as run_funet
from app.group_hyper_lives.registry import run_agent as run_hyper
from app.group_personal import pole as personal_pole

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body.setdefault("sent", False)
    body.setdefault("audio_written", False)
    body.setdefault("frames_rendered", False)
    return "COMPLETED", body


def _call(runner: Callable[..., dict[str, Any]], super_id: str, agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = runner(super_id, agent_id, payload)
    body = dict(result["result"])
    if result["status"] != "COMPLETED":
        return result["status"], body
    return _done(body)


def _funet(super_id: str, agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _call(run_funet, super_id, agent_id, payload)


def _live(agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    for super_id in ("fusion_multi_flux", "virtual_director", "multilateral_interaction", "spatial_overlay", "ultra_low_latency"):
        result = run_hyper(super_id, agent_id, payload)
        if result["result"].get("reason") != "unknown_agent":
            return _call(run_hyper, super_id, agent_id, payload)
    return "FAILED", {"reason": "unknown_agent"}


def _room(agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    for super_id in ("spatial_audio_3d", "spatial_room", "augmented_share", "intelligent_minutes"):
        result = run_calls(super_id, agent_id, payload)
        if result["result"].get("reason") != "unknown_agent":
            return _call(run_calls, super_id, agent_id, payload)
    return "FAILED", {"reason": "unknown_agent"}


def message_intelligence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "message_reader", payload)


def chat_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "conversation_memory", payload)


def smart_reply(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "smart_reply_draft", payload)


def auto_response(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "authorized_auto_reply", payload)


def conversation_summary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "intent_summarizer", payload)


def conversation_search(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "information_retriever", payload)


def message_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "chat_translator", payload)


def voice_messages(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "chat_voice_helper", payload)


def media_intelligence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "media_helper", payload)


def chat_assistant(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("chat_secretary", "chat_assistant", payload)


def live_engine(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("audio_clock_syncer", payload)


def multi_stream(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("multi_stream_stitcher", payload)


def host_management(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("host_switch_controller", payload)


def stream_routing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("multi_target_broadcaster", payload)


def live_moderation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("moderator_command_router", payload)


def live_interaction(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("interaction_sentiment_mapper", payload)


def live_clips(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("live_replay_clipper", payload)


def live_analytics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("hype_metric_sensor", payload)


def live_translation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = message_translation(payload)
    if status == "COMPLETED":
        body["live_started"] = False
    return status, body


def live_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("packet_loss_concealer", payload)


def spatial_3d_audio(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("pan_distance_calculator", payload)


def hrtf(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("hrtf_convolution_core", payload)


def spatial_voice(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("multi_channel_mixer", payload)


def virtual_room(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("virtual_room_acoustic", payload)


def spatial_video(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("multi_view_renderer", payload)


def avatar_placement(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("virtual_table_arranger", payload)


def proximity_audio(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("proximity_voice_booster", payload)


def head_tracking(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("headphone_tracker", payload)


def shared_objects(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("object_coordinate_syncer", payload)


def spatial_synchronization(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _live("physics_sync_matrix", payload)


def shared_canvas(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("vector_canvas_core", payload)


def multi_cursor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("multi_cursor_tracker", payload)


def shared_documents(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("document_layer_synchronizer", payload)


def shared_code(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("live_code_streamer", payload)


def screen_sharing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("high_fps_screen_capture", payload)


def whiteboard(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("smart_shape_recognizer", payload)


def collaboration_permissions(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("permission_gatekeeper", payload)


def crdt(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("conflict_arbitrator", payload)


def collaboration_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = personal_pole.authorized_context_keeper(payload)
    return _done(dict(body)) if status == "COMPLETED" else (status, dict(body))


def session_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _funet("cloud_sync", "resume_sync", payload)


def voice_diarization(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("voice_diarization_core", payload)


def transcription(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    from app.group_personal import work

    status, body = work.speech_to_text(payload)
    return _done(dict(body)) if status == "COMPLETED" else (status, dict(body))


def meeting_summary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("executive_summary_builder", payload)


def meeting_decisions(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("decision_tracker", payload)


def action_items(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("action_item_formulator", payload)


def speaker_analytics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("meeting_tone_analyzer", payload)


def meeting_topics(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("topic_segmentation_matrix", payload)


def meeting_subtitles(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("real_time_subtitle_injector", payload)


def meeting_memory(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return chat_memory(payload)


def task_export(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _room("task_exporter_api", payload)


HANDLERS: dict[str, Handler] = {
    "com_message_intelligence": message_intelligence,
    "com_chat_memory": chat_memory,
    "com_smart_reply": smart_reply,
    "com_auto_response": auto_response,
    "com_conversation_summary": conversation_summary,
    "com_conversation_search": conversation_search,
    "com_message_translation": message_translation,
    "com_voice_messages": voice_messages,
    "com_media_intelligence": media_intelligence,
    "com_chat_assistant": chat_assistant,
    "com_live_engine": live_engine,
    "com_multi_stream": multi_stream,
    "com_host_management": host_management,
    "com_stream_routing": stream_routing,
    "com_live_moderation": live_moderation,
    "com_live_interaction": live_interaction,
    "com_live_clips": live_clips,
    "com_live_analytics": live_analytics,
    "com_live_translation": live_translation,
    "com_live_recovery": live_recovery,
    "com_3d_audio": spatial_3d_audio,
    "com_hrtf": hrtf,
    "com_spatial_voice": spatial_voice,
    "com_virtual_room": virtual_room,
    "com_spatial_video": spatial_video,
    "com_avatar_placement": avatar_placement,
    "com_proximity_audio": proximity_audio,
    "com_head_tracking": head_tracking,
    "com_shared_objects": shared_objects,
    "com_spatial_sync": spatial_synchronization,
    "com_shared_canvas": shared_canvas,
    "com_multi_cursor": multi_cursor,
    "com_shared_documents": shared_documents,
    "com_shared_code": shared_code,
    "com_screen_sharing": screen_sharing,
    "com_whiteboard": whiteboard,
    "com_permissions": collaboration_permissions,
    "com_crdt": crdt,
    "com_collaboration_memory": collaboration_memory,
    "com_session_recovery": session_recovery,
    "com_voice_diarization": voice_diarization,
    "com_transcription": transcription,
    "com_meeting_summary": meeting_summary,
    "com_meeting_decisions": meeting_decisions,
    "com_action_items": action_items,
    "com_speaker_analytics": speaker_analytics,
    "com_meeting_topics": meeting_topics,
    "com_meeting_subtitles": meeting_subtitles,
    "com_meeting_memory": meeting_memory,
    "com_task_export": task_export,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("com_chat", "OMNI Chat", tuple(list(HANDLERS)[0:10])),
    ("com_live", "OMNI Live", tuple(list(HANDLERS)[10:20])),
    ("com_spatial", "OMNI Spatial Communication", tuple(list(HANDLERS)[20:30])),
    ("com_collaboration", "OMNI Collaboration", tuple(list(HANDLERS)[30:40])),
    ("com_meeting", "OMNI Meeting", tuple(list(HANDLERS)[40:50])),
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
