"""Device WAV recognized by the local Apache-2.0 engine, then the existing cycle.

The server microphone is not opened. The test audio is synthesized, not invented.
"""

from __future__ import annotations

import asyncio
import base64
import tempfile
import time
import unittest
import wave
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.calls import OmniCall
from app.cognitive_super_core.engines.open_stt import engine_status, model_dir, transcribe_device_wav
from app.cognitive_super_core.local_senses import synthesize
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.cognitive_super_core.router import CallTurnRequest, call_turn
from app.memory.memory_engine import MemoryEngine


def _silence() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as opened:
        opened.setnchannels(1)
        opened.setsampwidth(2)
        opened.setframerate(16000)
        opened.writeframes(b"\x00\x00" * 16000)
    return buffer.getvalue()


class OpenSpeechEngineTests(unittest.TestCase):
    def test_vosk_reads_a_device_wav_without_opening_a_microphone(self) -> None:
        status = engine_status()
        self.assertEqual(status["license"], "Apache-2.0")
        self.assertFalse(status["opens_microphone"])
        self.assertTrue(status["fr_ready"])
        folder = model_dir("fr")
        self.assertIsNotNone(folder)
        notice = ""
        for name in ("COPYING", "LICENSE", "README"):
            path = folder / name
            if path.is_file():
                notice += path.read_text(encoding="utf-8", errors="replace")
        self.assertIn("Apache", notice)

        spoken = synthesize("Bonjour.", voice_id="omni-claire", language="fr", rate=1.0)
        self.assertTrue(spoken["audio_generated"])
        self.assertEqual(spoken["voice"]["voice_name"], "Microsoft Hortense Desktop")
        warmed = transcribe_device_wav(spoken["wav"], language="fr")
        self.assertTrue(warmed["transcript_produced"])
        started = time.perf_counter()
        heard = transcribe_device_wav(spoken["wav"], language="fr")
        elapsed = time.perf_counter() - started
        print(f"VOSK_BONJOUR_SECONDS {elapsed:.3f}")
        self.assertLess(elapsed, 30)
        self.assertTrue(heard["transcript_produced"])
        self.assertIn("bonjour", heard["transcript"].casefold())
        self.assertEqual(heard["engine"], "vosk")
        self.assertFalse(heard["server_microphone"])
        self.assertTrue(heard["device_microphone"])
        self.assertFalse(heard["samples_retained"])
        self.assertFalse(heard["audio_written"])
        self.assertFalse(heard["invented"])

        quiet = transcribe_device_wav(_silence(), language="fr")
        self.assertFalse(quiet["transcript_produced"])
        self.assertEqual(quiet["transcript"], "")
        self.assertFalse(quiet["invented"])

        path = Path(tempfile.mkdtemp()) / "memories.json"
        ada = OmniCall(CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path))), "ada")
        ada.start("audio", mic_authorized=True)
        with patch("app.cognitive_super_core.calls.listen_microphone") as server_mic, patch(
            "app.cognitive_super_core.router._call_for", return_value=ada
        ):
            packed = asyncio.run(call_turn(CallTurnRequest(
                user_id="ada",
                kind="audio",
                mic_authorized=True,
                text="",
                source="funet_microphone",
                listen=True,
                device_audio_base64=base64.b64encode(spoken["wav"]).decode("ascii"),
            )))
            server_mic.assert_not_called()
        self.assertIn("bonjour", packed["transcript"].casefold())
        self.assertEqual(packed["source"], "funet_microphone")
        self.assertEqual(packed["recognition_engine"], "vosk")
        self.assertTrue(packed["device_microphone"])
        self.assertFalse(packed["server_microphone"])
        self.assertFalse(packed["server_camera"])
        self.assertFalse(packed["recording"])
        self.assertFalse(packed["webrtc"])
        self.assertTrue(packed["audio_base64"])
        self.assertEqual(packed["voice_name"], "Microsoft Hortense Desktop")
        self.assertFalse(packed["authorizes_action"])
        stored = path.read_text(encoding="utf-8")
        self.assertNotIn("RIFF", stored)
        self.assertNotIn(base64.b64encode(spoken["wav"]).decode("ascii")[:80], stored)

    def test_vosk_wins_over_device_text_and_silence_uses_the_fallback(self) -> None:
        spoken = synthesize("Bonjour.", voice_id="omni-claire", language="fr", rate=1.0)
        self.assertTrue(spoken["audio_generated"])
        path = Path(tempfile.mkdtemp()) / "memories.json"
        ada = OmniCall(CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path))), "ada")
        ada.start("audio", mic_authorized=True)
        encoded = base64.b64encode(spoken["wav"]).decode("ascii")
        with patch("app.cognitive_super_core.calls.listen_microphone") as server_mic, patch(
            "app.cognitive_super_core.router._call_for", return_value=ada
        ):
            preferred = asyncio.run(call_turn(CallTurnRequest(
                user_id="ada",
                kind="audio",
                mic_authorized=True,
                text="POMME",
                source="funet_microphone",
                listen=True,
                device_audio_base64=encoded,
            )))
            quiet = asyncio.run(call_turn(CallTurnRequest(
                user_id="ada",
                kind="audio",
                mic_authorized=True,
                text="Repli.",
                source="funet_microphone",
                listen=True,
                device_audio_base64=base64.b64encode(_silence()).decode("ascii"),
            )))
            server_mic.assert_not_called()
        self.assertIn("bonjour", preferred["transcript"].casefold())
        self.assertNotIn("pomme", preferred["transcript"].casefold())
        self.assertEqual(preferred["recognition_engine"], "vosk")
        self.assertFalse(preferred["recognition_fallback"])
        self.assertFalse(preferred["server_microphone"])
        self.assertEqual(quiet["transcript"], "Repli.")
        self.assertEqual(quiet["recognition_engine"], "device_text_fallback")
        self.assertTrue(quiet["recognition_fallback"])
        self.assertFalse(quiet["server_microphone"])
        self.assertNotIn("RIFF", path.read_text(encoding="utf-8"))
