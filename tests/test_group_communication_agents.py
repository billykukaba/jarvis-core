"""Communication pole. Five super-intelligences reuse the existing chat, live, and meeting catalogs."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.group_communication.registry import list_super_agents, run_agent


class GroupCommunicationTests(unittest.TestCase):
    def test_five_supers_stay_outside_the_kernel_catalog(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertEqual(len(supers), 5)
        self.assertEqual(len(identifiers), 50)
        self.assertEqual(len(set(identifiers)), 50)
        self.assertEqual(len(catalog), 20)
        self.assertTrue(catalog.isdisjoint(identifiers))

    def test_each_role_does_its_local_job(self) -> None:
        seen: list[str] = []

        def check(super_id: str, slot: str, payload: dict, **expected: object) -> None:
            result = run_agent(super_id, slot, payload)
            self.assertFalse(result["external_execution"], slot)
            self.assertEqual(result["status"], expected.get("status", "COMPLETED"), slot)
            for key, value in expected.items():
                if key == "status":
                    continue
                self.assertEqual(result["result"].get(key), value, slot)
            seen.append(slot)

        check("com_chat", "com_message_intelligence", {"text": "bonjour ?"}, kind="question", priority="normal", sent=False)
        check("com_chat", "com_chat_memory", {"chat_id": "c1", "messages": [{"chat_id": "c1", "text": "bonjour"}, {"chat_id": "c2", "text": "secret"}]}, messages=["bonjour"], disk_touched=False)
        check("com_chat", "com_smart_reply", {"text": "bonjour"}, draft="bonjour", suggestions=["bonjour", "Bien noté. bonjour", "D'accord. bonjour"], sent=False)
        check("com_chat", "com_auto_response", {"authorized": True, "text": "bonjour"}, draft="bonjour", sent=False)
        check("com_chat", "com_conversation_summary", {"messages": ["bonjour", "ada"]}, summary="bonjour | ada", count=2, sent=False, model_used=False)
        check("com_chat", "com_conversation_search", {"key": "theme", "facts": {"theme": "dark"}}, value="dark", found=True, searched=False)
        check("com_chat", "com_message_translation", {"lines": ["hello"], "glossary": {"hello": "bonjour"}}, lines=["bonjour"], model_used=False, sent=False)
        check("com_chat", "com_voice_messages", {"transcript": "bonjour"}, text="bonjour", transcript_produced=True, audio_written=False)
        check("com_chat", "com_media_intelligence", {"kind": "image", "caption": "ada"}, kind="image", understood=True, image_analyzed=False)
        check("com_chat", "com_chat_assistant", {"text": "bonjour"}, ready=True, sent=False, second_brain=False)

        check("com_live", "com_live_engine", {"clocks_ms": [10, 30]}, holds_ms=[20.0, 0.0], synced=False, audio_written=False)
        check("com_live", "com_multi_stream", {"streams": ["a", "b"]}, order=["a", "b"], stitched=False, frames_rendered=False)
        check("com_live", "com_host_management", {"disconnected": True, "successor": "beau"}, successor="beau", ready=True, switched=False)
        check("com_live", "com_stream_routing", {"viewers": ["ada", "beau"]}, targets=2, sent=False, distributed=False)
        check("com_live", "com_live_moderation", {"decision": "masquer", "streams": ["s1"]}, accepted=True, executed=False, accounts_changed=False)
        check("com_live", "com_live_interaction", {"text": "bravo"}, mood="positif", mapped=True, model_used=False)
        check("com_live", "com_live_clips", {"duration_s": 40}, clip_s=30, clip_written=False)
        check("com_live", "com_live_analytics", {"scores": [3, 3]}, total=6.0, effect="pulse", animation_played=False, sensed=False)
        check("com_live", "com_live_translation", {"lines": ["hello"], "glossary": {"hello": "bonjour"}}, lines=["bonjour"], live_started=False, model_used=False)
        check("com_live", "com_live_recovery", {"packets_received": 1, "packets_expected": 3}, missing_packets=2, plan="hold_last", concealed=False, computed=True)

        check("com_spatial", "com_3d_audio", {"x": 3, "y": 4}, distance=5.0, pan=0.6, volume=0.166667, computed=True, audio_processed=False)
        check("com_spatial", "com_hrtf", {"azimuth": 0}, left=0.5, right=0.5, audio_written=False)
        check("com_spatial", "com_spatial_voice", {"levels": [0.4, 0.4]}, level=0.8, clipped=False, audio_written=False)
        check("com_spatial", "com_virtual_room", {"size": "medium"}, reverb_ms=40.0, accepted=True, audio_written=False)
        check("com_spatial", "com_spatial_video", {"viewer": "ada", "names": ["ada", "beau"]}, view=["beau"], frames_rendered=False)
        check("com_spatial", "com_avatar_placement", {"names": ["ada", "beau"]}, seats=2, rendered=False)
        check("com_spatial", "com_proximity_audio", {"distance": 1}, near=True, gain=1.5, boost_applied=False, computed=True)
        check("com_spatial", "com_head_tracking", {"yaw": -20}, side="left", tracked=False, samples_taken=False)
        check("com_spatial", "com_shared_objects", {"x": 1, "y": 2, "z": 3}, point={"x": 1.0, "y": 2.0, "z": 3.0}, synced=False)
        check("com_spatial", "com_spatial_sync", {"position": 1, "velocity": 2, "dt": 0.5}, next=2.0, step_computed=True, simulated=False)

        check("com_collaboration", "com_shared_canvas", {"strokes": [1, 2]}, count=2, vector_written=False)
        check("com_collaboration", "com_multi_cursor", {"cursors": [{"id": "ada", "x": 1, "y": 2}]}, points=[{"id": "ada", "x": 1.0, "y": 2.0}], tracked_live=False)
        check("com_collaboration", "com_shared_documents", {"local_layers": ["a"], "remote_layers": ["b"]}, only_local=["a"], only_remote=["b"], bytes_sent=False)
        check("com_collaboration", "com_shared_code", {"source": "def task():\n    return 1\n"}, valid=True, executed=False, streamed=False)
        check("com_collaboration", "com_screen_sharing", {"fps": 30}, fps=30, accepted=True, captured=False, frames_written=False)
        check("com_collaboration", "com_whiteboard", {"sketch": "carre"}, shape="rectangle", recognized=True, image_read=False)
        check("com_collaboration", "com_permissions", {"user": "ada", "editors": ["ada"]}, can_edit=True, can_view=True, granted=False)
        check("com_collaboration", "com_crdt", {"left": "a", "right": "b", "rule": "local"}, chosen="a", merged=False, written=False)
        check("com_collaboration", "com_collaboration_memory", {"authorized": ["theme"], "context": {"theme": "dark", "secret": "1"}}, context={"theme": "dark"}, disk_touched=False)
        check("com_collaboration", "com_session_recovery", {"received": 2, "expected": 5}, remaining=3, resumed=False, bytes_sent=False)

        check("com_meeting", "com_voice_diarization", {"text": "Ada: bonjour\nBeau: salut"}, turns=[{"speaker": "Ada", "text": "bonjour"}, {"speaker": "Beau", "text": "salut"}], speakers_detected=True, audio_read=False)
        check("com_meeting", "com_transcription", {"transcript": "bonjour"}, text="bonjour", transcript_produced=True, latency_guarantee=False)
        check("com_meeting", "com_meeting_summary", {"lines": ["bonjour", "ada"]}, summary="bonjour | ada", exported=False, model_used=False)
        check("com_meeting", "com_meeting_decisions", {"text": "on decide"}, decisions=["decide"], stored_external=False)
        check("com_meeting", "com_action_items", {"text": "action: ouvrir | ada | demain"}, tasks=[{"title": "ouvrir", "owner": "ada", "due": "demain"}], exported=False)
        check("com_meeting", "com_speaker_analytics", {"text": "merci"}, tone="engage", analyzed=True, model_used=False)
        check("com_meeting", "com_meeting_topics", {"text": "alpha\n\nbeta"}, segments=["alpha", "beta"], topics_inferred=False)
        check("com_meeting", "com_meeting_subtitles", {"text": "bonjour"}, captions="bonjour", burned_in=False, live=False)
        check("com_meeting", "com_meeting_memory", {"chat_id": "m1", "messages": [{"chat_id": "m1", "text": "accord"}]}, messages=["accord"], disk_touched=False)
        check("com_meeting", "com_task_export", {"authorized": True, "tasks": ["ouvrir"]}, tasks=["ouvrir"], exported=False, sent=False)

        self.assertEqual(len(seen), 50)

    def test_closed_actions_stay_unexecuted(self) -> None:
        reply = run_agent("com_chat", "com_auto_response", {"text": "bonjour"})
        self.assertEqual(reply["status"], "BLOCKED")
        self.assertFalse(reply["result"]["sent"])
        exported = run_agent("com_meeting", "com_task_export", {"tasks": ["ouvrir"]})
        self.assertEqual(exported["status"], "BLOCKED")
        self.assertFalse(exported["result"]["exported"])
        screen = run_agent("com_collaboration", "com_screen_sharing", {"fps": 30})
        self.assertFalse(screen["result"]["captured"])
        self.assertFalse(screen["result"]["frames_written"])
        banned = run_agent("com_live", "com_live_moderation", {"decision": "bannir", "streams": ["s1"]})
        self.assertFalse(banned["result"]["accepted"])
        self.assertFalse(banned["result"]["executed"])
        self.assertFalse(banned["result"]["accounts_changed"])
        host = run_agent("com_live", "com_host_management", {"successor": "beau"})
        self.assertFalse(host["result"]["ready"])
        self.assertFalse(host["result"]["switched"])
