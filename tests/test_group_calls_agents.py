"""Group 4 registry. Audio, capture, and repair slots stay disconnected."""

from __future__ import annotations

import unittest

from app.group_calls.registry import list_agents, list_super_agents, run_agent


class GroupCallsAgentTests(unittest.TestCase):
    def test_five_supers_of_ten_agents(self) -> None:
        supers = list_super_agents()
        self.assertEqual(len(supers), 5)
        identifiers = [agent for item in supers for agent in item["agents"]]
        self.assertEqual(len(identifiers), 50)
        self.assertEqual(len(set(identifiers)), 50)
        for item in supers:
            self.assertEqual(len(item["agents"]), 10)

    def test_local_slots_use_supplied_values(self) -> None:
        distance = run_agent("spatial_audio_3d", "pan_distance_calculator", {"x": 3, "y": 4})
        self.assertEqual(distance["result"]["distance"], 5)
        self.assertFalse(distance["result"]["audio_processed"])
        seats = run_agent(
            "spatial_room",
            "seat_assigner_switch",
            {"names": ["Ada", "Lin"], "seats": ["a", "b"]},
        )
        self.assertEqual(seats["result"]["pairs"][0]["name"], "Ada")
        self.assertFalse(seats["result"]["assigned_live"])
        actions = run_agent(
            "intelligent_minutes",
            "action_item_formulator",
            {"text": "bonjour\naction: relire le sujet"},
        )
        self.assertEqual(actions["result"]["items"], ["action: relire le sujet"])
        self.assertFalse(actions["result"]["exported"])
        repair = run_agent(
            "video_gap_repair",
            "connection_auto_healer",
            {"packets_received": 8, "packets_expected": 10},
        )
        self.assertEqual(repair["result"]["missing_packets"], 2)
        self.assertEqual(repair["result"]["reconnect_after_ms"], 1000)
        self.assertFalse(repair["result"]["healed"])

    def test_capture_crypto_and_invention_stay_off(self) -> None:
        capture = run_agent("augmented_share", "high_fps_screen_capture", {"fps": 60})
        self.assertTrue(capture["result"]["accepted"])
        self.assertFalse(capture["result"]["captured"])
        self.assertFalse(capture["result"]["frames_written"])
        gate = run_agent("augmented_share", "permission_gatekeeper", {"user": "ada", "viewers": ["ada"]})
        self.assertTrue(gate["result"]["can_view"])
        self.assertFalse(gate["result"]["can_edit"])
        self.assertFalse(gate["result"]["granted"])
        cipher = run_agent("intelligent_minutes", "secure_note_encrypter", {"text": "note"})
        self.assertFalse(cipher["result"]["encrypted"])
        words = run_agent("video_gap_repair", "missing_word_generator", {"text": "bonjour ..."})
        self.assertFalse(words["result"]["words_invented"])
        frames = run_agent("video_gap_repair", "ai_frame_synthesizer", {})
        self.assertFalse(frames["result"]["frames_rendered"])
        audio = run_agent("spatial_audio_3d", "hrtf_convolution_core", {})
        self.assertFalse(audio["result"]["audio_written"])
        packets = run_agent("video_gap_repair", "packet_redundancy_injector", {"essential": True})
        self.assertEqual(packets["result"]["copies"], 2)
        self.assertFalse(packets["result"]["injected"])
        self.assertFalse(packets["result"]["bytes_sent"])
        refused = run_agent("intelligent_minutes", "task_exporter_api", {})
        self.assertEqual(refused["status"], "BLOCKED")
        self.assertFalse(refused["result"]["exported"])
        self.assertFalse(refused["result"]["sent"])
        self.assertFalse(capture["external_execution"])

    def test_each_slot_does_its_local_job(self) -> None:
        def check(super_id: str, agent_id: str, payload: dict, **expected: object) -> None:
            result = run_agent(super_id, agent_id, payload)
            self.assertFalse(result["external_execution"], agent_id)
            for key, value in expected.items():
                if key == "status":
                    self.assertEqual(result["status"], value, agent_id)
                else:
                    self.assertEqual(result["result"].get(key), value, agent_id)

        check("spatial_audio_3d", "hrtf_convolution_core", {"azimuth": 90}, left=0.0, right=1.0, audio_written=False)
        check("spatial_audio_3d", "pan_distance_calculator", {"x": 3, "y": 4}, distance=5, pan=0.6, volume=0.166667, audio_processed=False)
        check("spatial_audio_3d", "virtual_room_acoustic", {"size": "large"}, reverb_ms=80.0, audio_written=False)
        check("spatial_audio_3d", "headphone_tracker", {"yaw": 20}, side="right", tracked=False, samples_taken=False)
        check("spatial_audio_3d", "multi_channel_mixer", {"levels": [0.4, 0.9]}, level=1.0, clipped=True, audio_written=False)
        check("spatial_audio_3d", "crosstalk_canceler", {"left": 0.2, "right": 0.5}, leak=0.3, audio_written=False)
        check("spatial_audio_3d", "proximity_voice_booster", {"distance": 1}, near=True, gain=1.5, boost_applied=False)
        check("spatial_audio_3d", "doppler_effect_simulator", {"speed": 10}, shift=0.1, audio_written=False)
        check("spatial_audio_3d", "spatial_audio_compressor", {"samples": [2, -2]}, samples=[1.0, -1.0], audio_written=False)
        check("spatial_audio_3d", "latency_core_aligner", {"video_ms": 20, "audio_ms": 8}, offset_ms=12.0, delay_ms=12.0, aligned=False, measured=False)
        check("spatial_room", "background_cutter_pro", {"subject": "ada"}, kept=True, image_written=False)
        check("spatial_room", "virtual_table_arranger", {"names": ["ada", "lin"]}, seats=2, rendered=False)
        check("spatial_room", "perspective_warper", {"angle": 10}, accepted=True, rendered=False)
        check("spatial_room", "global_ambient_lighter", {"skin": 0.4, "room": 0.7}, difference=0.3, rendered=False)
        check("spatial_room", "virtual_camera_pan", {"degrees": 90}, accepted=True, rendered=False)
        check("spatial_room", "glitch_cover_engine", {"edge_score": 0.8}, needed=True, covered=False)
        check("spatial_room", "seat_assigner_switch", {"names": ["Ada"], "seats": ["a"]}, assigned_live=False)
        check("spatial_room", "scale_equalizer", {"scale": 2}, accepted=True, applied=False)
        check("spatial_room", "background_pre_loader", {"style": "plage"}, accepted=True, bytes_fetched=False)
        check("spatial_room", "multi_view_renderer", {"viewer": "ada", "names": ["ada", "lin"]}, view=["lin"], frames_rendered=False)
        check("augmented_share", "vector_canvas_core", {"strokes": [[0, 0]]}, count=1, vector_written=False)
        check("augmented_share", "multi_cursor_tracker", {"cursors": [{"id": "a", "x": 1, "y": 2}]}, tracked_live=False)
        check("augmented_share", "conflict_arbitrator", {"left": "un", "right": "deux", "rule": "local"}, chosen="un", merged=False, written=False)
        check("augmented_share", "smart_shape_recognizer", {"sketch": "carre"}, shape="rectangle", recognized=True, image_read=False)
        check("augmented_share", "live_code_streamer", {"source": "value = 1"}, valid=True, executed=False, streamed=False)
        check("augmented_share", "document_layer_synchronizer", {"local_layers": ["a"], "remote_layers": ["b"]}, only_local=["a"], bytes_sent=False)
        check("augmented_share", "high_fps_screen_capture", {"fps": 60}, accepted=True, captured=False, frames_written=False)
        check("augmented_share", "permission_gatekeeper", {"user": "ada", "editors": ["ada"]}, can_edit=True, can_view=True, granted=False)
        check("augmented_share", "annotation_permanent_saver", {"authorized": True, "text": "note"}, text="note", stored=False)
        check("augmented_share", "delta_render_compressor", {"changed": ["x"]}, count=1, compressed=False, bytes_sent=False)
        check("intelligent_minutes", "voice_diarization_core", {"text": "Ada: bonjour"}, audio_read=False, speakers_detected=True)
        check("intelligent_minutes", "keyword_extractor", {"text": "le prix 2026-10-29 18h", "keywords": ["prix"]}, present=["prix"], dates=["2026-10-29"], hours=["18h"], model_used=False)
        check("intelligent_minutes", "decision_tracker", {"decisions": ["accord"]}, stored_external=False)
        check("intelligent_minutes", "action_item_formulator", {"text": "action: relire | ada | lundi"}, items=["action: relire | ada | lundi"], tasks=[{"title": "relire", "owner": "ada", "due": "lundi"}], exported=False)
        check("intelligent_minutes", "real_time_subtitle_injector", {"text": "bonjour"}, captions="bonjour", burned_in=False, live=False)
        check("intelligent_minutes", "topic_segmentation_matrix", {"text": "un\n\ndeux"}, segments=["un", "deux"], topics_inferred=False)
        check("intelligent_minutes", "executive_summary_builder", {"lines": ["un", "deux"]}, summary="un | deux", exported=False)
        check("intelligent_minutes", "task_exporter_api", {"authorized": True, "tasks": ["relire"]}, tasks=["relire"], exported=False, sent=False)
        check("intelligent_minutes", "meeting_tone_analyzer", {"text": "bravo"}, tone="engage", analyzed=True, model_used=False)
        check("intelligent_minutes", "secure_note_encrypter", {"text": "note"}, length=4, encrypted=False, ciphertext=None)
        check("video_gap_repair", "network_jitter_predictor", {"delays": [10, 40]}, spread_ms=30.0, unstable=True, predicted=False, measured_live=False)
        check("video_gap_repair", "ai_frame_synthesizer", {"gap_ms": 40}, needed=True, frames_rendered=False, invented=False)
        check("video_gap_repair", "missing_word_generator", {"text": "bonjour ..."}, gaps=1, suggestion="bonjour [inaudible]", words_invented=False)
        check("video_gap_repair", "freeze_cover_up", {"frozen": True}, plan="hold_last", covered=False, frames_rendered=False)
        check("video_gap_repair", "audio_priority_router", {"bandwidth_kbps": 100}, priority="voice", routed=False)
        check("video_gap_repair", "buffer_depth_adapter", {"depth": 200}, accepted=True, applied=False)
        check("video_gap_repair", "resolution_step_downer", {"width": 8, "height": 4}, width=4, height=2, stepped=True, transcoded=False)
        check("video_gap_repair", "keyframe_request_trigger", {"corrupted": True}, needed=True, requested=False, sent=False)
        check("video_gap_repair", "packet_redundancy_injector", {"essential": True}, copies=2, injected=False, bytes_sent=False)
        check("video_gap_repair", "connection_auto_healer", {"packets_received": 8, "packets_expected": 10}, missing_packets=2, reconnect_after_ms=1000, healed=False)
        catalog = [agent for item in list_super_agents() for agent in item["agents"]]
        self.assertEqual(len(catalog), 50)

    def test_unknown_agent_fails(self) -> None:
        missing = run_agent("spatial_audio_3d", "not_in_group", {})
        self.assertEqual(missing["status"], "FAILED")
        self.assertEqual(list_agents("missing"), [])


if __name__ == "__main__":
    unittest.main()
