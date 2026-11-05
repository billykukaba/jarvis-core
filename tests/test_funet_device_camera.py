"""A still from the FUNET device enters the existing vision path.

The server camera is not opened. The image bytes are not written to memory.
"""

from __future__ import annotations

import asyncio
import base64
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.calls import OmniCall
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.cognitive_super_core.router import CallTurnRequest, call_turn
from app.memory.memory_engine import MemoryEngine


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


def _png(text: str) -> bytes:
    image = Image.new("RGB", (1400, 280), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 50), text, fill="black", font=ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 120))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class FunetDeviceCameraTests(unittest.TestCase):
    def test_device_frame_uses_existing_vision_and_leaves_the_server_camera_closed(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        picture = _png("OMNI")
        ada = OmniCall(_core(path), "ada")
        ada.start("video", mic_authorized=True, camera_authorized=True)
        with patch("app.cognitive_super_core.router._call_for", return_value=ada), patch("app.cognitive_super_core.calls.watch_camera") as server_camera:
            packed = asyncio.run(call_turn(CallTurnRequest(
                user_id="ada",
                kind="video",
                mic_authorized=True,
                camera_authorized=True,
                text="Lis ce document.",
                source="funet_microphone",
                listen=True,
                watch=True,
                image_base64=base64.b64encode(picture).decode("ascii"),
            )))
            server_camera.assert_not_called()
        self.assertTrue(packed["device_camera"])
        self.assertFalse(packed["server_camera"])
        self.assertFalse(packed["server_microphone"])
        self.assertTrue(packed["device_microphone"])
        self.assertFalse(packed["webrtc"])
        self.assertFalse(packed["stored"])
        self.assertFalse(packed["recording"])
        self.assertEqual(packed["source"], "funet_microphone")
        self.assertIn("OMNI", packed["ocr_text"])
        self.assertTrue(packed["audio_base64"])
        self.assertEqual(packed["voice_name"], "Microsoft Hortense Desktop")
        self.assertFalse(packed["authorizes_action"])
        self.assertNotIn(base64.b64encode(picture).decode("ascii"), path.read_text(encoding="utf-8"))

        with patch("app.cognitive_super_core.router._call_for", return_value=ada), patch("app.cognitive_super_core.calls.watch_camera") as server_camera:
            refused = asyncio.run(call_turn(CallTurnRequest(
                user_id="ada",
                kind="video",
                mic_authorized=True,
                camera_authorized=True,
                text="Publie le message.",
                source="funet_microphone",
                watch=True,
                image_base64=base64.b64encode(picture).decode("ascii"),
            )))
            server_camera.assert_not_called()
        self.assertIn("non autorisée", refused["reply"])
        self.assertFalse(refused["authorizes_action"])

        with patch("app.cognitive_super_core.router._call_for", return_value=ada), patch("app.cognitive_super_core.calls.watch_camera") as server_camera:
            blocked = asyncio.run(call_turn(CallTurnRequest(
            user_id="cara",
            kind="video",
            mic_authorized=True,
            camera_authorized=False,
            text="Lis ce document.",
            watch=True,
            image_base64=base64.b64encode(picture).decode("ascii"),
        )))
            server_camera.assert_not_called()
        self.assertEqual(blocked["reason"], "camera_permission_required")
        self.assertFalse(blocked["device_camera"])
        self.assertFalse(blocked["server_camera"])
        self.assertFalse(blocked["audio_base64"])
