"""Personal-intelligence pole. Ten super-intelligences reuse the existing personal modules."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.group_personal.registry import list_super_agents as personal_supers
from app.group_personal_ia.registry import list_super_agents, run_agent


def setUpModule() -> None:
    import tempfile
    from pathlib import Path

    from app.cognitive_super_core.memory_hub import bind_central_memory
    from app.memory.memory_engine import MemoryEngine

    bind_central_memory(MemoryEngine(Path(tempfile.mkdtemp()) / "memories.json"))


class GroupPersonalIaTests(unittest.TestCase):
    def test_ten_supers_stay_outside_existing_catalogs(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        personal = {agent for item in personal_supers() for agent in item["agents"]}
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertEqual(len(supers), 10)
        self.assertEqual(len(identifiers), 126)
        self.assertEqual(len(set(identifiers)), 126)
        self.assertTrue(personal.isdisjoint(identifiers))
        self.assertEqual(len(catalog), 20)
        self.assertTrue(catalog.isdisjoint(identifiers))

    def test_each_role_does_its_local_job(self) -> None:
        seen: list[str] = []

        def check(super_id: str, slot: str, payload: dict, **expected: object) -> dict:
            result = run_agent(super_id, slot, payload)
            self.assertFalse(result["external_execution"], slot)
            self.assertEqual(result["status"], expected.get("status", "COMPLETED"), slot)
            for key, value in expected.items():
                if key == "status":
                    continue
                self.assertEqual(result["result"].get(key), value, slot)
            seen.append(slot)
            return result

        check("pia_shadow", "habit_intelligence", {"events": ["cafe", "cafe"]}, habits=["cafe"], inferred=False)
        check("pia_shadow", "interest_intelligence", {"interests": ["musique"]}, interests=["musique"], count=1, inferred=False)
        check("pia_shadow", "social_circle", {"authorized": ["ami"], "relations": [{"kind": "ami"}, {"kind": "inconnu"}]}, count=1, inferred=False, is_the_person=False)
        check("pia_shadow", "vocabulary_profile", {"text": "bjr", "glossary": {"bjr": "bonjour"}}, text="bonjour", adapted=True, inferred=False)
        check("pia_shadow", "personality_profile", {"style": "chaleureux"}, style="chaleureux", accepted=True, inferred=False, is_the_person=False)
        check("pia_shadow", "lifestyle_context", {"authorized": ["theme"], "context": {"theme": "dark", "secret": "1"}}, context={"theme": "dark"}, disk_touched=False)
        check("pia_shadow", "preference_engine", {"action": "lire", "charter": []}, allowed=True, executed=False, learned=False)
        check("pia_shadow", "routine_engine", {"events": ["cafe", "cafe"], "routines": ["matin"]}, repeated=["cafe"], planned=["matin"], executed=False)
        check("pia_shadow", "personal_pattern_detector", {"events": ["cafe", "cafe"]}, repeated=["cafe"], inferred=False)
        check("pia_shadow", "digital_twin", {"preferences": {"theme": "dark"}, "events": ["cafe"]}, keys=["theme"], habits=["cafe"], is_the_person=False, disk_touched=False, learned=False)
        check("pia_shadow", "user_communication_preference_learner", {"authorized": ["tone", "secret"], "preferences": {"tone": "amical", "secret": "1"}}, preferences={"tone": "amical"}, learned=False, applied=False, disk_touched=False)
        check("pia_shadow", "personality_profile_selector", {"situation": "accueil"}, style="chaleureux", accepted=True, inferred=False, is_the_person=False)
        check("pia_shadow", "personality_consistency_guard", {"profile": "chaleureux", "current": "chaleureux"}, profile="chaleureux", current="chaleureux", consistent=True, changed=False, is_the_person=False)
        check("pia_shadow", "user_control_preference_manager", {"action": "lire", "preferences": {"suggestions": False, "automation": False}}, allowed=True, suggestions_offered=False, automated=False, executed=False, learned=False)

        check("pia_memory", "episodic_memory", {"user_id": "ada-epi", "content": "note"}, stored=True, kind="episodic", disk_touched=False, user_separated=True)
        check("pia_memory", "semantic_memory", {"user_id": "ada-sem", "content": "fait"}, stored=True, kind="semantic", disk_touched=False)
        check("pia_memory", "procedural_memory", {"user_id": "ada-pro", "content": "etape"}, stored=True, kind="procedural", disk_touched=False)
        check("pia_memory", "autobiographical_memory", {"user_id": "ada-bio", "content": "souvenir"}, stored=True, kind="autobiographical", disk_touched=False)
        check("pia_memory", "working_memory", {"user_id": "ada-work", "content": "tache"}, stored=True, kind="working", disk_touched=False)
        genome = check("pia_memory", "memory_genome", {"user_id": "ada-epi"}, count=1, disk_touched=False, user_separated=True)
        self.assertIn("episodic", genome["result"]["kinds"])
        check("pia_memory", "memory_time_machine", {"user_id": "ada-time", "entries": [{"content": "a", "timestamp": "2020"}, {"content": "b", "timestamp": "2021"}]}, found=True, order=["2020", "2021"], invented=False, disk_touched=False)
        check("pia_memory", "memory_contradiction", {"user_id": "ada-contra", "subject": "ada", "predicate": "boit", "previous": "the", "current": "cafe"}, memory_status="CONFLICTING", overwritten=False, disk_touched=False)
        check("pia_memory", "memory_forgetting", {"kind": "semantic", "content": "ancien", "importance": 0.1, "status": "OUTDATED"}, decision="review", deleted=False, disk_touched=False)
        check("pia_memory", "memory_provenance", {"content": "note", "source": "note-utilisateur"}, source="note-utilisateur", disk_touched=False)
        check("pia_memory", "memory_relevance_selector", {"authorized": True, "user_id": "ada-rel", "task": "pluie", "memories": [{"content": "pluie au salon"}, {"content": "pluie secrete", "sensitive": True}, {"content": "cuisine"}]}, selected=["pluie au salon"], disk_touched=False, leaked=False)
        check("pia_memory", "memory_confidence_tracker", {"authorized": True, "user_id": "ada-conf", "memory_id": "m-conf", "content": "note", "confidence": 0.8}, confidence=0.8, confidence_is_not_truth=True, disk_touched=False)
        check("pia_memory", "memory_expiration_manager", {"kind": "semantic", "content": "session", "importance": 0.5, "expires_at": "2020-01-01"}, decision="archive", expires=True, deleted=False, disk_touched=False)
        check("pia_memory", "memory_correction_manager", {"authorized": True, "user_id": "ada-corr", "subject": "ada", "predicate": "boit", "previous": "the", "current": "cafe", "source": "utilisateur"}, memory_status="OUTDATED", resolution="contextual_replacement_requested", source="utilisateur", corrected=True, overwritten=False, deleted=False, disk_touched=False)
        check("pia_memory", "memory_conflict_analyzer", {"memories": [{"subject": "ada", "predicate": "boit", "object": "the"}, {"subject": "ada", "predicate": "boit", "object": "cafe"}]}, conflicts=[{"subject": "ada", "predicate": "boit", "resolution": "needs_clarification"}], detected=True, overwritten=False, disk_touched=False)
        check("pia_memory", "task_continuity_manager", {"authorized": True, "user_id": "ada-cont", "mission_id": "m1", "state": {"step": "lire"}}, state={"step": "lire"}, prepared=True, resumed=False, executed=False, disk_touched=False)
        check("pia_memory", "user_memory_permission_guard", {"authorized": True, "user_id": "ada", "memories": [{"user_id": "ada", "content": "note"}, {"user_id": "beau", "content": "secret"}]}, memories=["note"], permitted=True, leaked=False, encrypted=False)
        check("pia_memory", "cross_session_context_builder", {"authorized": True, "authorized_sessions": ["s1"], "keys": ["theme"], "sessions": [{"session_id": "s1", "context": {"theme": "dark", "secret": "1"}}, {"session_id": "s2", "context": {"theme": "x"}}]}, sessions=[{"session_id": "s1", "context": {"theme": "dark"}}], disk_touched=False, leaked=False)
        check("pia_memory", "memory_utility_evaluator", {"authorized": True, "user_id": "ada-util", "task": "pluie", "memories": [{"content": "pluie au salon", "importance": 0.9}, {"content": "cuisine", "importance": 0.2}]}, utilities=[{"content": "pluie au salon", "utility": 0.9}], measured=True, learned=False, disk_touched=False)
        check("pia_memory", "memory_integrity_auditor", {"authorized": True, "memories": [{"user_id": "ada", "content": "note", "source": "bulletin"}]}, intact=True, missing=[], disk_touched=False, leaked=False)

        check("pia_emotion", "emotion_recognition", {"tone": "joyeux"}, expression="smile", generated=False)
        check("pia_emotion", "mood_estimation", {"text": "merci"}, label="positive", certainty=False, diagnosis=False, sensor_read=False)
        check("pia_emotion", "voice_emotion", {"volume": 0.9}, labels=["loud"], measured=True, audio_read=False, certainty=False)
        check("pia_emotion", "facial_emotion", {"authorized": True, "interval_ms": 500}, camera_used=False, frames_rendered=False, diagnosis=False)
        check("pia_emotion", "text_emotion", {"text": "c'est nul"}, label="negative", certainty=False, diagnosis=False)
        check("pia_emotion", "context_emotion", {"text": "c'est nul", "context": "busy"}, label="negative", tone="calme", certainty=False, diagnosis=False)
        check("pia_emotion", "empathy_engine", {"text": "c'est nul"}, text="Je comprends. c'est nul", model_used=False, diagnosis=False)
        check("pia_emotion", "humor_engine", {"tone": "joyeux", "quip": "d'accord"}, text="d'accord", generated=False, model_used=False)
        check("pia_emotion", "emotional_response", {"tone": "joyeux", "text": "merci"}, expression="smile", label="positive", generated=False, diagnosis=False)
        check("pia_emotion", "emotional_regulation", {"tone": "colere", "text": ""}, tone="calme", audio_written=False, diagnosis=False)
        check("pia_emotion", "contextual_emotion_interpreter", {"text": "c'est nul", "context": "blague"}, label="negative", reading="ambigu", tone="calme", certainty=False, diagnosis=False)
        check("pia_emotion", "emotional_uncertainty_estimator", {"text": "merci"}, label="positive", uncertainty=0.6, certain=False, diagnosis=False)
        check("pia_emotion", "empathetic_response_evaluator", {"text": "c'est nul", "reply": "Je comprends. c'est nul"}, respectful=True, adapted=True, accepted=True, diagnosis=False, sent=False)

        check("pia_human", "cognitive_state", {"load": 0.2}, available=True, certainty=False, diagnosis=False, sensor_read=False)
        check("pia_human", "emotional_state", {"text": "merci"}, label="positive", certainty=False, diagnosis=False)
        check("pia_human", "attention_state", {"score": 0.8}, attentive=True, certainty=False, diagnosis=False)
        check("pia_human", "fatigue_state", {"markers": ["long_session"]}, noted=True, medical_advice=False, diagnosis=False)
        check("pia_human", "stress_state", {"text": "je suis pressé"}, noted=True, medical_advice=False, diagnosis=False)
        check("pia_human", "engagement_state", {"score": 0.9}, engaged=True, certainty=False, diagnosis=False)
        check("pia_human", "social_state", {"status": "busy"}, state="busy", sensor_read=False, diagnosis=False)
        check("pia_human", "voice_state", {"volume": 0.9}, labels=["loud"], audio_read=False, certainty=False)
        check("pia_human", "visual_state", {"authorized": True, "brightness": 0.2}, level="low", camera_used=False, diagnosis=False, certainty=False)
        check("pia_human", "unified_human_state", {"parts": {"cognitive": "available"}}, count=1, is_inner_state=False, diagnosis=False, sensor_read=False)
        check("pia_human", "user_overload_detector", {"load": 0.8}, overload=True, medical_advice=False, diagnosis=False, certainty=False, sensor_read=False)

        check("pia_vital", "rppg", {"authorized": True, "frames": [1, 2]}, frames=2, estimated=False, measured=False, camera_used=False, diagnosis=False)
        check("pia_vital", "heart_rate_estimator", {"authorized": True, "bpm": 72}, bpm=72.0, accepted=True, estimated=False, measured=False, diagnosis=False, medical_advice=False)
        check("pia_vital", "respiration_estimator", {"authorized": True, "rate": 16}, rate=16.0, accepted=True, estimated=False, measured=False, diagnosis=False)
        check("pia_vital", "signal_quality", {"authorized": True, "quality": 0.8}, usable=True, measured=False, diagnosis=False)
        check("pia_vital", "motion_compensation", {"authorized": True, "motion": 0.2}, usable=True, compensated=False, measured=False)
        check("pia_vital", "face_region_tracking", {"authorized": True, "region": [1, 2, 3, 4]}, region=[1, 2, 3, 4], tracked=False, camera_used=False)
        check("pia_vital", "temporal_signal_fusion", {"authorized": True, "values": [60, 80]}, mean=70.0, measured=False, diagnosis=False)
        check("pia_vital", "wellness_trend", {"authorized": True, "values": [1, 2, 3]}, direction="up", medical_advice=False, measured=False, diagnosis=False)
        check("pia_vital", "confidence_engine", {"authorized": True, "quality": 0.8}, confidence=0.8, confidence_is_not_truth=True, diagnosis=False)
        check("pia_vital", "consent_controller", {"authorized": True}, recorded=True, disk_touched=False, analysis_started=False)

        check("pia_voice", "wake_word", {"text": "hey omni"}, detected=True, listening=False)
        check("pia_voice", "vad", {"samples": [0, 0.2]}, speech=True, listening=False, audio_written=False)
        check("pia_voice", "stt", {"transcript": "bonjour"}, text="bonjour", transcript_produced=True, latency_guarantee=False)
        check("pia_voice", "phonetic_decoder", {"text": "jsuis"}, text="je suis", decoded=True)
        check("pia_voice", "acoustic_cleaner", {"samples": [1, 1, 1]}, removed=0, audio_written=False)
        check("pia_voice", "intent_extraction", {"text": "bonjour"}, intent="command", authorized_action=False)
        check("pia_voice", "spoken_command_splitter", {"text": "ouvre ; résume"}, commands=["ouvre", "résume"])
        check("pia_voice", "voice_interrupt", {"interrupt": True}, interrupted=True, audio_stopped=False)
        check("pia_voice", "streaming_audio", {"packets": [1, 2]}, packets=2, audio_written=False, bytes_written=False)
        check("pia_voice", "voice_latency_optimizer", {"delays_ms": [30, 10]}, chosen_ms=10, latency_guaranteed=False)

        check("pia_voice_identity", "voice_enrollment", {"authorized": True, "voice_id": "voix-1", "user_id": "ada-voice"}, voice_id="voix-1", allowed=True, samples_retained=False, audio_written=False)
        check("pia_voice_identity", "speaker_recognition", {"user_id": "ada-voice", "voice_id": "voix-1"}, matched=True, biometric=False, samples_retained=False, audio_read=False)
        check("pia_voice_identity", "voice_clone", {"authorized": True}, clone=False, allowed=True, audio_written=False, samples_retained=False)
        check("pia_voice_identity", "pitch_control", {"target": 100, "actual": 102, "tolerance": 5}, matched=True, difference=2.0, audio_written=False)
        check("pia_voice_identity", "prosody", {"rate": 1}, accepted=True, rate=1.0, audio_written=False)
        check("pia_voice_identity", "breathing", {"text": "Un. Deux."}, pauses=1, audio_written=False)
        check("pia_voice_identity", "emotion_voice", {"tone": "calme"}, tone="calme", accepted=True, audio_written=False)
        check("pia_voice_identity", "multilingual_voice", {"language": "fr"}, language="fr", accepted=True, audio_written=False)
        check("pia_voice_identity", "voice_security", {}, stored=False, encrypted=False, samples_retained=False)
        check("pia_voice_identity", "voice_provenance", {"source": "caller", "authorized": True}, source="caller", authorized=True, audio_written=False, samples_retained=False)

        check("pia_translator", "language_detection", {"text": "bonjour"}, language="fr", model_loaded=False)
        check("pia_translator", "translation", {"text": "hello", "glossary": {"hello": "bonjour"}}, text="bonjour", translated=True, model_used=False)
        check("pia_translator", "idiom_translation", {"text": "it's raining cats and dogs"}, text="il pleut très fort", translated=True, model_used=False)
        check("pia_translator", "slang_translation", {"text": "bjr"}, text="bonjour", decoded=True)
        check("pia_translator", "dialect_adaptation", {"dialect": "fr-ca"}, dialect="fr-ca", matched=True, model_used=False)
        check("pia_translator", "voice_translation", {"transcript": "bonjour"}, text="bonjour", transcript_produced=True, audio_written=False, model_used=False)
        check("pia_translator", "subtitle_translation", {"text": "un deux", "duration_ms": 1000}, cues=[{"word": "un", "at_ms": 0.0}, {"word": "deux", "at_ms": 500.0}], burned_in=False, live=False)
        check("pia_translator", "screen_translation", {"text": "hello", "glossary": {"hello": "bonjour"}}, text="bonjour", painted=False, screen_read=False)
        check("pia_translator", "offline_translation", {"word": "bonjour"}, gloss="hello", found=True, model_loaded=False)
        check("pia_translator", "live_translation_coordinator", {"durations_ms": [10], "budget_ms": 30}, total_ms=10, within_budget=True, live_started=False, guaranteed=False)

        check("pia_notifications", "notification_priority", {"items": [{"title": "urgent", "message": "x"}, {"title": "promo", "message": "y"}]}, groups={"high": ["urgent"], "normal": [], "low": ["promo"]}, delivered=False)
        check("pia_notifications", "notification_context", {"status": "busy"}, short=True, os_changed=False)
        check("pia_notifications", "notification_summary", {"messages": ["bonjour", "ada"]}, summary="bonjour | ada", sent=False, model_used=False)
        check("pia_notifications", "notification_bundling", {"items": [{"topic": "chat", "title": "ada"}, {"topic": "chat", "title": "beau"}]}, groups={"chat": ["ada", "beau"]}, delivered=False)
        check("pia_notifications", "notification_urgency", {"title": "urgent", "message": "maintenant"}, priority="high", urgent=True, sent=False)
        check("pia_notifications", "activity_awareness", {"status": "busy"}, state="busy", defer=True, sent=False, sensor_read=False)
        check("pia_notifications", "focus_filtering", {"items": [{"title": "promo", "message": ""}, {"title": "urgent", "message": ""}]}, kept=["urgent"], delivered=False)
        check("pia_notifications", "voice_reading", {"authorized": True, "text": "bonjour"}, script="bonjour", spoken=False, audio_written=False)
        check("pia_notifications", "cross_device_sync", {"read": True, "terminals": ["phone"]}, read=True, terminals=[{"name": "phone", "read": True}], synced_external=False)
        check("pia_notifications", "notification_learning", {"rejected": True}, rule="raise_threshold", learned=False)

        check("pia_writing", "grammar", {"text": "bonjour  ada"}, text="bonjour ada", rewritten=True, model_used=False)
        check("pia_writing", "spelling", {"text": "bjr ada"}, text="bonjour ada", decoded=True)
        check("pia_writing", "punctuation", {"text": "bonjour"}, text="bonjour.", changed=True, model_used=False)
        check("pia_writing", "rewrite", {"text": "bonjour  ada"}, text="bonjour ada", rewritten=True, model_used=False)
        check("pia_writing", "style", {"style": "professionnel", "text": "ada"}, text="Bonjour, ada", model_used=False, rewritten=False)
        check("pia_writing", "tone", {"tone": "amical", "text": "ada"}, text="Salut, ada", model_used=False, audio_written=False)
        check("pia_writing", "writing_translation", {"text": "hello", "glossary": {"hello": "bonjour"}}, text="bonjour", translated=True, model_used=False)
        check("pia_writing", "continue_writing", {"text": "bonjour", "ending": "suite"}, text="bonjour suite", continued=True, invented=False, model_used=False)
        check("pia_writing", "personal_vocabulary", {"text": "bjr", "glossary": {"bjr": "bonjour"}}, text="bonjour", adapted=True)
        check("pia_writing", "ghost_writing", {"text": "note courte"}, draft="note courte", sent=False, writing_copilot="not_connected")
        check("pia_writing", "tone_adaptation_engine", {"tone": "amical", "text": "ada"}, text="Salut, ada", fact_kept=True, model_used=False, audio_written=False)
        check("pia_writing", "accessibility_communication_adapter", {"need": "gros_texte", "text": "ada"}, text="ada", presentation="large", fact_kept=True, applied=False)
        check("pia_writing", "writing_typing_monitor", {"authorized": True, "surface": "phone", "text": "bonj"}, observed=True, partial="bonj", surface="phone", keyboard_connected=False, other_apps_read=False, applied=False, model_used=False)
        check("pia_writing", "writing_typing_errors", {"text": "helllo ada", "keep": ["ada"]}, flagged=["helllo"], applied=False, respected=True, model_used=False)
        check("pia_writing", "writing_context_correction", {"text": "omg ada", "keep": ["omg"], "corrections": {"omg": "oh"}}, text="omg ada", suggestions=[], applied=False, respected=True, model_used=False)
        check("pia_writing", "writing_sentence", {"style": "informel", "text": "salut ada"}, text="salut ada", suggestion="", changed=False, respected=True, applied=False, model_used=False)
        check("pia_writing", "writing_keyboard", {"authorized": True, "surface": "windows"}, accepted=True, surface="desktop", other_apps_read=False, applied=False, keyboard_connected=False, model_used=False)
        check("pia_writing", "writing_latency", {"partials": ["bon", "bon"], "before_ms": 3000, "after_ms": 100}, partials=["bon"], repeated=1, ratio=30, speed_claimed=False, measured=False, applied=False, model_used=False)

        self.assertEqual(len(seen), 126)
        self.assertEqual(run_agent("pia_shadow", "missing", {})["status"], "FAILED")

    def test_private_and_unconnected_work_stays_closed(self) -> None:
        heart = run_agent("pia_vital", "heart_rate_estimator", {"bpm": 72})
        self.assertEqual(heart["status"], "BLOCKED")
        self.assertFalse(heart["result"]["measured"])
        self.assertFalse(heart["result"]["diagnosis"])
        face = run_agent("pia_emotion", "facial_emotion", {})
        self.assertEqual(face["status"], "BLOCKED")
        self.assertFalse(face["result"]["camera_used"])
        visual = run_agent("pia_human", "visual_state", {"brightness": 0.2})
        self.assertEqual(visual["status"], "BLOCKED")
        self.assertFalse(visual["result"]["camera_used"])
        clone = run_agent("pia_voice_identity", "voice_clone", {})
        self.assertEqual(clone["status"], "BLOCKED")
        self.assertFalse(clone["result"]["clone"])
        reading = run_agent("pia_notifications", "voice_reading", {"text": "bonjour"})
        self.assertEqual(reading["status"], "BLOCKED")
        self.assertFalse(reading["result"]["spoken"])
        consent = run_agent("pia_vital", "consent_controller", {})
        self.assertEqual(consent["status"], "BLOCKED")
        self.assertFalse(consent["result"]["analysis_started"])
        shifted = run_agent("pia_shadow", "personality_consistency_guard", {"profile": "chaleureux", "current": "direct"})
        self.assertFalse(shifted["result"]["consistent"])
        self.assertFalse(shifted["result"]["changed"])
        self.assertFalse(shifted["result"]["is_the_person"])
        blocked = run_agent("pia_shadow", "preference_engine", {"action": "supprime", "charter": ["supprime"]})
        self.assertFalse(blocked["result"]["allowed"])
        self.assertFalse(blocked["result"]["executed"])
        guarded = run_agent("pia_memory", "user_memory_permission_guard", {"user_id": "ada", "memories": [{"user_id": "ada", "content": "note"}]})
        self.assertEqual(guarded["status"], "BLOCKED")
        self.assertFalse(guarded["result"]["accessed"])
        unproven = run_agent("pia_memory", "memory_correction_manager", {"authorized": True, "user_id": "ada-corr", "previous": "the", "current": "cafe"})
        self.assertEqual(unproven["status"], "BLOCKED")
        self.assertFalse(unproven["result"]["corrected"])
        self.assertFalse(unproven["result"]["overwritten"])
        other = run_agent("pia_memory", "memory_genome", {"user_id": "personne-absente"})
        self.assertEqual(other["result"]["count"], 0)
        self.assertFalse(other["result"]["disk_touched"])
