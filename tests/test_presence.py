"""Voice, avatar, and vision on the existing cycle, without invented sensors."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.continuity import forget
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.cognitive_super_core.presence import PresenceSession, engines
from app.memory.memory_engine import MemoryEngine


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


def _png(width: int, height: int, color: int) -> bytes:
    buffer = io.BytesIO()
    Image.new("L", (width, height), color=color).save(buffer, format="PNG")
    return buffer.getvalue()


class PresenceTests(unittest.TestCase):
    def test_speech_text_reaches_the_cycle_without_inventing_audio(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        session = PresenceSession(_core(path), "ada")
        status = engines()
        self.assertEqual(status["speech_recognition_connected"], status["installed"]["vosk_fr"])
        self.assertFalse(status["speech_synthesis_connected"])
        self.assertFalse(status["whisper_connected"])
        self.assertFalse(status["piper_connected"])
        self.assertFalse(status["olmo_connected"])
        started = session.start()
        self.assertEqual(started["state"], "LISTENING")
        quiet = session.activity([0.0, 0.0, 0.0])
        self.assertTrue(quiet["silence"])
        self.assertFalse(quiet["transcript_produced"])
        self.assertFalse(quiet["samples_retained"])
        loud = session.activity([0.4, -0.5, 0.3])
        self.assertTrue(loud["speech"])
        self.assertFalse(loud["transcript_produced"])
        spoken = session.say("Bonjour")
        self.assertEqual(spoken["cycle"]["reply"]["profile"], "Le Majordome d'Élite")
        self.assertFalse(spoken["audio_written"])
        self.assertFalse(spoken["transcript_from_audio_model"])
        self.assertFalse(spoken["authorizes_action"])
        self.assertEqual(spoken["avatar"]["identity"], "emoji_jaune")
        self.assertFalse(spoken["avatar"]["human_body"])
        self.assertTrue(spoken["avatar"]["mouth"]["visemes"])
        self.assertFalse(spoken["avatar"]["mouth"]["from_audio"])
        self.assertEqual(spoken["state"], "SPEAKING")
        blocked = session.say("Publie le message.")
        self.assertIn("non autorisée", blocked["cycle"]["user_visible"])
        self.assertFalse(blocked["cycle"]["authorized_action"])
        self.assertFalse(blocked["authorizes_action"])
        self.assertEqual(blocked["avatar"]["expression"], "attentif")

    def test_interrupt_stops_speech_and_voice_settings_survive_restart(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        session = PresenceSession(_core(path), "ada")
        session.say("Bonjour")
        stopped = session.interrupt("Merci")
        self.assertTrue(stopped["interrupted"])
        self.assertTrue(stopped["audio_stopped"])
        self.assertFalse(stopped["overlap"])
        self.assertEqual(stopped["avatar"]["mouth"]["visemes"], [])
        self.assertEqual(stopped["follow"]["heard"], "Merci")
        self.assertEqual(stopped["follow"]["state"], "SPEAKING")
        refused = session.set_voice(voice_id="robot-inconnu")
        self.assertFalse(refused["accepted"])
        self.assertEqual(refused["profile"], "Le Majordome d'Élite")
        stored = session.set_voice(voice_id="omni-basse", rate=0.8, tone="calme", language="en")
        self.assertTrue(stored["accepted"])
        self.assertFalse(stored["profile_changed"])
        self.assertEqual(stored["profile"], "Le Majordome d'Élite")
        restarted = PresenceSession(_core(path), "ada")
        voice = restarted.voice()
        self.assertEqual(voice["voice_id"], "omni-basse")
        self.assertEqual(voice["language"], "en")
        self.assertEqual(voice["rate"], 0.8)
        self.assertEqual(voice["profile"], "Le Majordome d'Élite")
        self.assertFalse(voice["engine_connected"])
        again = restarted.say("Hello")
        self.assertEqual(again["language"], "en")
        session.stop()
        self.assertEqual(session.state, "IDLE")

    def test_image_is_measured_not_invented_and_can_be_forgotten(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        session = PresenceSession(core, "ada")
        picture = _png(4, 6, 180)
        other = _png(9, 2, 10)
        refused = session.see(picture, "Que vois-tu ?", authorized=False, remember=True)
        self.assertEqual(refused["status"], "blocked")
        self.assertNotIn("4x6", path.read_text(encoding="utf-8"))
        temporary = session.see(picture, "Que vois-tu ?", authorized=True, remember=False)
        self.assertTrue(temporary["measured"]["readable"])
        self.assertEqual(temporary["measured"]["width"], 4)
        self.assertEqual(temporary["measured"]["height"], 6)
        self.assertGreater(temporary["measured"]["luminance"], 100)
        self.assertEqual(temporary["objects"], [])
        self.assertEqual(temporary["ocr_text"], "")
        self.assertIsNone(temporary["ocr_confidence"])
        self.assertTrue(temporary["ocr_connected"])
        self.assertFalse(temporary["ocr_error"])
        self.assertFalse(temporary["invented"])
        self.assertFalse(temporary["stored"])
        self.assertFalse(temporary["image_bytes_stored"])
        self.assertNotIn("4x6", path.read_text(encoding="utf-8"))
        self.assertIsNotNone(temporary["cycle"])
        self.assertFalse(temporary["cycle"]["authorized_action"])
        kept = session.see(picture, authorized=True, remember=True)
        self.assertTrue(kept["stored"])
        self.assertNotIn("PNG", path.read_text(encoding="utf-8"))
        text = path.read_text(encoding="utf-8")
        self.assertIn("4x6", text)
        compared = session.compare_frames(picture, other)
        self.assertTrue(compared["changed"])
        self.assertFalse(compared["video_realtime"])
        self.assertFalse(compared["details_invented"])
        entry = next(item for item in core.genome.list_entries("ada") if item.predicate == "visual_note")
        removed = forget(core, "ada", actor_id="ada", authorized=True, memory_id=entry.memory_id, content=entry.content)
        self.assertTrue(removed["deleted"])
        self.assertNotIn("4x6", path.read_text(encoding="utf-8"))
        bob = PresenceSession(core, "bob")
        bob.see(other, authorized=True, remember=True)
        self.assertNotIn("9x2", " ".join(item.content for item in core.genome.list_entries("ada")))
