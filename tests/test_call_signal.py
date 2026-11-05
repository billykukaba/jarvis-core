"""Signaling mailbox. This does not open media and it does not claim a call."""

from __future__ import annotations

import asyncio
import unittest

from app.cognitive_super_core.call_signal import drop_session, put_signal, read_signal
from app.cognitive_super_core.router import CallSignalRequest, call_signal_drop, call_signal_put, call_signal_read


class CallSignalTests(unittest.TestCase):
    def test_signals_stay_in_memory_and_inside_one_session(self) -> None:
        stored = put_signal("ada", "session-a", "offer", "v=0")
        self.assertTrue(stored["stored"])
        self.assertFalse(stored["media"])
        self.assertFalse(stored["turn_configured"])
        self.assertTrue(stored["stun"])
        self.assertFalse(stored["webrtc_media"])
        self.assertEqual(read_signal("ada", "session-a", "offer")["payload"], "v=0")
        self.assertEqual(read_signal("bob", "session-a", "offer")["payload"], "")
        self.assertEqual(read_signal("ada", "session-b", "offer")["payload"], "")
        self.assertFalse(put_signal("ada", "session-a", "video", "v=0")["stored"])
        drop_session("ada", "session-a")
        self.assertEqual(read_signal("ada", "session-a", "offer")["payload"], "")

    def test_http_mailbox_keeps_media_closed_after_an_answer(self) -> None:
        offer = asyncio.run(call_signal_put(CallSignalRequest(
            user_id="ada", session_id="session-http", role="offer", payload="v=0",
        )))
        answer = asyncio.run(call_signal_put(CallSignalRequest(
            user_id="ada", session_id="session-http", role="answer", payload="v=0",
        )))
        ice = asyncio.run(call_signal_put(CallSignalRequest(
            user_id="ada", session_id="session-http", role="ice", payload="candidate",
        )))
        read = asyncio.run(call_signal_read(CallSignalRequest(
            user_id="ada", session_id="session-http", role="answer",
        )))
        dropped = asyncio.run(call_signal_drop(CallSignalRequest(
            user_id="ada", session_id="session-http",
        )))
        self.assertTrue(offer["stored"])
        self.assertFalse(offer["webrtc_media"])
        self.assertFalse(answer["webrtc_media"])
        self.assertFalse(ice["turn_configured"])
        self.assertEqual(read["payload"], "v=0")
        self.assertFalse(read["media"])
        self.assertFalse(dropped["webrtc_media"])
        self.assertEqual(read_signal("ada", "session-http", "offer")["payload"], "")
