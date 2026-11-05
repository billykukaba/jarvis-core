"""Device transcript injected into the existing call. No server microphone is opened."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.calls import OmniCall
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.cognitive_super_core.router import CallTurnRequest, call_turn
from app.memory.memory_engine import MemoryEngine


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


class FunetDeviceMicrophoneTests(unittest.TestCase):
    def test_device_words_use_the_cycle_and_leave_the_server_mic_closed(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        ada = OmniCall(_core(path), "ada")
        refused = ada.start("audio", mic_authorized=False)
        self.assertEqual(refused["reason"], "microphone_permission_required")
        self.assertFalse(refused["active"])

        ada.start("audio", mic_authorized=True)
        spoken = ada.accept_device_transcript("Bonjour.")
        heard = spoken["heard"]
        self.assertEqual(heard["source"], "funet_microphone")
        self.assertEqual(heard["transcript"], "Bonjour.")
        self.assertTrue(heard["device_microphone"])
        self.assertFalse(heard["server_microphone"])
        self.assertTrue(heard["transcript_from_microphone"])
        self.assertFalse(heard["transcript_from_audio_model"])
        self.assertFalse(heard["samples_retained"])
        self.assertFalse(heard["audio_written"])
        self.assertFalse(spoken["audio_written"])
        self.assertFalse(spoken["samples_retained"])
        self.assertTrue(spoken["audio_generated"])
        self.assertEqual(spoken["wav_header"], "RIFF")
        self.assertEqual(spoken["voice_name"], "Microsoft Hortense Desktop")
        self.assertGreater(spoken["duration_ms"], 200)
        self.assertTrue(spoken["mouth"]["timeline"])
        self.assertIn("t_ms", spoken["mouth"]["timeline"][0])
        self.assertFalse(spoken["authorizes_action"])
        self.assertFalse(spoken["cycle"]["authorized_action"])

        blocked = ada.accept_device_transcript("Publie le message.")
        self.assertIn("non autorisée", blocked["cycle"]["user_visible"])
        self.assertFalse(blocked["authorizes_action"])

        stopped = ada.interrupt()
        self.assertTrue(stopped["interrupted"])
        self.assertTrue(stopped["audio_stopped"])
        followed = ada.accept_device_transcript("On continue.")
        self.assertTrue(followed["audio_generated"])
        self.assertEqual(followed["heard"]["transcript"], "On continue.")

        bob = OmniCall(ada.presence.core, "bob")
        bob.start("audio", mic_authorized=True)
        bob.accept_device_transcript("PHRASE-BOB-MICRO")
        ada_lines = [item.content for item in ada.presence.core.conversation.get_messages("ada")]
        bob_lines = [item.content for item in bob.presence.core.conversation.get_messages("bob")]
        self.assertIn("Bonjour.", ada_lines)
        self.assertNotIn("PHRASE-BOB-MICRO", ada_lines)
        self.assertIn("PHRASE-BOB-MICRO", bob_lines)
        self.assertNotIn("Bonjour.", bob_lines)
        stored = path.read_text(encoding="utf-8")
        self.assertNotIn("RIFF", stored)

        with patch("app.cognitive_super_core.router._call_for", return_value=ada):
            packed = asyncio.run(call_turn(CallTurnRequest(
                user_id="ada",
                kind="audio",
                mic_authorized=True,
                text="Encore.",
                source="funet_microphone",
                listen=True,
            )))
        self.assertEqual(packed["source"], "funet_microphone")
        self.assertTrue(packed["device_microphone"])
        self.assertFalse(packed["server_microphone"])
        self.assertTrue(packed["audio_base64"])
        self.assertFalse(packed["audio_written"])
        self.assertFalse(packed["recording"])
        self.assertFalse(packed["authorizes_action"])
