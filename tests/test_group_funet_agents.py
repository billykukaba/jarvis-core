"""Pole II FUNET super-agents. Each of the one hundred roles does its local job."""

from __future__ import annotations

import unittest

from app.group_funet.registry import list_agents, list_super_agents, run_agent


class GroupFunetAgentTests(unittest.TestCase):
    def test_source_names_are_kept(self) -> None:
        supers = {item["super_id"]: item["agents"] for item in list_super_agents()}
        self.assertEqual(len(supers), 10)
        identifiers = [agent for agents in supers.values() for agent in agents]
        self.assertEqual(len(identifiers), 100)
        self.assertEqual(len(set(identifiers)), 100)
        self.assertNotIn("auto_ban_trigger", identifiers)
        self.assertNotIn("push_signal_sender", identifiers)
        self.assertNotIn("p2p_direct_router", identifiers)
        self.assertIn("fact_verifier", supers["moderation_fact_check"])
        self.assertIn("security_escalation", supers["moderation_fact_check"])
        for agents in supers.values():
            self.assertEqual(len(agents), 10)

    def test_each_role_does_its_local_job(self) -> None:
        seen: list[str] = []

        def check(super_id: str, agent_id: str, payload: dict, **expected: object) -> dict:
            result = run_agent(super_id, agent_id, payload)
            self.assertFalse(result["external_execution"], agent_id)
            self.assertNotIn("named_in_source", result["result"], agent_id)
            for key, value in expected.items():
                if key == "status":
                    self.assertEqual(result["status"], value, agent_id)
                else:
                    self.assertEqual(result["result"].get(key), value, agent_id)
            seen.append(agent_id)
            return result

        check("camera_magic_3d", "scene_capture", {"scene": "motion"}, plan="faster", captured=False, image_read=False)
        check("camera_magic_3d", "depth_estimator", {"depths": [1, 4]}, min=1.0, max=4.0, depth_computed=True, image_read=False)
        segmented = check("camera_magic_3d", "scene_segmenter", {"regions": [{"kind": "person", "name": "ada"}, {"kind": "object", "name": "chaise"}, {"kind": "background", "name": "mur"}]}, image_analyzed=False)
        self.assertEqual(segmented["result"]["person"], ["ada"])
        self.assertEqual(segmented["result"]["object"], ["chaise"])
        check("camera_magic_3d", "subject_tracker", {"points": [[0, 0], [1, 0]]}, moved=True, tracked=False)
        check("camera_magic_3d", "ar_placer", {"name": "chapeau", "x": 1, "y": 2}, placed=True, rendered=False)
        check("camera_magic_3d", "visual_effect", {"left": [0, 0, 0], "right": [2, 2, 2]}, color=[1.0, 1.0, 1.0], blended=True)
        check("camera_magic_3d", "stabilization_smoother", {"offsets": [1, 3]}, mean=2.0, stabilized=False)
        check("camera_magic_3d", "lighting_engine_sync", {"brightness": 0.9}, level="high", synced=False)
        check("camera_magic_3d", "object_detector", {"labels": ["personne", "nuage"]}, found=["personne"], image_analyzed=False)
        check("camera_magic_3d", "gpu_pipeline_optimizer", {"tasks": ["a", "b"]}, kept=["a"], gpu_used=False)

        check("live_flux", "video_recommender", {"interests": ["musique"], "videos": [{"id": "v1", "topic": "musique"}, {"id": "v2", "topic": "sport"}]}, chosen=["v1"], feed_rewritten=False)
        check("live_flux", "feed_ranker", {"videos": [{"id": "bas", "score": 1}, {"id": "haut", "score": 5}]}, order=["haut", "bas"], feed_rewritten=False)
        check("live_flux", "trend_catalyst", {"counts": {"a": 2, "b": 5}}, top="b", trend_fetched=False, injected=False)
        check("live_flux", "diversity_guard", {"categories": ["a", "a", "a", "a", "a"]}, dominated=True, feed_rewritten=False)
        check("live_flux", "anti_bubble", {"categories": ["a", "a", "a", "a", "a"], "alternatives": ["b"]}, dominated=True, suggestion="b", feed_rewritten=False)
        check("live_flux", "feed_personalizer", {"user_id": "ada", "videos": [{"id": "v1", "user_id": "ada"}, {"id": "v2", "user_id": "bob"}]}, chosen=["v1"], mixed=False)
        check("live_flux", "watch_time_monitor", {"seconds": [1, 2]}, seconds=3, collected=False)
        check("live_flux", "content_categorizer", {"text": "une video"}, category="video", model_used=False)
        check("live_flux", "pre_fetch_streamer", {"items": ["a", "b", "c", "d"]}, next=["a", "b", "c"], bytes_fetched=False)
        check("live_flux", "interest_shift", {"previous": ["sport"], "current": ["musique"]}, changed=True, applied=False)

        check("emoji_gif_creator", "emoji_generator", {"text": "chat bleu"}, name="chat", created=True, image_generated=False)
        check("emoji_gif_creator", "emoji_3d", {"style": "volume"}, accepted=True, mesh_generated=False)
        check("emoji_gif_creator", "facial_emoji", {"label": "smile"}, accepted=True, face_analyzed=False)
        check("emoji_gif_creator", "emotional_emoji", {"tone": "joie"}, reaction="sourire", image_generated=False)
        check("emoji_gif_creator", "animation_looper", {"frames": ["a", "b"]}, loop=["a", "b", "a"], gif_written=False)
        check("emoji_gif_creator", "voice_emoji", {"tone": "joie"}, accepted=True, spoken=False, audio_written=False)
        check("emoji_gif_creator", "personal_reaction", {"text": "super", "glossary": {"super": "bravo"}}, text="bravo", adapted=True, image_generated=False)
        check("emoji_gif_creator", "context_reaction", {"text": "merci beaucoup"}, reaction="merci", suggested=True, sent=False)
        check("emoji_gif_creator", "emoji_library", {"names": ["chat"]}, stored_external=False)
        check("emoji_gif_creator", "emoji_export", {"format": "gif"}, accepted=True, bytes_written=False, shared=False)

        check("cartoon_animation", "cartoon_look", {"colors": ["bleu"]}, rendered=False)
        check("cartoon_animation", "character_animator", {"poses": ["idle", "wave"]}, animated=False, frames_rendered=False)
        check("cartoon_animation", "scene_animator", {"background": "plage"}, accepted=True, image_written=False)
        check("cartoon_animation", "keyframe_selector", {"frames": [0, 10]}, keys=[0.0, 10.0], frames_rendered=False)
        check("cartoon_animation", "keyframe_interpolator", {"frames": [0, 10]}, midpoint=5.0, frames_rendered=False)
        check("cartoon_animation", "cartoon_audio_synth", {"pitch": 1.5}, accepted=True, audio_written=False)
        check("cartoon_animation", "foley_sound_generator", {"action": "saut"}, sound="boing", audio_written=False)
        check("cartoon_animation", "lip_sync_realignment", {"video_ms": 20, "audio_ms": 5}, offset_ms=15.0, aligned=True)
        check("cartoon_animation", "cartoon_render", {"clips": ["a"]}, order=["a"], frames_rendered=False, published=False)
        check("cartoon_animation", "cartoon_export", {"format": "mp4"}, accepted=True, bytes_written=False, transcoded=False)

        check("moderation_fact_check", "text_toxicity_filter", {"text": "bonjour"}, flagged=False, decision_made=False, blocked=False)
        check("moderation_fact_check", "harassment_spotter", {"target": "ada", "messages": [{"text": "idiot ada"}]}, flagged=True, decision_made=False, blocked=False, accounts_banned=False)
        check("moderation_fact_check", "hate_speech_detector", {"text": "discours de haine"}, flagged=True, decision_made=False, blocked=False)
        check("moderation_fact_check", "violence_detector", {"labels": ["violence"]}, flagged=True, image_analyzed=False, decision_made=False)
        check("moderation_fact_check", "nudity_detector", {"labels": ["nudity"]}, flagged=True, image_analyzed=False, decision_made=False)
        check("moderation_fact_check", "scam_detector", {"messages": ["gagne", "gagne", "gagne"]}, flagged=True, accounts_banned=False)
        check("moderation_fact_check", "deepfake_flagger", {"blink_rate": 0}, flagged=True, image_analyzed=False)
        check("moderation_fact_check", "fact_verifier", {"claim": "la pluie", "sources": ["la pluie tombe"]}, supported=True, searched=False)
        check("moderation_fact_check", "bot_detector", {"messages": [{"author": "ada", "text": "lien"}, {"author": "ada", "text": "lien"}, {"author": "ada", "text": "lien"}]}, flagged=True, accounts_banned=False)
        check("moderation_fact_check", "security_escalation", {"severity": "high"}, escalated=True, action_taken=False, banned=False, sent=False)

        check("fluid_bubble_design", "bubble_corner_adaptive", {"position": "middle"}, radius=8, rendered=False)
        check("fluid_bubble_design", "layout_sizer", {"text": "bonjour", "width": 3}, lines=3, rendered=False)
        check("fluid_bubble_design", "screen_fit", {"width": 360}, columns=1, adapted=True, rendered=False)
        check("fluid_bubble_design", "elastic_spring_engine", {"distance": 2, "stiffness": 3}, offset=6.0, rendered=False)
        check("fluid_bubble_design", "surface_opacity", {"opacity": 0.4}, accepted=True, painted=False)
        check("fluid_bubble_design", "premium_theme_applicator", {"theme": "bleu_sombre"}, accepted=True, rendered=False)
        check("fluid_bubble_design", "contrast_auto_adjuster", {"luminance": 0.8}, text_color="#000000", painted=False)
        check("fluid_bubble_design", "micro_interaction_shifter", {"pressed": True}, state="pressed", rendered=False)
        check("fluid_bubble_design", "visual_consistency", {"colors": ["#1a237e", "#000000"]}, consistent=True, painted=False)
        check("fluid_bubble_design", "render_budget", {"effects": ["a", "b", "c", "d"]}, kept=["a", "b", "c"], rendered=False)

        check("predictive_writing", "next_word_predictor", {"candidates": ["un", "deux", "trois", "quatre"]}, words=["un", "deux", "trois"], model_used=False)
        check("predictive_writing", "auto_corrector", {"text": "bjr ami", "glossary": {"bjr": "bonjour"}}, text="bonjour ami", corrected=True, model_used=False)
        check("predictive_writing", "grammar_structurer", {"text": "un  mot"}, text="un mot", rewritten=True, model_used=False)
        check("predictive_writing", "punctuation_auto_placer", {"text": "salut"}, text="salut.", changed=True, model_used=False)
        check("predictive_writing", "reformulator", {"text": "un  mot"}, suggestion="un mot", applied=False, model_used=False)
        check("predictive_writing", "style_adapter", {"style": "amical", "text": "merci"}, text="Salut, merci", accepted=True, rewritten=False)
        check("predictive_writing", "tone_adjuster", {"tone": "calme", "text": "merci"}, text="Doucement, merci", accepted=True, rewritten=False)
        check("predictive_writing", "message_translator", {"text": "bonjour ami", "glossary": {"bonjour": "hello"}}, text="hello ami", translated=True, model_used=False)
        check("predictive_writing", "writing_vocabulary", {"text": "bjr ami", "authorized": ["bjr"], "glossary": {"bjr": "bonjour"}}, text="bonjour ami", adapted=True, learned=False)
        check("predictive_writing", "text_continuation", {"text": "salut", "candidates": ["ami"]}, suggestion="salut ami", applied=False, model_used=False)

        check("voice_bubble_core", "audio_capture", {"authorized": True, "samples": [0.1, 0.2]}, received=2, captured=False, audio_written=False, samples_retained=False)
        check("voice_bubble_core", "speech_detector", {"samples": [0, 1, 0]}, speech=1, silence=2, audio_written=False)
        check("voice_bubble_core", "instant_transcriptor", {"transcript": "bonjour"}, text="bonjour", transcript_produced=True)
        check("voice_bubble_core", "background_noise_canceler", {"samples": [0.1, 0.2, 9]}, removed=1, audio_written=False)
        check("voice_bubble_core", "voice_understanding", {"transcript": "ouvre le chat"}, kind="command", model_used=False, audio_read=False)
        check("voice_bubble_core", "voice_command_reader", {"transcript": "ouvre ; ferme"}, commands=["ouvre", "ferme"], executed=False)
        check("voice_bubble_core", "voice_segmenter", {"transcript": "ouvre ; ferme"}, parts=["ouvre", "ferme"], audio_written=False)
        check("voice_bubble_core", "voice_interrupt", {"interrupt": True}, interrupted=True, audio_stopped=False)
        check("voice_bubble_core", "audio_chunk_packetizer", {"chunks": [1, 2]}, packets=2, packets_written=False)
        check("voice_bubble_core", "voice_delay_reducer", {"delays_ms": [30, 10]}, chosen_ms=10, latency_guaranteed=False, audio_written=False)

        check("chat_secretary", "message_reader", {"text": "ça va ?"}, kind="question", sent=False)
        remembered = check("chat_secretary", "conversation_memory", {"chat_id": "c1", "messages": [{"chat_id": "c1", "text": "salut"}, {"chat_id": "c2", "text": "secret"}]}, disk_touched=False)
        self.assertEqual(remembered["result"]["messages"], ["salut"])
        reply = check("chat_secretary", "smart_reply_draft", {"text": "merci"}, sent=False)
        self.assertEqual(len(reply["result"]["suggestions"]), 3)
        prepared = check("chat_secretary", "authorized_auto_reply", {"authorized": True, "text": "merci"}, sent=False)
        self.assertTrue(prepared["result"]["draft"])
        check("chat_secretary", "intent_summarizer", {"messages": ["un", "deux"]}, summary="un | deux", sent=False)
        check("chat_secretary", "information_retriever", {"key": "code", "facts": {"code": "75000"}}, value="75000", found=True, searched=False)
        check("chat_secretary", "chat_translator", {"lines": ["bonjour"], "glossary": {"bonjour": "hello"}}, lines=["hello"], model_used=False, sent=False)
        check("chat_secretary", "chat_voice_helper", {"transcript": "bonjour"}, transcript_produced=True, audio_written=False)
        check("chat_secretary", "media_helper", {"kind": "image", "caption": "chat"}, understood=True, image_analyzed=False)
        check("chat_secretary", "chat_assistant", {"text": "aide"}, ready=True, sent=False, second_brain=False)

        check("cloud_sync", "delta_packer", {"local_keys": ["a", "b"], "remote_keys": ["b", "c"]}, only_local=["a"], bytes_sent=False)
        check("cloud_sync", "device_sync", {"devices_a": ["phone"], "devices_b": ["web"]}, only_a=["phone"], only_b=["web"], synced=False)
        check("cloud_sync", "version_guard", {"local_version": 2, "remote_version": 1}, newer=True, stored_external=False)
        check("cloud_sync", "conflict_detector", {"left": "un", "right": "deux"}, conflict=True, merged=False)
        check("cloud_sync", "conflict_rule", {"left": "un", "right": "deux", "rule": "local"}, chosen="un", merged=False, written=False)
        check("cloud_sync", "transfer_queue", {"items": ["a"]}, order=["a"], flushed=False, bytes_sent=False)
        check("cloud_sync", "resume_sync", {"received": 1, "expected": 4}, remaining=3, resumed=False, bytes_sent=False)
        check("cloud_sync", "connection_state", {"offline": True}, available=False, connected=False)
        check("cloud_sync", "cryptographic_verifier", {"signature": "ab", "expected": "ab"}, equal=True, verified=False, signature_checked=False)
        check("cloud_sync", "transfer_optimizer", {"local_keys": ["a", "b"], "remote_keys": ["b"]}, pending=["a"], skipped=["b"], bytes_sent=False)

        self.assertEqual(len(seen), 100)
        self.assertEqual(len(set(seen)), 100)

    def test_blocked_actions_stay_blocked(self) -> None:
        capture = run_agent("voice_bubble_core", "audio_capture", {})
        self.assertEqual(capture["status"], "BLOCKED")
        self.assertFalse(capture["result"]["captured"])
        self.assertFalse(capture["result"]["audio_written"])
        reply = run_agent("chat_secretary", "authorized_auto_reply", {"text": "bonjour"})
        self.assertEqual(reply["status"], "BLOCKED")
        self.assertFalse(reply["result"]["sent"])
        rule = run_agent("cloud_sync", "conflict_rule", {"left": "un", "right": "deux"})
        self.assertEqual(rule["status"], "BLOCKED")
        self.assertFalse(rule["result"]["merged"])
        self.assertFalse(rule["result"]["written"])
        escalation = run_agent("moderation_fact_check", "security_escalation", {"severity": "high"})
        self.assertFalse(escalation["result"]["banned"])
        self.assertFalse(escalation["result"]["sent"])
        push = run_agent("cloud_sync", "push_signal_sender", {"confirmed": True})
        self.assertEqual(push["status"], "FAILED")
        self.assertFalse(push["external_execution"])

    def test_missing_names_are_unknown(self) -> None:
        invented = run_agent("moderation_fact_check", "fact_checker", {})
        self.assertEqual(invented["status"], "FAILED")
        bubble = run_agent("fluid_bubble_design", "layout_painter", {})
        self.assertEqual(bubble["status"], "FAILED")
        self.assertEqual(list_agents("missing"), [])
