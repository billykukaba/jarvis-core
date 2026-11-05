"""Shared contracts for OMNI human perception.

Observations are derived signals. This package does not invent pixels,
medical measurements, or absolute emotion readings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from app.cognitive_super_core.contracts import clamp_confidence, new_id, utc_now

__all__ = [
    "ConsentState",
    "clamp_confidence",
    "new_id",
    "utc_now",
    "Observation",
    "PerceptionEvent",
]


class ConsentState(str, Enum):
    GRANTED = "GRANTED"
    DENIED = "DENIED"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"
    NOT_REQUESTED = "NOT_REQUESTED"


CAPTURE_CHANNELS = (
    "camera",
    "microphone",
    "face",
    "eyes",
    "hands",
    "biometrics",
    "vital",
    "wearable",
    "identity",
    "screen",
    "storage",
    "voice_identity",
    "voice_authentication",
    "writing_insert",
    "focus_notifications",
)


@dataclass
class Observation:
    kind: str
    source: str
    confidence: float
    timestamp: str = ""
    region: dict[str, float] | None = None
    tracking_id: str = ""
    provenance: str = "supplied_observation"
    payload: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        body = {
            "type": self.kind,
            "timestamp": self.timestamp or utc_now(),
            "source": self.source,
            "confidence": clamp_confidence(self.confidence),
            "tracking_id": self.tracking_id,
            "provenance": self.provenance,
            "certain": False,
            **self.payload,
        }
        if self.region is not None:
            body["region"] = dict(self.region)
        return body


@dataclass
class PerceptionEvent:
    type: str
    source: str
    payload: dict[str, Any]
    confidence: float
    permissions: list[str]
    correlation_id: str
    event_id: str = ""
    timestamp: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id or new_id("evt"),
            "timestamp": self.timestamp or utc_now(),
            "source": self.source,
            "type": self.type,
            "payload": self.payload,
            "confidence": clamp_confidence(self.confidence),
            "permissions": list(self.permissions),
            "correlation_id": self.correlation_id,
        }
