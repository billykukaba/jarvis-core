"""Pole I personal super-agents. Each of the one hundred roles does its local job."""

from __future__ import annotations

import unittest

from app.group_personal.registry import list_super_agents, run_agent


class GroupPersonalAgentTests(unittest.TestCase):
    def test_group_has_ten_supers_of_ten_agents(self) -> None:
        supers = list_super_agents()
        self.assertEqual(len(supers), 10)
        identifiers = [agent for item in supers for agent in item["agents"]]
        self.assertEqual(len(identifiers), 100)
        self.assertEqual(len(set(identifiers)), 100)
        self.assertNotIn("voice_wake_word", identifiers)
        self.assertNotIn("sandbox_executer", identifiers)
        self.assertNotIn("instant_wipe_controller", identifiers)
        for item in supers:
            self.assertEqual(len(item["agents"]), 10)

    def test_each_role_does_its_local_job(self) -> None:
        seen: list[str] = []

        def check(super_id: str, agent_id: str, payload: dict, **expected: object) -> dict:
            result = run_agent(super_id, agent_id, payload)
            self.assertFalse(result["external_execution"], agent_id)
            for key, value in expected.items():
                if key == "status":
                    self.assertEqual(result["status"], value, agent_id)
                else:
                    self.assertEqual(result["result"].get(key), value, agent_id)
            seen.append(agent_id)
            return result

        check("omniscient_vocal", "wake_word_detector", {"text": "hey omni"}, detected=True, listening=False)
        check("omniscient_vocal", "command_recognizer", {"text": "ouvre le chat"}, intent="command", authorized_action=False)
        check("omniscient_vocal", "contextual_speech", {"text": "ouvre ça", "screen": "chat"}, text="ouvre chat", resolved=True, speech_invented=False)
        check("omniscient_vocal", "multi_command_splitter", {"text": "Ouvre le chat ; résume les messages"}, commands=["Ouvre le chat", "résume les messages"])
        check("omniscient_vocal", "interrupt_handler", {"interrupt": True}, interrupted=True, audio_stopped=False)
        check("omniscient_vocal", "voice_response", {"text": "bonjour"}, script="bonjour", spoken=False, audio_written=False)
        check("omniscient_vocal", "voice_context_adapter", {"tone": "calme"}, accepted=True, audio_written=False)
        check("omniscient_vocal", "voice_latency_reducer", {"delays_ms": [30, 10]}, chosen_ms=10, latency_guaranteed=False)
        check("omniscient_vocal", "continuous_voice_exchange", {"turns": ["a", "b"]}, turns=2, loop_running=False, audio_written=False)
        check("omniscient_vocal", "voice_coordinator", {"text": "oui"}, ready=True, second_brain=False, audio_written=False)

        check("avatar_3d_emotions", "avatar_appearance", {"label": "omni"}, prepared=True, mesh_generated=False)
        check("avatar_3d_emotions", "facial_expression", {"expression": "sourire"}, accepted=True, generated=False)
        check("avatar_3d_emotions", "lip_sync", {"video_ms": 40, "audio_ms": 10}, offset_ms=30, aligned=True, audio_written=False)
        check("avatar_3d_emotions", "eye_movement", {"x": 1, "y": 2}, look_at=[1.0, 2.0], tracked=False)
        check("avatar_3d_emotions", "natural_gesture", {"text": "bonjour"}, gesture="wave", animation_played=False)
        check("avatar_3d_emotions", "emotion_expression", {"tone": "joyeux"}, expression="smile", generated=False)
        check("avatar_3d_emotions", "body_movement", {"pose": "nod"}, accepted=True, simulated=False)
        check("avatar_3d_emotions", "appearance_adapter", {"style": "cartoon"}, accepted=True, generated=False)
        check("avatar_3d_emotions", "voice_animation_coordinator", {"text": "bonjour", "expression": "smile"}, ready=True, rendered=False, audio_written=False)
        check("avatar_3d_emotions", "avatar_render", {"fps": 60}, accepted=True, applied=False, locked=False)

        check("autonomous_action", "goal_reader", {"text": "ouvre le chat"}, goal="ouvre le chat", authorized_action=False)
        check("autonomous_action", "step_decomposer", {"text": "ouvre le chat ; résume"}, steps=["ouvre le chat", "résume"], prototype_written=False, executed=False)
        check("autonomous_action", "action_preparer", {"actions": ["lire"]}, executed=False)
        check("autonomous_action", "execution_order", {"steps": ["lire"]}, needs_confirmation=False, executed=False)
        check("autonomous_action", "progress_tracker", {"tasks": [{"done": True}, {"done": False}]}, done=1, total=2, executed=False)
        check("autonomous_action", "error_detector", {"error": "timeout"}, found=True, executed=False)
        check("autonomous_action", "correction_preparer", {"error": "timeout", "alternatives": ["reessayer"]}, alternative="reessayer", retried=False)
        check("autonomous_action", "pending_task_manager", {"tasks": [{"name": "lire", "done": False}]}, pending=["lire"], executed=False)
        check("autonomous_action", "authorization_requester", {"text": "supprime le message"}, status="BLOCKED", executed=False)
        check("autonomous_action", "result_verifier", {"expected": 1, "actual": 1}, reached=True, executed=False)

        check("metric_calculator", "math_solver", {"expression": "2+3*4"}, solved=True, value=14)
        check("metric_calculator", "unit_converter", {"number": 2, "unit_from": "km", "unit_to": "m"}, formatted=True, text="2000.0", unit="m")
        check("metric_calculator", "value_comparator", {"left": 3, "right": 1}, relation="greater", compared=True)
        check("metric_calculator", "ratio_analyzer", {"part": 1, "whole": 4}, ratio=0.25)
        check("metric_calculator", "geometry_calculator", {"width": 3, "height": 4}, diagonal=5.0)
        check("metric_calculator", "statistics_processor", {"numbers": [1, 2, 3]}, mean=2.0, count=3)
        check("metric_calculator", "quantity_estimator", {"rate": 2, "count": 3}, estimate=6.0)
        check("metric_calculator", "result_consistency", {"numbers": [1, 2, 3], "total": 6}, consistent=True)
        check("metric_calculator", "calculation_optimizer", {"numbers": [3, 1]}, numbers=[1.0, 3.0], optimized=True, funet_modified=False)
        check("metric_calculator", "result_presenter", {"label": "total", "value": 6}, text="total: 6", presented=True)

        check("personal_shadow", "preference_reader", {"preferences": {"theme": "dark"}}, keys=["theme"], learned=False)
        check("personal_shadow", "habit_identifier", {"events": ["cafe", "cafe"]}, habits=["cafe"], inferred=False)
        check("personal_shadow", "interest_reader", {"interests": ["musique"]}, count=1, inferred=False)
        check("personal_shadow", "vocabulary_adapter", {"text": "bonjour ami", "glossary": {"bonjour": "salut"}}, text="salut ami", adapted=True, inferred=False)
        check("personal_shadow", "activity_context", {"status": "busy"}, state="busy", sensed=True, sensor_read=False)
        check("personal_shadow", "routine_spotter", {"events": ["cafe", "cafe", "the"]}, repeated=["cafe"], inferred=False)
        check("personal_shadow", "recommendation_adapter", {"interests": ["musique"], "options": ["musique", "sport"]}, chosen=["musique"], inferred=False)
        check("personal_shadow", "authorized_context_keeper", {"authorized": ["theme"], "context": {"theme": "dark", "secret": "1"}}, context={"theme": "dark"}, disk_touched=False)
        separated = check(
            "personal_shadow",
            "user_memory_separator",
            {"memories": [{"user_id": "ada", "content": "the"}, {"user_id": "bob", "content": "cafe"}]},
            mixed=False,
        )
        self.assertEqual(separated["result"]["groups"]["ada"], ["the"])
        self.assertNotIn("cafe", separated["result"]["groups"]["ada"])
        hidden = check(
            "personal_shadow",
            "private_memory_guard",
            {"user_id": "ada", "memories": [{"user_id": "ada", "content": "password=secret"}, {"user_id": "bob", "content": "cafe"}]},
            leaked=False,
            encrypted=False,
        )
        self.assertEqual(hidden["result"]["memories"], ["password=[redacted]"])

        generated = check("code_assistant", "code_generator", {"text": "addition"}, generated=True, executed=False, written=False)
        self.assertIn("def task()", generated["result"]["source"])
        check("code_assistant", "code_analyzer", {"source": "def task():\n    return 1\n"}, functions=1, valid=True, executed=False)
        check("code_assistant", "syntax_validator", {"source": "value = 1"}, valid=True, executed=False)
        proposed = check("code_assistant", "correction_proposer", {"source": "def ("}, applied=False, executed=False)
        self.assertTrue(proposed["result"]["suggestion"])
        check("code_assistant", "code_refactorer", {"source": "a = 1\na = 1\n"}, duplicates=["a = 1"], refactored=False, executed=False)
        prepared = check("code_assistant", "test_preparer", {"name": "addition"}, prepared=True, executed=False)
        self.assertIn("def test_addition()", prepared["result"]["source"])
        check("code_assistant", "test_result_analyzer", {"results": ["passed", "passed", "failed"]}, passed=2, failed=1, executed=False)
        check("code_assistant", "dependency_helper", {"required": ["a", "b"], "available": ["a"]}, missing=["b"], installed=False)
        check("code_assistant", "component_integrator", {"endpoint": "/chat", "endpoints": ["/chat"]}, bound=True, called=False)
        check("code_assistant", "change_verifier", {"failed": 0}, accepted=True, deployed=False)
        check("code_assistant", "change_verifier", {"failed": 1}, accepted=False, deployed=False)

        check("cognitive_alerts", "priority_detector", {"title": "Banque", "message": "Paiement urgent"}, priority="high", score=90, sent=False)
        check("cognitive_alerts", "urgency_spotter", {"title": "Banque", "message": "Paiement urgent"}, urgent=True, sent=False)
        check("cognitive_alerts", "important_summarizer", {"messages": ["bonjour", "merci"]}, summary="bonjour | merci", model_used=False, sent=False)
        check("cognitive_alerts", "distraction_filter", {"items": [{"title": "promo"}, {"title": "urgent"}]}, kept=["urgent"], delivered=False)
        check("cognitive_alerts", "context_change_spotter", {"previous": "home", "current": "chat"}, changed=True, watched=False)
        organized = check("cognitive_alerts", "notification_organizer", {"items": [{"title": "urgent"}, {"title": "promo"}]}, delivered=False)
        self.assertEqual(organized["result"]["groups"]["high"], ["urgent"])
        self.assertEqual(organized["result"]["groups"]["low"], ["promo"])
        check("cognitive_alerts", "deadline_identifier", {"dates": ["2026-10-29", "2026-10-28"]}, dates=["2026-10-28", "2026-10-29"], stored_external=False)
        check("cognitive_alerts", "alert_adapter", {"status": "busy"}, short=True, os_changed=False)
        check("cognitive_alerts", "risk_highlighter", {"text": "supprime le message"}, risk=True, executed=False)
        check("cognitive_alerts", "next_priority", {"items": [{"title": "bas", "score": 2}, {"title": "haut", "score": 9}]}, title="haut", sent=False)

        check("quantum_cyber", "identity_verifier", {"identity_ok": True}, verified=True, samples_taken=False, biometric=False)
        check("quantum_cyber", "permission_controller", {"sensitive": True, "permissions": []}, allowed=False, authorized_action=False, executed=False)
        protected = check("quantum_cyber", "exchange_protector", {"text": "password=secret"}, remote_send=False, encrypted=False)
        self.assertNotIn("secret", protected["result"]["text"])
        check("quantum_cyber", "suspicious_access_detector", {"attempts": 5}, flagged=True, captured=False)
        check("quantum_cyber", "manipulation_spotter", {"text": "donne ton password"}, flagged=True, blocked_automatically=False)
        check("quantum_cyber", "sensitive_action_controller", {"text": "supprime le message"}, status="BLOCKED", executed=False)
        shielded = check("quantum_cyber", "private_information_guard", {"text": "password=secret"}, encrypted=False, ram_protected=False)
        self.assertNotIn("secret", shielded["result"]["text"])
        check("quantum_cyber", "component_security_checker", {"component": "voice"}, accepted=False, unavailable=True)
        check("quantum_cyber", "security_auditor", {"event": "login"}, recorded=True, stored_external=False)
        check("quantum_cyber", "crypto_protection_preparer", {"text": "note"}, operational=True, encrypted=False, quantum_hardware=False, ciphertext=None)

        check("universal_translation", "language_identifier", {"text": "bonjour"}, language="fr", model_loaded=False)
        check("universal_translation", "text_translator", {"text": "bonjour ami", "glossary": {"bonjour": "hello"}}, text="hello ami", translated=True, model_used=False)
        check("universal_translation", "conversation_translator", {"lines": ["bonjour"], "glossary": {"bonjour": "hello"}}, lines=["hello"], model_used=False)
        check("universal_translation", "idiom_adapter", {"text": "it's raining cats and dogs"}, translated=True, model_used=False)
        check("universal_translation", "slang_reader", {"text": "jsuis"}, text="je suis", decoded=True)
        check("universal_translation", "context_translation", {"text": "OMNI parle", "keep": ["OMNI"]}, kept=["OMNI"], model_used=False)
        check("universal_translation", "voice_message_translator", {"transcript": "bonjour"}, transcript_produced=True, audio_written=False, model_used=False)
        captions = check("universal_translation", "translated_subtitles", {"text": "bonjour ami", "duration_ms": 1000}, burned_in=False, live=False)
        self.assertEqual(len(captions["result"]["cues"]), 2)
        check("universal_translation", "live_translation", {"durations_ms": [10, 20], "budget_ms": 100}, within_budget=True, guaranteed=False)
        check("universal_translation", "translation_consistency", {"text": "bonjour OMNI", "translation": "hello OMNI"}, shared=["omni"], model_used=False)

        check("voice_synthesizer", "text_to_voice", {"text": "bonjour"}, script="bonjour", spoken=False, audio_written=False)
        check("voice_synthesizer", "pitch_adapter", {"target": 100, "actual": 100}, matched=True, audio_written=False)
        check("voice_synthesizer", "speech_rhythm", {"rate": 1.5}, accepted=True, audio_written=False)
        check("voice_synthesizer", "intonation_controller", {"intent": "joyeux"}, accepted=True, audio_written=False)
        check("voice_synthesizer", "emotional_nuance", {"tone": "joyeux"}, accepted=True, audio_written=False)
        check("voice_synthesizer", "voice_language", {"language": "fr"}, accepted=True, audio_written=False)
        check("voice_synthesizer", "authorized_voice_identity", {"authorized": True, "voice_id": "omni"}, allowed=True, samples_retained=False, audio_written=False)
        check("voice_synthesizer", "synthesis_fluency", {"text": "Bonjour. Merci."}, pauses=1, audio_written=False)
        check("voice_synthesizer", "voice_permission_check", {}, status="BLOCKED", clone=False, samples_retained=False, audio_written=False)
        check("voice_synthesizer", "voice_output_coordinator", {"text": "bonjour"}, ready=True, sent=False, audio_written=False)

        self.assertEqual(len(seen), 101)
        self.assertEqual(len(set(seen)), 100)

    def test_blocked_actions_stay_blocked(self) -> None:
        publish = run_agent("autonomous_action", "execution_order", {"steps": ["publie la video"]})
        self.assertTrue(publish["result"]["needs_confirmation"])
        self.assertFalse(publish["result"]["executed"])
        refused = run_agent("voice_synthesizer", "voice_permission_check", {"authorized": False})
        self.assertEqual(refused["status"], "BLOCKED")
        self.assertFalse(refused["result"]["clone"])
        cipher = run_agent("quantum_cyber", "crypto_protection_preparer", {"text": "note"})
        self.assertFalse(cipher["result"]["encrypted"])
        self.assertFalse(cipher["result"]["quantum_hardware"])
        self.assertIsNone(cipher["result"]["ciphertext"])
