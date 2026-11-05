"""FUNET super-agents. Each slot does its local job on supplied values.

Actions that would push, route peer to peer, or ban an account stay blocked.
No slot reads an image, writes media, or checks a live signature.
"""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.agents import GhostwriterAgent
from app.agent_ecosystem.runtime import AgentTask
from app.group_funet import pole, work
from app.personal_assistant.assistant import notification_priority, summarize_messages

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _blocked(flags: dict[str, Any]) -> Handler:
    def handle(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        del payload
        return "BLOCKED", {"connected": False, **flags}

    return handle


def _watch_time(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    durations = [item for item in payload.get("seconds") or [] if _number(item)]
    return "COMPLETED", {"seconds": sum(float(item) for item in durations), "collected": False}


def _scroll(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    distance = payload.get("distance")
    elapsed = payload.get("milliseconds")
    if not _number(distance) or not _number(elapsed) or float(elapsed) <= 0:
        return "COMPLETED", {"computed": False, "sensed": False}
    return "COMPLETED", {
        "velocity": float(distance) / (float(elapsed) / 1000),
        "computed": True,
        "sensed": False,
    }


def _category(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "").lower()
    if any(token in text for token in ("vidéo", "video")):
        kind = "video"
    elif any(token in text for token in ("photo", "image")):
        kind = "image"
    elif any(token in text for token in ("musique", "music", "audio")):
        kind = "audio"
    else:
        kind = "undetermined"
    return "COMPLETED", {"category": kind, "model_used": False}


def _diversity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    labels = [item for item in payload.get("categories") or [] if isinstance(item, str) and item]
    counts: dict[str, int] = {}
    for label in labels:
        counts[label] = counts.get(label, 0) + 1
    largest = max(counts.values()) if counts else 0
    dominated = bool(labels) and largest / len(labels) > 0.8
    return "COMPLETED", {"counts": counts, "dominated": dominated, "feed_rewritten": False}


def _resolution(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    width = payload.get("width")
    height = payload.get("height")
    if not _whole(width) or not _whole(height):
        return "COMPLETED", {"adapted": False, "transcoded": False}
    return "COMPLETED", {"width": width, "height": height, "transcoded": False}


def _fallback(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = [item for item in payload.get("items") or [] if isinstance(item, str)]
    return "COMPLETED", {"items": items, "personalized": False}


def _format(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    target = str(payload.get("format") or "").lower()
    if target not in {"png", "gif", "webp", "svg", "lottie"}:
        return "COMPLETED", {"accepted": False, "bytes_written": False}
    return "COMPLETED", {"format": target, "accepted": True, "bytes_written": False}


def _style(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"style": str(payload.get("style") or ""), "rendered": False}


def _colors(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    left = _hex(payload.get("left"))
    right = _hex(payload.get("right"))
    if left is None or right is None:
        return "COMPLETED", {"matched": False, "image_analyzed": False}
    return "COMPLETED", {"matched": left == right, "image_analyzed": False}


def _replace(payload: dict[str, Any], flag: str) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    glossary = payload.get("glossary") if isinstance(payload.get("glossary"), dict) else {}
    changed = False
    for source, target in glossary.items():
        if isinstance(source, str) and source and isinstance(target, str) and source in text:
            text = text.replace(source, target)
            changed = True
    return "COMPLETED", {"text": text, flag: changed, "model_used": False}


def _erase(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "")
    span = payload.get("span")
    if not isinstance(span, str) or not span or span not in text:
        return "COMPLETED", {"text": text, "erased": False}
    return "COMPLETED", {"text": text.replace(span, "", 1), "erased": True}


def _dictionary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    words = [item for item in payload.get("words") or [] if isinstance(item, str) and item.strip()]
    return "COMPLETED", {"words": words, "stored_external": False, "learned": False}


def _urgency(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    priority = notification_priority(str(payload.get("title") or ""), str(payload.get("message") or ""))
    return "COMPLETED", {"priority": priority, "sent": False}


def _intent_summary(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    messages = payload.get("messages") if isinstance(payload.get("messages"), list) else []
    body = summarize_messages([str(item) for item in messages])
    body["sent"] = False
    return "COMPLETED", body


def _reply(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    produced = GhostwriterAgent().handle(
        AgentTask(
            agent_id="omni_ghostwriter",
            objective=str(payload.get("text") or "Réponse."),
            context={"mode": "suggestion"},
        )
    )
    draft = produced["result"]["draft"]
    return "COMPLETED", {
        "draft": draft,
        "suggestions": [draft, f"Bien noté. {draft}".strip(), f"D'accord. {draft}".strip()],
        "sent": False,
    }


def _availability(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status = str(payload.get("status") or "")
    if status not in {"available", "busy", "away"}:
        return "COMPLETED", {"accepted": False, "sent": False}
    return "COMPLETED", {"status": status, "accepted": True, "sent": False}


def _reminder(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "text": str(payload.get("text") or ""),
        "when": payload.get("when"),
        "sent": False,
    }


def _sort_chat(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    groups: dict[str, list[str]] = {}
    for item in payload.get("messages") or []:
        if not isinstance(item, dict):
            continue
        author = item.get("author")
        text = item.get("text")
        if isinstance(author, str) and isinstance(text, str):
            groups.setdefault(author, []).append(text)
    name = str(payload.get("name") or "").strip()
    mentions = []
    if name:
        for texts in groups.values():
            mentions.extend(text for text in texts if name.lower() in text.lower())
    return "COMPLETED", {"groups": groups, "mentions": mentions, "fetched": False}


def _mute(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    priority = notification_priority(str(payload.get("title") or ""), str(payload.get("message") or ""))
    return "COMPLETED", {"suggest_mute": priority == "low", "os_changed": False}


def _delta(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    local = {item for item in payload.get("local_keys") or [] if isinstance(item, str)}
    remote = {item for item in payload.get("remote_keys") or [] if isinstance(item, str)}
    return "COMPLETED", {
        "only_local": sorted(local - remote),
        "only_remote": sorted(remote - local),
        "bytes_sent": False,
    }


def _conflict(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("left") != payload.get("right"):
        return "BLOCKED", {"merged": False, "reason": "values_differ"}
    return "COMPLETED", {"merged": False, "unchanged": True}


def _offline(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {"offline": bool(payload.get("offline")), "database_written": False}


def _queue(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = [item for item in payload.get("items") or [] if isinstance(item, str)]
    return "COMPLETED", {"order": items, "flushed": False}


def _evict(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    items = [item for item in payload.get("items") or [] if isinstance(item, str)]
    limit = payload.get("limit")
    if not _whole(limit):
        return "COMPLETED", {"candidates": [], "files_deleted": False}
    return "COMPLETED", {"candidates": items[limit:], "files_deleted": False}


_HANDLERS: dict[str, Handler] = {
    "watch_time_monitor": _watch_time,
    "scroll_velocity_calculator": _scroll,
    "content_categorizer": _category,
    "diversity_guard": _diversity,
    "resolution_adapter": _resolution,
    "cold_start_resolver": _fallback,
    "format_converter": _format,
    "text_styling_matrix": _style,
    "color_palette_matcher": _colors,
    "auto_corrector": lambda payload: _replace(payload, "corrected"),
    "abbreviation_expander": lambda payload: _replace(payload, "expanded"),
    "emoji_autocomplete": lambda payload: _replace(payload, "replaced"),
    "tone_adapter": work.tone_variants,
    "smart_eraser_handler": _erase,
    "custom_dictionary_weaver": _dictionary,
    "urgency_evaluator": _urgency,
    "intent_summarizer": _intent_summary,
    "smart_reply_draft": _reply,
    "availability_responder": _availability,
    "follow_up_reminder": _reminder,
    "group_chat_sorter": _sort_chat,
    "mute_suggestion_matrix": _mute,
    "delta_packer": _delta,
    "conflict_resolver": _conflict,
    "offline_database_guard": _offline,
    "queue_manager": _queue,
    "cache_eviction_controller": _evict,
    "depth_estimator": work.depth_estimator,
    "real_time_mesh_painter": work.mesh_painter,
    "skeletal_tracker": work.skeletal_tracker,
    "cinematic_blur_renderer": work.cinematic_blur,
    "vfx_particle_emitter": work.particle_emitter,
    "occlusion_handler": work.occlusion_handler,
    "lighting_engine_sync": work.lighting_sync,
    "stabilization_smoother": work.stabilization_smoother,
    "filter_blender": work.filter_blender,
    "gpu_pipeline_optimizer": work.gpu_optimizer,
    "pre_fetch_streamer": work.prefetch_streamer,
    "audio_match_indexer": work.audio_match_indexer,
    "trend_catalyst": work.trend_catalyst,
    "interaction_vectorizer": work.interaction_vectorizer,
    "face_caricaturer": work.face_caricaturer,
    "prompt_to_vector": work.prompt_to_vector,
    "animation_looper": work.animation_looper,
    "background_extractor": work.background_extractor,
    "emoji_palette_injector": work.emoji_palette_injector,
    "expression_extractor": work.expression_extractor,
    "sticker_share_optimizer": work.sticker_share_optimizer,
    "contour_vectorizer": work.contour_vectorizer,
    "cel_shading_applicator": work.cel_shading,
    "keyframe_interpolator": work.keyframe_interpolator,
    "cartoon_audio_synth": work.cartoon_audio_synth,
    "foley_sound_generator": work.foley_sound,
    "background_changer": work.background_changer,
    "lip_sync_realignment": work.lip_sync,
    "framerate_reducer_switch": work.framerate_switch,
    "visual_artefact_filter": work.visual_artefact_filter,
    "batch_video_renderer": work.batch_video_renderer,
    "text_toxicity_filter": work.text_toxicity_filter,
    "nudity_violence_scanner": work.nudity_violence_scanner,
    "fake_news_cross_referencer": work.fake_news_cross_referencer,
    "clickbait_evaluator": work.clickbait_evaluator,
    "scam_bot_spotter": work.scam_bot_spotter,
    "deepfake_flagger": work.deepfake_flagger,
    "copyright_sentinel": work.copyright_sentinel,
    "contextual_warner": work.contextual_warner,
    "report_aggregator": work.report_aggregator,
    "auto_ban_trigger": work.auto_ban_trigger,
    "premium_theme_applicator": work.premium_theme,
    "bubble_corner_adaptive": work.bubble_corner,
    "emotion_color_morpher": work.emotion_color,
    "elastic_spring_engine": work.elastic_spring,
    "tail_remover_switch": work.tail_remover,
    "gradient_text_painter": work.gradient_text,
    "micro_interaction_shifter": work.micro_interaction,
    "contrast_auto_adjuster": work.contrast_adjuster,
    "typing_bubble_animator": work.typing_animator,
    "layout_sizer": work.layout_sizer,
    "next_word_predictor": work.next_word_predictor,
    "punctuation_auto_placer": work.punctuation_auto_placer,
    "contextual_synonym_finder": work.contextual_synonym_finder,
    "grammar_structurer": work.grammar_structurer,
    "ultra_compression_audio": work.ultra_compression,
    "background_noise_canceler": work.noise_canceler,
    "instant_transcriptor": work.instant_transcriptor,
    "dead_air_clipper": work.dead_air_clipper,
    "waveform_generator": work.waveform_generator,
    "playback_speed_booster": work.playback_speed,
    "voice_identity_matcher": work.voice_identity_matcher,
    "audio_chunk_packetizer": work.audio_chunk_packetizer,
    "pitch_leveler": work.pitch_leveler,
    "vocal_tag_extractor": work.vocal_tag_extractor,
    "calendar_linker": work.calendar_linker,
    "information_retriever": work.information_retriever,
    "handshake_synchronizer": work.handshake_synchronizer,
    "media_compression_sync": work.media_compression_sync,
    "websocket_maintainer": work.websocket_maintainer,
    "cryptographic_verifier": work.cryptographic_verifier,
    "p2p_direct_router": _blocked({"routed": False}),
    "push_signal_sender": _blocked({"sent": False}),
}
_HANDLERS.update(pole.HANDLERS)

def _ten(owner_id: str, agents: tuple[str, ...]) -> tuple[str, ...]:
    slots = list(agents)
    number = 1
    while len(slots) < 10:
        candidate = f"{owner_id}_reserved_{number:02d}"
        number += 1
        if candidate not in slots:
            slots.append(candidate)
    return tuple(slots)


_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "camera_magic_3d",
        "Caméra magique 3D",
        (
            "scene_capture",
            "depth_estimator",
            "scene_segmenter",
            "subject_tracker",
            "ar_placer",
            "visual_effect",
            "stabilization_smoother",
            "lighting_engine_sync",
            "object_detector",
            "gpu_pipeline_optimizer",
        ),
    ),
    (
        "live_flux",
        "Flux live",
        (
            "video_recommender",
            "feed_ranker",
            "trend_catalyst",
            "diversity_guard",
            "anti_bubble",
            "feed_personalizer",
            "watch_time_monitor",
            "content_categorizer",
            "pre_fetch_streamer",
            "interest_shift",
        ),
    ),
    (
        "emoji_gif_creator",
        "Créateur d'émojis et GIF",
        (
            "emoji_generator",
            "emoji_3d",
            "facial_emoji",
            "emotional_emoji",
            "animation_looper",
            "voice_emoji",
            "personal_reaction",
            "context_reaction",
            "emoji_library",
            "emoji_export",
        ),
    ),
    (
        "cartoon_animation",
        "Animation cartoon",
        (
            "cartoon_look",
            "character_animator",
            "scene_animator",
            "keyframe_selector",
            "keyframe_interpolator",
            "cartoon_audio_synth",
            "foley_sound_generator",
            "lip_sync_realignment",
            "cartoon_render",
            "cartoon_export",
        ),
    ),
    (
        "moderation_fact_check",
        "Modération",
        (
            "text_toxicity_filter",
            "harassment_spotter",
            "hate_speech_detector",
            "violence_detector",
            "nudity_detector",
            "scam_detector",
            "deepfake_flagger",
            "fact_verifier",
            "bot_detector",
            "security_escalation",
        ),
    ),
    (
        "fluid_bubble_design",
        "Bulle fluide et design",
        (
            "bubble_corner_adaptive",
            "layout_sizer",
            "screen_fit",
            "elastic_spring_engine",
            "surface_opacity",
            "premium_theme_applicator",
            "contrast_auto_adjuster",
            "micro_interaction_shifter",
            "visual_consistency",
            "render_budget",
        ),
    ),
    (
        "predictive_writing",
        "Écriture prédictive",
        (
            "next_word_predictor",
            "auto_corrector",
            "grammar_structurer",
            "punctuation_auto_placer",
            "reformulator",
            "style_adapter",
            "tone_adjuster",
            "message_translator",
            "writing_vocabulary",
            "text_continuation",
        ),
    ),
    (
        "voice_bubble_core",
        "Voice Bubble",
        (
            "audio_capture",
            "speech_detector",
            "instant_transcriptor",
            "background_noise_canceler",
            "voice_understanding",
            "voice_command_reader",
            "voice_segmenter",
            "voice_interrupt",
            "audio_chunk_packetizer",
            "voice_delay_reducer",
        ),
    ),
    (
        "chat_secretary",
        "Secrétaire de chat",
        (
            "message_reader",
            "conversation_memory",
            "smart_reply_draft",
            "authorized_auto_reply",
            "intent_summarizer",
            "information_retriever",
            "chat_translator",
            "chat_voice_helper",
            "media_helper",
            "chat_assistant",
        ),
    ),
    (
        "cloud_sync",
        "Synchronisation",
        (
            "delta_packer",
            "device_sync",
            "version_guard",
            "conflict_detector",
            "conflict_rule",
            "transfer_queue",
            "resume_sync",
            "connection_state",
            "cryptographic_verifier",
            "transfer_optimizer",
        ),
    ),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [
        {"super_id": super_id, "name": name, "agents": list(_ten(super_id, agents))}
        for super_id, name, agents in _SUPERS
    ]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(_ten(current, agents))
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
    handler = _HANDLERS.get(agent_id)
    if handler is None:
        from app.catalog_ops import local_dossier

        status, result = "COMPLETED", local_dossier(payload, {"named_in_source": False})
    else:
        status, result = handler(payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _hex(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    token = value.strip().lower()
    if len(token) != 7 or not token.startswith("#"):
        return None
    if any(character not in "0123456789abcdef" for character in token[1:]):
        return None
    return token
