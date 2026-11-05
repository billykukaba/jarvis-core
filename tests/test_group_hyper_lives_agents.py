"""Group 3 registry. Live media and broadcast slots stay disconnected."""

from __future__ import annotations

import unittest

from app.group_hyper_lives.registry import list_agents, list_super_agents, run_agent


class GroupHyperLivesAgentTests(unittest.TestCase):
    def test_five_supers_of_ten_agents(self) -> None:
        supers = list_super_agents()
        self.assertEqual(len(supers), 5)
        identifiers = [agent for item in supers for agent in item["agents"]]
        self.assertEqual(len(identifiers), 50)
        self.assertEqual(len(set(identifiers)), 50)
        for item in supers:
            self.assertEqual(len(item["agents"]), 10)

    def test_local_slots_use_supplied_values(self) -> None:
        layout = run_agent("fusion_multi_flux", "dynamic_layout_matrix", {"rows": 2, "columns": 3})
        self.assertEqual(layout["result"]["cells"], 6)
        self.assertFalse(layout["result"]["rendered"])
        balance = run_agent(
            "fusion_multi_flux",
            "resolution_balancer",
            {"resolutions": [{"width": 1920, "height": 1080}, {"width": 1280, "height": 720}]},
        )
        self.assertEqual(balance["result"]["width"], 1280)
        self.assertFalse(balance["result"]["transcoded"])
        comments = run_agent(
            "multilateral_interaction",
            "comment_deduplicator",
            {"comments": ["bravo", "bravo", "encore"]},
        )
        self.assertEqual(comments["result"]["comments"], ["bravo", "encore"])
        loss = run_agent(
            "ultra_low_latency",
            "packet_loss_concealer",
            {"packets_received": 8, "packets_expected": 10},
        )
        self.assertEqual(loss["result"]["missing_packets"], 2)
        self.assertFalse(loss["result"]["concealed"])
        self.assertFalse(loss["result"]["packets_captured"])

    def test_live_actions_stay_blocked_or_disconnected(self) -> None:
        broadcast = run_agent("fusion_multi_flux", "multi_target_broadcaster", {"viewers": ["a", "b"]})
        self.assertEqual(broadcast["status"], "COMPLETED")
        self.assertFalse(broadcast["result"]["sent"])
        self.assertFalse(broadcast["result"]["distributed"])
        host = run_agent("fusion_multi_flux", "host_switch_controller", {"disconnected": True, "successor": "bob"})
        self.assertTrue(host["result"]["ready"])
        self.assertFalse(host["result"]["switched"])
        advert = run_agent("virtual_director", "ad_break_injector", {"rule": "midroll", "position_s": 30})
        self.assertEqual(advert["result"]["cue_s"], 30)
        self.assertFalse(advert["result"]["injected"])
        camera = run_agent("virtual_director", "automated_camera_cutter", {})
        self.assertFalse(camera["result"]["cuts_applied"])
        room = run_agent("spatial_overlay", "shared_room_visualizer", {})
        self.assertFalse(room["result"]["rendered"])
        avatar = run_agent("spatial_overlay", "avatar_transformation_engine", {})
        self.assertFalse(avatar["result"]["mesh_generated"])
        codec = run_agent("ultra_low_latency", "codec_h266_speedmaster", {})
        self.assertFalse(codec["result"]["encoded"])
        self.assertFalse(codec["result"]["codec_available"])
        route = run_agent("ultra_low_latency", "udp_fast_route", {"transport": "udp"})
        self.assertTrue(route["result"]["accepted"])
        self.assertFalse(route["result"]["routed"])
        self.assertFalse(route["result"]["socket_opened"])
        self.assertFalse(broadcast["external_execution"])
        refused = run_agent("multilateral_interaction", "audience_voice_connector", {"name": "ada"})
        self.assertFalse(refused["result"]["queued"])
        self.assertFalse(refused["result"]["connected"])
        banned = run_agent("multilateral_interaction", "moderator_command_router", {"decision": "bannir", "streams": ["flux-a"]})
        self.assertFalse(banned["result"]["accepted"])
        self.assertFalse(banned["result"]["executed"])
        self.assertFalse(banned["result"]["accounts_changed"])

    def test_each_slot_does_its_local_job(self) -> None:
        def check(super_id: str, agent_id: str, payload: dict, **expected: object) -> None:
            result = run_agent(super_id, agent_id, payload)
            self.assertFalse(result["external_execution"], agent_id)
            for key, value in expected.items():
                if key == "status":
                    self.assertEqual(result["status"], value, agent_id)
                else:
                    self.assertEqual(result["result"].get(key), value, agent_id)

        check("fusion_multi_flux", "audio_clock_syncer", {"clocks_ms": [10, 40]}, holds_ms=[30.0, 0.0], synced=False, audio_written=False)
        check("fusion_multi_flux", "multi_stream_stitcher", {"streams": ["a", "b"]}, order=["a", "b"], stitched=False, frames_rendered=False)
        check("fusion_multi_flux", "dynamic_layout_matrix", {"participants": ["ada", "bob", "cleo"]}, rows=2, columns=2, cells=4, rendered=False)
        check("fusion_multi_flux", "ping_compensator", {"delays_ms": [10, 40]}, slowest_ms=40.0, hold_ms=[30.0, 0.0], measured=False)
        check("fusion_multi_flux", "resolution_balancer", {"resolutions": [{"width": 100, "height": 100}, {"width": 50, "height": 40}]}, width=50, transcoded=False)
        check("fusion_multi_flux", "host_switch_controller", {"disconnected": True, "successor": "bob"}, ready=True, successor="bob", switched=False)
        check("fusion_multi_flux", "background_audio_leveler", {"levels": {"musique": 0.9, "voix": 0.8}}, levels={"musique": 0.4, "voix": 0.8}, audio_written=False)
        check("fusion_multi_flux", "seamless_joiner", {"present": ["ada"], "newcomer": "bob"}, order=["ada", "bob"], joined=True, frozen=False)
        check("fusion_multi_flux", "video_bitrate_squeezer", {"bitrate": 1000, "still_ratio": 1}, suggested=500, encoded=False)
        check("fusion_multi_flux", "multi_target_broadcaster", {"viewers": ["a", "b"]}, targets=2, sent=False, distributed=False)
        check("virtual_director", "speaker_focus_tracker", {"speakers": [{"name": "ada", "talking": True}]}, focused="ada", tracked=False, samples_taken=False)
        check("virtual_director", "gaze_action_analyzer", {"creator": "ada", "marked": True}, zoom="ada", analyzed=True, samples_taken=False)
        check("virtual_director", "automated_camera_cutter", {"angles": ["large", "serre"], "index": 1}, angle="serre", cuts_applied=False)
        check("virtual_director", "hype_metric_sensor", {"scores": [2, 3]}, total=5, effect="pulse", animation_played=False, sensed=False)
        check("virtual_director", "lower_third_painter", {"name": "Ada", "profile": "FUNET"}, text="Ada", profile="FUNET", rendered=False)
        check("virtual_director", "live_replay_clipper", {"duration_s": 45}, clip_s=30, clip_written=False)
        check("virtual_director", "lighting_balance_inspector", {"brightness": 0.1, "width": 100, "height": 300}, dark=True, tight=True, inspected=True)
        check("virtual_director", "ad_break_injector", {"rule": "midroll", "position_s": 30}, cue_s=30.0, injected=False)
        check("virtual_director", "picture_in_picture_router", {"slot": "coin"}, slot="coin", rendered=False)
        check("virtual_director", "directorial_overlay_compiler", {"labels": ["nom"], "videos": ["flux"], "graphics": ["logo"]}, labels=["nom"], videos=["flux"], graphics=["logo"], video_compiled=False)
        check("multilateral_interaction", "chat_merger_core", {"messages": [" un ", "deux"]}, messages=["un", "deux"], fetched=False, sent=False)
        check("multilateral_interaction", "comment_deduplicator", {"comments": ["a", "a"]}, comments=["a"], removed=1, suspicious=True)
        check("multilateral_interaction", "highlight_comment_spotter", {"keywords": ["prix"], "comments": ["quel prix"]}, matches=["quel prix"], model_used=False)
        check("multilateral_interaction", "gift_animation_trigger", {"gift": "rose"}, effect="petals", animation_played=False)
        check("multilateral_interaction", "real_time_live_pollster", {"votes": ["oui", "oui"]}, live_connection=False)
        check("multilateral_interaction", "audience_voice_connector", {"name": "ada", "authorized": True}, queued=True, connected=False, audio_written=False)
        check("multilateral_interaction", "chat_speed_throttle", {"count": 20, "limit": 10}, over_limit=True, dropped=False)
        check("multilateral_interaction", "moderator_command_router", {"decision": "avertir", "streams": ["flux-a"]}, streams=["flux-a"], executed=False, accounts_changed=False)
        check("multilateral_interaction", "interaction_sentiment_mapper", {"text": "bravo"}, mood="positif", mapped=True, model_used=False)
        check("multilateral_interaction", "qa_thread_organizer", {"messages": [{"thread": "question", "text": "ou"}, {"thread": "chat", "text": "salut"}]}, questions=["ou"], discussion=["salut"], fetched=False)
        check("spatial_overlay", "shared_room_visualizer", {"creators": ["ada", "bob"]}, seats=2, rendered=False)
        check("spatial_overlay", "object_coordinate_syncer", {"x": 1, "y": 2, "z": 3}, synced=False)
        check("spatial_overlay", "chroma_key_virtual", {"subject": "ada"}, kept=True, keyed=False)
        check("spatial_overlay", "spatial_shadow_generator", {"creator": "ada", "light": 2}, offset=2.0, rendered=False)
        check("spatial_overlay", "interactive_ar_banner", {"text": "score"}, accepted=True, rendered=False)
        check("spatial_overlay", "hand_gesture_interactor", {"text": "stop"}, gesture="palm", recognized=True, samples_taken=False)
        check("spatial_overlay", "depth_map_alignment", {"heights": [2, 4]}, scales=[0.5, 1.0], image_read=False)
        check("spatial_overlay", "avatar_transformation_engine", {"costume": "armure"}, accepted=True, mesh_generated=False)
        check("spatial_overlay", "physics_sync_matrix", {"position": 1, "velocity": 2, "dt": 0.5}, next=2.0, simulated=False)
        check("spatial_overlay", "spatial_texture_downscaler", {"sizes": [10, 40], "budget": 20}, selected=[10.0], image_written=False)
        check("ultra_low_latency", "codec_h266_speedmaster", {"codec": "h266"}, accepted=True, encoded=False, codec_available=False)
        check("ultra_low_latency", "intra_frame_optimizer", {"changed_pixels": 25, "total_pixels": 100}, ratio=0.25, encoded=False)
        check("ultra_low_latency", "dynamic_quantizer", {"detail": 90}, reduced=True, encoded=False)
        check("ultra_low_latency", "hardware_acceleration_link", {"tasks": ["flux"]}, queued=["flux"], gpu_used=False)
        check("ultra_low_latency", "adaptive_bitrate_shifter", {"bitrate": 800, "network": "faible"}, bitrate=800, suggested=400, shifted=False)
        check("ultra_low_latency", "packet_loss_concealer", {"packets_received": 8, "packets_expected": 10}, missing_packets=2, plan="hold_last", concealed=False, packets_captured=False)
        check("ultra_low_latency", "udp_fast_route", {"transport": "udp"}, accepted=True, routed=False, socket_opened=False)
        check("ultra_low_latency", "keyframe_interval_tuner", {"interval": 30}, interval=30, applied=False)
        check("ultra_low_latency", "thermal_throttle_guard", {"celsius": 81}, hot=True, load_percent=50, sensor_read=False, hardware_changed=False)
        check("ultra_low_latency", "global_edge_cache_router", {"regions": ["paris", "dakar"]}, region="paris", routed=False, cached=False)
        catalog = [agent for item in list_super_agents() for agent in item["agents"]]
        self.assertEqual(len(catalog), 50)

    def test_unknown_agent_fails(self) -> None:
        missing = run_agent("fusion_multi_flux", "not_in_group", {})
        self.assertEqual(missing["status"], "FAILED")
        self.assertEqual(list_agents("missing"), [])


if __name__ == "__main__":
    unittest.main()
