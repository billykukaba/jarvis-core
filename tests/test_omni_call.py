"""Real Windows speech and a local call. No invented transcript, no WebRTC."""

from __future__ import annotations

import io
import tempfile
import time
import unittest
import wave
from pathlib import Path

from PIL import Image

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.calls import OmniCall
from app.cognitive_super_core.local_senses import (
    capture_microphone,
    detect_faces,
    listen_microphone,
    play_wav,
    purge_playback,
    speech_status,
    synthesize,
    transcribe_wav,
    visemes_for_wav,
)
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.memory.memory_engine import MemoryEngine


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


def _silence() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as opened:
        opened.setnchannels(1)
        opened.setsampwidth(2)
        opened.setframerate(16000)
        opened.writeframes(b"\x00\x00" * 16000)
    return buffer.getvalue()


class LocalSpeechTests(unittest.TestCase):
    def test_hortense_is_recognized_and_a_typed_sentence_is_not_a_microphone(self) -> None:
        status = speech_status()
        self.assertTrue(status["synthesis_connected"])
        self.assertTrue(status["recognition_connected"])
        self.assertFalse(status["whisper_connected"])
        self.assertFalse(status["piper_connected"])
        self.assertFalse(status["olmo_connected"])
        spoken = synthesize("Bonjour.", voice_id="omni-claire", language="fr", rate=1.0)
        self.assertTrue(spoken["audio_generated"])
        self.assertFalse(spoken["audio_written"])
        self.assertFalse(spoken["samples_retained"])
        self.assertEqual(spoken["voice"]["voice_name"], "Microsoft Hortense Desktop")
        self.assertEqual(spoken["voice"]["gender"], "female")
        self.assertGreater(spoken["duration_ms"], 200)
        self.assertGreater(spoken["rms"], 0.01)
        self.assertTrue(spoken["wav"].startswith(b"RIFF"))
        heard = transcribe_wav(spoken["wav"], language="fr")
        self.assertTrue(heard["transcript_produced"])
        self.assertIn("bonjour", heard["transcript"].casefold())
        self.assertGreater(heard["confidence"], 0.2)
        self.assertEqual(heard["source"], "wav")
        self.assertFalse(heard["transcript_from_microphone"])
        self.assertTrue(heard["transcript_from_audio_model"])
        self.assertFalse(heard["invented"])
        mouth = visemes_for_wav(spoken["wav"], "Bonjour.")
        self.assertTrue(mouth["from_waveform"])
        self.assertIn("rest", mouth["visemes"])
        self.assertTrue(any(mark != "rest" for mark in mouth["visemes"]))
        quiet = transcribe_wav(_silence(), language="fr")
        self.assertFalse(quiet["transcript_produced"])
        self.assertEqual(quiet["transcript"], "")
        self.assertFalse(quiet["invented"])
        closed = visemes_for_wav(_silence(), "Bonjour.")
        self.assertTrue(closed["from_waveform"])
        self.assertTrue(all(mark == "rest" for mark in closed["visemes"]))
        male = synthesize("Hello.", voice_id="omni-basse", language="en", rate=1.0)
        self.assertEqual(male["voice"]["voice_name"], "Microsoft David Desktop")
        self.assertEqual(male["voice"]["gender"], "male")
        self.assertTrue(male["audio_generated"])
        started = play_wav(spoken["wav"])
        self.assertTrue(started["played"])
        self.assertFalse(started["audio_written"])
        time.sleep(0.8)
        stopped = purge_playback()
        self.assertTrue(stopped["audio_stopped"])
        self.assertTrue(stopped["playback_removed"])
        self.assertFalse(stopped["samples_retained"])

    def test_audio_call_uses_the_cycle_without_storing_audio(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        call = OmniCall(_core(path), "ada")
        refused = call.start("audio", mic_authorized=False)
        self.assertEqual(refused["status"], "blocked")
        self.assertFalse(refused["active"])
        self.assertFalse(refused["camera_opened"])
        started = call.start("audio", mic_authorized=True)
        self.assertTrue(started["active"])
        self.assertTrue(started["indicator_mic"])
        self.assertFalse(started["indicator_camera"])
        self.assertFalse(started["recording"])
        self.assertFalse(started["webrtc"])
        self.assertEqual(started["avatar"]["identity"], "emoji_jaune")
        self.assertFalse(started["avatar"]["human_body"])
        self.assertEqual(started["avatar"]["mouth"]["visemes"], [])
        answer = call.submit_text("Bonjour")
        self.assertEqual(answer["heard"]["source"], "text")
        self.assertFalse(answer["heard"]["transcript_from_microphone"])
        self.assertFalse(answer["heard"]["transcript_from_audio_model"])
        self.assertEqual(answer["cycle"]["reply"]["profile"], "Le Majordome d'Élite")
        self.assertTrue(answer["audio_generated"])
        self.assertEqual(answer["wav_header"], "RIFF")
        self.assertGreater(answer["duration_ms"], 200)
        self.assertEqual(answer["voice_name"], "Microsoft Hortense Desktop")
        self.assertEqual(answer["voice_gender"], "female")
        self.assertFalse(answer["audio_written"])
        self.assertFalse(answer["samples_retained"])
        self.assertFalse(answer["authorizes_action"])
        self.assertFalse(answer["cycle"]["authorized_action"])
        self.assertEqual(answer["avatar"]["identity"], "emoji_jaune")
        self.assertFalse(answer["avatar"]["human_body"])
        self.assertFalse(answer["avatar"]["mesh_generated"])
        self.assertTrue(answer["avatar"]["mouth"]["from_audio"])
        self.assertTrue(answer["mouth"]["from_waveform"])
        self.assertFalse(answer["webrtc"])
        blocked = call.submit_text("Publie le message.")
        self.assertIn("non autorisée", blocked["cycle"]["user_visible"])
        self.assertFalse(blocked["authorizes_action"])
        self.assertFalse(blocked["cycle"]["authorized_action"])
        stopped = call.interrupt()
        self.assertTrue(stopped["interrupted"])
        self.assertTrue(stopped["audio_stopped"])
        self.assertFalse(stopped["overlap"])
        self.assertEqual(stopped["avatar"]["mouth"]["visemes"], [])
        call.mute()
        self.assertFalse(call.hear_wav(b"RIFF")["active"] and call.mic_on)
        self.assertEqual(call.hear_wav(b"RIFF")["reason"], "microphone_off")
        ended = call.end()
        self.assertFalse(ended["active"])
        self.assertFalse(ended["indicator_mic"])
        self.assertFalse(ended["indicator_camera"])
        self.assertNotIn("RIFF", path.read_text(encoding="utf-8"))

    def test_video_call_requires_permission_and_drops_the_frame(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        call = OmniCall(_core(path), "ada")
        refused = call.start("video", mic_authorized=True, camera_authorized=False)
        self.assertEqual(refused["reason"], "camera_permission_required")
        self.assertFalse(refused.get("camera_opened"))
        started = call.start("video", mic_authorized=True, camera_authorized=True)
        self.assertTrue(started["indicator_camera"])
        self.assertTrue(started["indicator_mic"])
        self.assertEqual(started["avatar"]["identity"], "emoji_jaune")
        self.assertFalse(started["avatar"]["human_body"])
        seen = call.look("Que vois-tu ?")
        self.assertFalse(seen["stored"])
        self.assertFalse(seen["image_bytes_stored"])
        self.assertFalse(seen["invented"])
        self.assertFalse(seen["video_realtime"])
        self.assertFalse(seen["webrtc"])
        if seen["camera_opened"]:
            self.assertGreater(seen["width"], 0)
            self.assertGreater(seen["height"], 0)
            self.assertIsNotNone(seen["cycle"])
            self.assertFalse(seen["cycle"]["authorized_action"])
        else:
            self.assertTrue(seen["reason"])
            self.assertEqual(seen["objects"], [])
        watched = call.watch(frames=2)
        self.assertFalse(watched["stored"])
        self.assertFalse(watched["image_bytes_stored"])
        self.assertFalse(watched["webrtc"])
        if watched.get("opened"):
            self.assertTrue(watched["continuous"])
            self.assertTrue(watched["video_realtime"])
            self.assertGreater(watched["frames"][1]["t_ms"], watched["frames"][0]["t_ms"])
            self.assertFalse(watched["frames"][0]["invented"])
        else:
            self.assertFalse(watched["video_realtime"])
        call.set_camera(False)
        hidden = call.look()
        self.assertEqual(hidden["reason"], "camera_off")
        call.end()
        text = path.read_text(encoding="utf-8")
        self.assertNotIn("PNG", text)
        buffer = io.BytesIO()
        Image.new("L", (4, 6), color=180).save(buffer, format="PNG")
        faces = detect_faces(buffer.getvalue())
        self.assertTrue(faces["connected"])
        self.assertEqual(faces["objects"], [])
        self.assertFalse(faces["invented"])

    def test_live_microphone_returns_a_sample_or_a_precise_error(self) -> None:
        started = time.perf_counter()
        captured = capture_microphone(0.4)
        self.assertLess(time.perf_counter() - started, 8)
        self.assertFalse(captured["samples_retained"])
        if not captured["opened"]:
            self.assertIn(
                captured["reason"],
                {"no_input_device", "microphone_timeout", "microphone_failed", "device_query_failed", "sounddevice_absent"},
            )
            self.assertTrue(captured["retry"])
            self.assertEqual(captured["wav"], b"")
            return
        self.assertIn("icrophone", captured["device"].casefold())
        self.assertTrue(captured["wav"].startswith(b"RIFF"))
        heard = listen_microphone(language="fr", timeout_ms=400)
        self.assertEqual(heard["source"], "microphone")
        self.assertFalse(heard["invented"])
        self.assertFalse(heard["transcript_from_audio_model"] and heard["source"] != "microphone")
        self.assertFalse(heard["samples_retained"])
        self.assertFalse(heard["audio_written"])
        if captured["silence"]:
            self.assertFalse(heard["transcript_produced"])
            self.assertEqual(heard["reason"], "silence")
