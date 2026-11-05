"""One-process media loopback. It is not a call between two devices."""

from __future__ import annotations

import asyncio
import unittest

from app.cognitive_super_core.engines.webrtc_media import library_status, loopback_audio


class WebRtcMediaTests(unittest.TestCase):
    def test_loopback_audio_stays_on_one_machine(self) -> None:
        status = library_status()
        self.assertFalse(status["two_devices"])
        self.assertFalse(status["turn_configured"])
        self.assertIn("stun:", status["stun"])
        result = asyncio.run(loopback_audio())
        self.assertFalse(result["two_devices"])
        self.assertFalse(result["turn_configured"])
        self.assertFalse(result["recording"])
        self.assertFalse(result["audio_written"])
        self.assertEqual(result["video_frames"], 0)
        if not result["installed"]:
            self.assertFalse(result["webrtc_media"])
            self.assertEqual(result["reason"], "aiortc_absent")
            return
        self.assertTrue(result["sdp_negotiated"])
        self.assertGreater(result["audio_frames"], 0)
        self.assertTrue(result["webrtc_media"])
        self.assertTrue(result["ice_connected"])

    def test_media_status_route_never_claims_two_devices(self) -> None:
        from app.cognitive_super_core.router import call_media_status

        packed = asyncio.run(call_media_status())
        self.assertTrue(packed["signaling"])
        self.assertFalse(packed["webrtc_media"])
        self.assertFalse(packed["two_devices"])
        self.assertFalse(packed["turn_configured"])
        self.assertFalse(packed["recording"])
        self.assertFalse(packed["audio_written"])
        self.assertIn("stun:", packed["stun"])
