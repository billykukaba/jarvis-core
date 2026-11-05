"""Perception loop: sense, understand, fuse, context, decide, respond, observe, update."""

from __future__ import annotations

from typing import Any

from app.agent_ecosystem.agents import EcoAgent
from app.agent_ecosystem.runtime import AgentTask
from app.human_perception.assist import (
    _insert_request,
    calm_plan,
    focus_shield,
    performance_plan,
    rehearsal,
    writing_copilot,
)
from app.human_perception.audio import analyze_speech, speaker_profile, stream_voice
from app.human_perception.consent import ConsentLedger
from app.human_perception.contracts import CAPTURE_CHANNELS, ConsentState, PerceptionEvent, new_id
from app.human_perception.fusion import fuse
from app.human_perception.signals import vital_scan
from app.human_perception.state import HumanStateEngine
from app.human_perception.vision import analyze_screen, analyze_vision, recognize_identity


class EventBus:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def publish(self, event: PerceptionEvent) -> dict[str, Any]:
        body = event.as_dict()
        payload = dict(body["payload"])
        payload.pop("samples", None)
        payload.pop("optical_samples", None)
        payload.pop("image_ref", None)
        body["payload"] = payload
        self.events.append(body)
        if len(self.events) > 200:
            self.events = self.events[-200:]
        return body


class HumanPerceptionEngine:
    def __init__(self) -> None:
        self.consent = ConsentLedger()
        self.bus = EventBus()
        self.state = HumanStateEngine()

    def set_consent(
        self,
        user_id: str,
        channel: str,
        state: str,
        *,
        expires_at: str = "",
    ) -> dict[str, str]:
        parsed = ConsentState(state)
        record = self.consent.set_state(user_id, channel, parsed, expires_at=expires_at)
        if parsed in {ConsentState.REVOKED, ConsentState.DENIED, ConsentState.EXPIRED}:
            self.state.forget(user_id)
        return record.as_dict()

    def perceive(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        correlation = str(payload.get("correlation_id") or new_id("corr"))
        vision = analyze_vision(user_id, payload.get("vision"), self.consent)
        screen = analyze_screen(user_id, payload.get("screen"), self.consent)
        speech = analyze_speech(user_id, payload.get("audio"), self.consent)
        vitals = vital_scan(user_id, payload.get("vitals"), self.consent)
        identity = recognize_identity(user_id, payload.get("identity"), self.consent)
        self._publish("camera.frame", "vision", vision, correlation, user_id)
        if vision.get("face"):
            self._publish("face.detected", "vision", {"count": vision.get("counts", {}).get("faces", 0)}, correlation, user_id)
        self._publish("voice.final", "audio", {"transcript": speech.get("transcript", ""), "captured": speech.get("captured")}, correlation, user_id)
        sources = list(payload.get("signals") or [])
        if isinstance(payload.get("context_signal"), dict):
            sources.append(payload["context_signal"])
        if vitals.get("captured") and not (vitals.get("heart") or {}).get("available"):
            sources.append({"modality": "vital", "label": "uncertain", "inconclusive": True, "score": 0.2})
        fused = fuse(sources)
        self._publish("emotion.updated", "fusion", fused, correlation, user_id)
        if vitals.get("captured"):
            self._publish("vital.signal.updated", "vital", {"available": (vitals.get("heart") or {}).get("available", False)}, correlation, user_id)
        device = payload.get("device") if isinstance(payload.get("device"), dict) else {}
        placement = EcoAgent().handle(
            AgentTask(
                agent_id="omni_eco",
                objective="placement",
                context={"battery_percent": device.get("battery_percent")},
            )
        )["result"]
        online = bool(device.get("online", True))
        sensitive = bool(payload.get("sensitive_data", True))
        if not online or sensitive or placement.get("economy_mode"):
            execution = "local_edge"
        elif device.get("prefer_cloud"):
            execution = "cloud"
        else:
            execution = "hybrid"
        if not online:
            execution = "local_edge"
        derived = {
            "cognitive": {"label": "context_only", "confidence": fused["confidence"]},
            "emotional": {
                "label": fused["label"],
                "confidence": fused["confidence"],
                "uncertainty": fused["uncertainty"],
                "evidence": fused["evidence"],
            },
            "physical_signal": {
                "available": bool((vitals.get("heart") or {}).get("available")),
                "medical_guarantee": False,
            },
            "conversational": {"transcript": speech.get("transcript") or ""},
            "environmental": {"known": bool(vision.get("counts")), "light": vision.get("light")},
            "performance": {"mode": payload.get("performance_mode") or "idle"},
        }
        state = self.state.update(user_id, derived, self.consent)
        self._publish("user.state.updated", "state", {"retention": state["retention"]}, correlation, user_id)
        decision = "observe_only"
        if fused["contradiction"]:
            decision = "ask_or_wait"
        return {
            "correlation_id": correlation,
            "loop": ["sense", "understand", "fuse", "context", "decide", "respond", "observe", "update"],
            "captured": {
                "vision": bool(vision.get("captured")),
                "audio": bool(speech.get("captured")),
                "vitals": bool(vitals.get("captured")),
                "screen": bool(screen.get("observed")),
            },
            "vision": vision,
            "screen": screen,
            "speech": speech,
            "vitals": vitals,
            "identity": identity,
            "fusion": fused,
            "state": state,
            "decision": decision,
            "response": {
                "text": "Signaux estimés. Aucune mesure médicale n'est garantie.",
                "action_executed": False,
            },
            "edge": {
                "placement": execution,
                "degraded": not online,
                "economy_mode": bool(placement.get("economy_mode")),
                "quantum_hardware": False,
            },
            "security": {
                "raw_video_stored": False,
                "raw_audio_stored": False,
                "transport": "tls_required",
                "at_rest": state["retention"],
                "minimized": True,
            },
            "consents": self.consent.snapshot(user_id, CAPTURE_CHANNELS),
            "certain": False,
        }

    def _publish(self, event_type: str, source: str, payload: dict[str, Any], correlation: str, user_id: str) -> None:
        granted = [
            channel
            for channel in ("camera", "microphone", "vital", "screen")
            if self.consent.allows(user_id, channel)
        ]
        self.bus.publish(
            PerceptionEvent(
                type=event_type,
                source=source,
                payload=payload,
                confidence=float(payload.get("confidence") or 0.4) if isinstance(payload.get("confidence"), (int, float)) else 0.4,
                permissions=granted,
                correlation_id=correlation,
            )
        )


def service_view(engine: HumanPerceptionEngine, name: str, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    if name == "speech":
        return analyze_speech(user_id, payload, engine.consent)
    if name == "stream":
        return stream_voice(user_id, payload, engine.consent)
    if name == "speaker":
        return speaker_profile(user_id, payload, engine.consent)
    if name == "vision":
        return analyze_vision(user_id, payload, engine.consent)
    if name == "screen":
        return analyze_screen(user_id, payload, engine.consent)
    if name == "identity":
        return recognize_identity(user_id, payload, engine.consent)
    if name == "vitals":
        return vital_scan(user_id, payload, engine.consent)
    if name == "writing":
        text = str(payload.get("text") or "")
        mode = str(payload.get("mode") or "").upper()
        if mode in {"INSERT", "REPLACE"} or _insert_request(text):
            payload = {**payload, "insert_authorized": engine.consent.allows(user_id, "writing_insert")}
        return writing_copilot(payload)
    if name == "calm":
        return calm_plan(payload)
    if name == "performance":
        return performance_plan(payload)
    if name == "rehearsal":
        return rehearsal(payload)
    if name == "focus":
        return focus_shield(payload, allowed=engine.consent.allows(user_id, "focus_notifications"))
    return engine.perceive(user_id, payload)
