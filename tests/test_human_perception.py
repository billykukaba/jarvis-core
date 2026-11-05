"""Human perception tests. Fixtures are synthetic. They are not medical proof."""

from __future__ import annotations

import asyncio
import math
import unittest

from fastapi import HTTPException

from app.human_perception.engine import HumanPerceptionEngine
from app.human_perception.router import (
    forget_state,
    list_events,
    perceive,
    read_state,
    set_consent,
    set_engine,
)
from app.human_perception.router import _service
from app.human_perception.schemas import ConsentRequest, PerceptionRequest, ServiceRequest


def _pulse(rate_hz: float = 30, seconds: float = 4, bpm: float = 60) -> list[float]:
    frequency = bpm / 60
    count = int(rate_hz * seconds)
    return [math.sin(2 * math.pi * frequency * index / rate_hz) for index in range(count)]


def _breath(rate_hz: float = 10, seconds: float = 20, per_minute: float = 15) -> list[float]:
    frequency = per_minute / 60
    count = int(rate_hz * seconds)
    return [math.sin(2 * math.pi * frequency * index / rate_hz) for index in range(count)]


class HumanPerceptionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = HumanPerceptionEngine()
        set_engine(self.engine)
        self.user = "u-perception"

    def tearDown(self) -> None:
        set_engine(None)

    def grant(self, *channels: str) -> None:
        for channel in channels:
            self.engine.set_consent(self.user, channel, "GRANTED")

    def perceive(self, **payload):
        return self.engine.perceive(self.user, payload)

    def test_consent_states_block_capture(self) -> None:
        audio = {"samples": [0.2, 0.2, 0.2], "transcript": "bonjour"}
        for state in ("NOT_REQUESTED", "DENIED", "REVOKED"):
            if state != "NOT_REQUESTED":
                self.engine.set_consent(self.user, "microphone", state)
            result = self.perceive(audio=audio)
            self.assertFalse(result["captured"]["audio"])
            self.assertEqual(result["speech"]["reason"], "consent_required")
        self.engine.set_consent(self.user, "microphone", "GRANTED", expires_at="2000-01-01T00:00:00+00:00")
        expired = self.perceive(audio=audio)
        self.assertFalse(expired["captured"]["audio"])
        self.assertEqual(self.engine.consent.get(self.user, "microphone").state.value, "EXPIRED")

    def test_vision_cases(self) -> None:
        self.grant("camera", "face", "eyes", "hands", "screen")
        image = self.engine.perceive(self.user, {"vision": {"image_ref": "frame.jpg", "source": "upload"}})["vision"]
        self.assertEqual(image["detector_status"], "not_connected")
        self.assertFalse(image["image_ref_retained"])

        scene = self.perceive(
            vision={
                "source": "camera",
                "quality": {"light": "ok", "stable": True},
                "observations": [
                    {"type": "object", "label": "desk", "confidence": 0.8, "provenance": "fixture"},
                    {"type": "object", "label": "laptop", "confidence": 0.7},
                    {"type": "face", "label": "neutral", "confidence": 0.66, "tracking_id": "face-a"},
                    {"type": "face", "label": "neutral", "confidence": 0.6, "tracking_id": "face-b"},
                    {"type": "eye", "label": "center", "confidence": 0.62, "blinks_per_min": 28},
                    {"type": "hand", "label": "open_palm", "confidence": 0.7},
                    {"type": "ocr", "label": "FUNET", "confidence": 0.8},
                ],
            }
        )["vision"]
        self.assertEqual(scene["counts"]["faces"], 2)
        self.assertEqual(scene["counts"]["objects"], 2)
        self.assertEqual(scene["ocr"]["texts"], ["FUNET"])
        self.assertIn("face-a", scene["temporal_tracks"])
        self.assertFalse(scene["certain"])
        self.assertLess(scene["observations"][0]["confidence"], 1)
        self.assertEqual(scene["eyes"]["fatigue_estimate"], "elevated_visual_fatigue_estimate")
        self.assertFalse(scene["eyes"]["medical_diagnosis"])
        self.assertEqual(scene["hands"]["gestures"], ["open_palm"])
        self.assertFalse(scene["hands"]["control_executed"])
        self.assertEqual(scene["face"]["identity_recognition"], "separate_permission")

        absent = self.perceive(
            vision={"source": "camera", "observations": [{"type": "object", "label": "wall", "confidence": 0.5}]}
        )["vision"]
        self.assertEqual(absent["face"]["detection"], "absent")
        self.assertEqual(absent["hands"]["status"], "absent")

        poor = self.perceive(
            vision={
                "source": "camera",
                "quality": {"light": "low", "occlusion": True},
                "observations": [{"type": "eye", "label": "center", "confidence": 0.9, "blinks_per_min": 10}],
            }
        )["vision"]
        self.assertEqual(poor["eyes"]["status"], "insufficient_quality")
        self.assertLess(poor["quality_score"], 0.5)

        screen = self.perceive(screen={"elements": ["publier"], "text": "Brouillon"})["screen"]
        self.assertTrue(screen["observed"])
        self.assertFalse(screen["control_taken"])
        self.assertFalse(screen["clicked"])

    def test_identity_is_separate(self) -> None:
        self.grant("camera")
        blocked = self.engine.perceive(self.user, {"identity": {"name": "Ada", "confidence": 0.92}})["identity"]
        self.assertFalse(blocked["captured"])
        self.grant("identity")
        weak = self.engine.perceive(self.user, {"identity": {"name": "Ada", "confidence": 0.4}})["identity"]
        self.assertEqual(weak["status"], "uncertain")
        self.assertEqual(weak["name"], "")
        match = self.engine.perceive(self.user, {"identity": {"name": "Ada", "confidence": 0.91}})["identity"]
        self.assertEqual(match["status"], "possible_match")
        self.assertFalse(match["certain"])

    def test_audio_and_voice(self) -> None:
        self.grant("microphone", "voice_identity", "voice_authentication")
        normal = self.perceive(
            audio={"samples": [0.2, -0.1, 0.15], "transcript": "bonjourr", "lexicon": ["bonjour"]}
        )["speech"]
        self.assertIn("bonjour", normal["transcript"])
        self.assertFalse(normal["perfect_recognition"])
        self.assertEqual(normal["stt_engine"], "omni_listener")
        self.assertFalse(normal["latency_guarantee"])

        silence = self.perceive(audio={"samples": [0.0, 0.0, 0.0]})["speech"]
        self.assertTrue(silence["silence"])
        self.assertEqual(silence["transcript"], "")

        noisy = self.perceive(audio={"samples": [0.4, -0.4], "transcript": "hello", "snr_db": 3})["speech"]
        self.assertTrue(noisy["noise"])
        self.assertIn("en", noisy["languages"])

        switched = self.perceive(
            audio={
                "samples": [0.2, 0.1],
                "segments": [
                    {"text": "bonjour", "lexicon": ["bonjour"]},
                    {"text": "hello please", "lexicon": []},
                ],
                "speakers": [{"id": "a", "text": "bonjour"}, {"id": "b", "text": "hello"}],
            }
        )["speech"]
        self.assertTrue(switched["language_switch"])
        self.assertEqual(switched["stages"]["source_separation"], "performed")
        self.assertIn("euh", self.perceive(audio={"samples": [0.2], "transcript": "euh bonjour..."})["speech"]["hesitations"])

        stream = _service("stream", ServiceRequest(user_id=self.user, payload={
            "chunks": [
                {"text": "bonjour"},
                {"lost": True},
                {"text": "hello"},
            ],
            "barge_in": True,
            "lexicon": ["bonjour"],
        }))
        self.assertEqual(stream["packet_loss"], 1)
        self.assertTrue(stream["tts_cancelled"])
        self.assertFalse(stream["zero_latency"])
        self.assertIn("capture", stream["latencies_ms"])
        self.assertIn("end_to_end", stream["latencies_ms"])

        missing = _service("speaker", ServiceRequest(user_id=self.user, payload={"purpose": "profile"}))
        self.assertFalse(missing["embedding_created"])
        same = [1.0, 0.0, 0.0]
        identified = _service("speaker", ServiceRequest(user_id=self.user, payload={
            "purpose": "profile",
            "embedding": same,
            "probe": same,
            "languages": ["fr"],
        }))
        self.assertTrue(identified["match"])
        self.assertLess(identified["confidence"], 1)
        auth = _service("speaker", ServiceRequest(user_id=self.user, payload={
            "purpose": "authentication",
            "embedding": [1.0, 0.0],
            "probe": [0.6, 0.8],
        }))
        self.assertFalse(auth["match"])

    def test_vital_signals_are_estimates(self) -> None:
        blocked = self.perceive(vitals={"optical_samples": _pulse(), "sample_rate_hz": 30})["vitals"]
        self.assertFalse(blocked["captured"])
        self.grant("vital")
        clean = self.perceive(vitals={
            "optical_samples": _pulse(),
            "respiration_samples": _breath(),
            "sample_rate_hz": 30,
            "quality": {"light": "ok", "stable": True},
            "face_present": True,
        })["vitals"]
        self.assertTrue(clean["heart"]["available"])
        self.assertGreater(clean["heart"]["heart_rate_estimate"], 40)
        self.assertLess(clean["heart"]["heart_rate_estimate"], 100)
        self.assertFalse(clean["medical_guarantee"])
        self.assertFalse(clean["heart"]["medical_guarantee"])
        breath = self.perceive(vitals={
            "respiration_samples": _breath(rate_hz=10),
            "sample_rate_hz": 10,
            "quality": {"light": "ok", "stable": True},
        })["vitals"]["respiration"]
        self.assertTrue(breath["available"])
        self.assertFalse(breath["medical_diagnosis"])

        noisy = self.perceive(vitals={
            "optical_samples": [0.01] * 90,
            "sample_rate_hz": 30,
            "quality": {"light": "ok", "stable": True},
        })["vitals"]["heart"]
        self.assertFalse(noisy["available"])

        moving = self.perceive(vitals={
            "optical_samples": _pulse(),
            "sample_rate_hz": 30,
            "quality": {"motion": True, "light": "ok"},
        })["vitals"]["heart"]
        self.assertFalse(moving["available"])
        self.assertEqual(moving["reason"], "conditions_not_exploitable")

        dark = self.perceive(vitals={
            "optical_samples": _pulse(),
            "sample_rate_hz": 30,
            "quality": {"light": "low"},
        })["vitals"]["heart"]
        self.assertFalse(dark["available"])

        no_face = self.perceive(vitals={"face_present": False, "quality": {"light": "ok"}})["vitals"]["heart"]
        self.assertEqual(no_face["reason"], "face_absent")
        no_finger = self.perceive(vitals={"require_finger": True, "finger_present": False, "quality": {"light": "ok"}})["vitals"]["heart"]
        self.assertEqual(no_finger["reason"], "finger_absent")
        short = self.perceive(vitals={
            "optical_samples": _pulse(seconds=0.5),
            "sample_rate_hz": 30,
            "quality": {"light": "ok", "stable": True},
        })["vitals"]["heart"]
        self.assertFalse(short["available"])

    def test_multimodal_fusion_and_contradiction(self) -> None:
        self.grant("camera", "microphone", "vital", "face", "storage")
        aligned = self.perceive(
            vision={"observations": [{"type": "face", "label": "focused", "confidence": 0.7}], "quality": {"light": "ok"}},
            audio={"samples": [0.2], "transcript": "bonjour"},
            signals=[
                {"modality": "voice", "label": "stressed", "score": 0.72, "quality": {"stable": True}},
                {"modality": "face", "label": "stressed", "score": 0.61, "quality": {"stable": True}},
            ],
            context_signal={"modality": "context", "label": "stressed", "score": 0.66, "quality": {"stable": True}},
            vitals={"quality": {"light": "ok"}, "face_present": True},
        )
        self.assertEqual(aligned["fusion"]["label"], "stressed")
        self.assertGreater(aligned["fusion"]["uncertainty"], 0)
        self.assertFalse(aligned["fusion"]["perfect_emotion_reading"])
        self.assertLess(aligned["fusion"]["confidence"], 1)

        conflict = self.perceive(signals=[
            {"modality": "voice", "label": "stressed", "score": 0.8, "quality": {"stable": True}},
            {"modality": "face", "label": "calm", "score": 0.78, "quality": {"stable": True}},
        ])
        self.assertTrue(conflict["fusion"]["contradiction"])
        self.assertEqual(conflict["fusion"]["label"], "uncertain")
        self.assertEqual(conflict["decision"], "ask_or_wait")

        self.grant("wearable")
        wearable = self.perceive(vitals={
            "wearable": {"heart_rate": 70, "confidence": 0.6, "duration_s": 20},
            "quality": {"light": "ok", "stable": True},
            "face_present": True,
        })["vitals"]
        self.assertTrue(wearable["wearable_used"])
        self.assertEqual(wearable["heart"]["method"], "wearable_supplied")
        self.engine.set_consent(self.user, "wearable", "DENIED")
        ignored = self.perceive(vitals={
            "wearable": {"heart_rate": 70, "confidence": 0.6},
            "quality": {"light": "ok"},
            "face_present": False,
        })["vitals"]
        self.assertFalse(ignored["wearable_used"])

    def test_state_retention_and_assistants(self) -> None:
        self.grant("microphone")
        ephemeral = self.perceive(audio={"samples": [0.2], "transcript": "bonjour"})
        self.assertEqual(ephemeral["state"]["retention"], "not_retained")
        self.assertFalse(asyncio.run(read_state(self.user))["retained"])
        self.grant("storage")
        kept = self.perceive(audio={"samples": [0.2], "transcript": "bonjour"})
        self.assertEqual(kept["state"]["retention"], "derived_session")
        self.assertFalse(kept["state"]["raw_observations_stored"])
        self.assertTrue(asyncio.run(read_state(self.user))["retained"])
        forgotten = asyncio.run(forget_state(self.user))
        self.assertTrue(forgotten["forgotten"])

        spell = _service("writing", ServiceRequest(user_id=self.user, payload={
            "text": "bonjourr  ami",
            "mode": "SPELL",
            "lexicon": ["bonjour", "ami"],
        }))
        self.assertEqual(spell["suggestions"][0]["to"], "bonjour")
        self.assertIn("double_space", spell["issues"])
        self.assertEqual(spell["grammar_engine"], "not_connected")
        blocked = _service("writing", ServiceRequest(user_id=self.user, payload={"text": "Écris-le", "mode": "SUGGEST"}))
        self.assertEqual(blocked["status"], "BLOCKED")
        self.grant("writing_insert")
        inserted = _service("writing", ServiceRequest(user_id=self.user, payload={"text": "Écris-le."}))
        self.assertEqual(inserted["mode"], "INSERT")
        self.assertFalse(inserted["applied"])
        self.assertEqual(inserted["cursor"], "next")

        calm = _service("calm", ServiceRequest(user_id=self.user, payload={"situation": "réunion"}))
        self.assertFalse(calm["medical_treatment"])
        self.assertEqual(calm["steps"][0]["phase"], "inhale")
        performance = _service("performance", ServiceRequest(user_id=self.user, payload={"points": ["accroche"], "suggest_slower": True}))
        self.assertFalse(performance["executed"])
        rehearsal = _service("rehearsal", ServiceRequest(user_id=self.user, payload={"scenario": "entretien", "user_turns": ["Bonjour, je présente le projet."]}))
        self.assertEqual(rehearsal["role"], "recruteur")
        self.assertFalse(rehearsal["psychological_diagnosis"])
        focus = _service("focus", ServiceRequest(user_id=self.user, payload={"active": True, "pending_events": ["message"]}))
        self.assertFalse(focus["os_applied"])
        self.assertFalse(focus["active"])
        self.grant("focus_notifications")
        armed = _service("focus", ServiceRequest(user_id=self.user, payload={"active": True}))
        self.assertTrue(armed["active"])
        self.assertFalse(armed["os_applied"])

    def test_edge_events_and_http(self) -> None:
        self.grant("camera", "microphone", "storage")
        offline = self.perceive(
            audio={"samples": [0.2], "transcript": "bonjour"},
            device={"online": False, "battery_percent": 10},
            vision={"observations": [{"type": "object", "label": "lampe", "confidence": 0.4}]},
        )
        self.assertEqual(offline["edge"]["placement"], "local_edge")
        self.assertTrue(offline["edge"]["degraded"])
        self.assertFalse(offline["security"]["raw_audio_stored"])
        events = asyncio.run(list_events())["events"]
        self.assertTrue(events)
        self.assertTrue(all("samples" not in event["payload"] for event in events))
        self.assertIn("event_id", events[0])
        self.assertIn("correlation_id", events[0])

        created = asyncio.run(set_consent(ConsentRequest(user_id="http-user", channel="microphone", state="GRANTED")))
        self.assertEqual(created["state"], "GRANTED")
        result = asyncio.run(perceive(PerceptionRequest(
            user_id="http-user",
            audio={"samples": [0.3, -0.2], "transcript": "hello"},
        )))
        self.assertTrue(result["captured"]["audio"])
        self.assertFalse(result["captured"]["vision"])
        with self.assertRaises(HTTPException):
            asyncio.run(set_consent(ConsentRequest(user_id="http-user", channel="camera", state="MAYBE")))

        from app.main import app

        paths = app.openapi()["paths"]
        for path in (
            "/human_perception/consent",
            "/human_perception/perceive",
            "/human_perception/vision",
            "/human_perception/speech",
            "/human_perception/voice/stream",
            "/human_perception/vitals",
            "/human_perception/writing",
            "/human_perception/calm",
            "/human_perception/performance",
            "/human_perception/rehearsal",
            "/human_perception/focus",
            "/human_perception/state/{user_id}",
        ):
            self.assertIn(path, paths)


if __name__ == "__main__":
    unittest.main()
