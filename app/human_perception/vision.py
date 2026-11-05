"""Vision observations supplied by an authorized client or upstream detector.

This module does not run a pixel model. An image reference without
observations is reported as not detected.
"""

from __future__ import annotations

from typing import Any

from app.agent_ecosystem.agents import CopilotAgent
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.contracts import clamp_confidence
from app.human_perception.consent import ConsentLedger
from app.human_perception.contracts import Observation, utc_now
from app.human_perception.quality import quality_score


def _obs(raw: dict[str, Any], source: str) -> Observation:
    confidence = float(raw.get("confidence") or 0.4)
    tracking = str(raw.get("tracking_id") or "")
    assigned = False
    if not tracking:
        tracking = ""
        assigned = False
    return Observation(
        kind=str(raw.get("type") or "unknown"),
        source=str(raw.get("source") or source),
        confidence=confidence,
        timestamp=str(raw.get("timestamp") or utc_now()),
        region=raw.get("region") if isinstance(raw.get("region"), dict) else None,
        tracking_id=tracking,
        provenance=str(raw.get("provenance") or "supplied_observation"),
        payload={
            "label": raw.get("label") or "",
            "tracking_assigned_here": assigned,
            "quality_score": quality_score(raw.get("quality") if isinstance(raw.get("quality"), dict) else None),
            **({"blinks_per_min": raw["blinks_per_min"]} if isinstance(raw.get("blinks_per_min"), (int, float)) else {}),
        },
    )


def analyze_vision(user_id: str, frame: dict[str, Any] | None, consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "camera"):
        return _blocked("camera")
    data = frame or {}
    source = str(data.get("source") or "unspecified")
    flags = data.get("quality") if isinstance(data.get("quality"), dict) else {}
    raw_items = [item for item in data.get("observations") or [] if isinstance(item, dict)]
    if not raw_items and not data.get("image_ref") and not data.get("video_ref") and not data.get("screen_ref"):
        return {
            "captured": False,
            "reason": "no_visual_input",
            "detector_status": "not_invoked",
            "observations": [],
            "certain": False,
        }
    if not raw_items:
        return {
            "captured": False,
            "reason": "image_reference_without_observations",
            "detector_status": "not_connected",
            "image_ref_retained": False,
            "observations": [],
            "certain": False,
            "quality_score": quality_score(flags),
        }

    observations = []
    for index, raw in enumerate(raw_items):
        item = _obs(raw, source)
        if not item.tracking_id:
            item.tracking_id = f"track_{index + 1}"
            item.payload["tracking_assigned_here"] = True
        if flags:
            item.payload["quality_score"] = quality_score({**flags, **(raw.get("quality") or {})})
            item.confidence = clamp_confidence(item.confidence * (0.45 if flags.get("light") == "low" or flags.get("occlusion") else 1))
        observations.append(item.as_dict())

    faces = [item for item in observations if item["type"] == "face"]
    hands = [item for item in observations if item["type"] in {"hand", "finger"}]
    eyes = [item for item in observations if item["type"] == "eye"]
    objects = [item for item in observations if item["type"] == "object"]
    texts = [item for item in observations if item["type"] == "ocr"]
    return {
        "captured": True,
        "raw_retained": False,
        "certain": False,
        "quality_score": quality_score(flags),
        "light": flags.get("light") or "unknown",
        "occlusion": bool(flags.get("occlusion")),
        "observations": observations,
        "counts": {
            "faces": len(faces),
            "hands": len(hands),
            "eyes": len(eyes),
            "objects": len(objects),
            "ocr": len(texts),
        },
        "face": _faces(user_id, faces, consent),
        "eyes": _eyes(user_id, eyes, flags, consent),
        "hands": _hands(user_id, hands, consent),
        "ocr": {
            "texts": [item.get("label") for item in texts if item.get("label")],
            "engine": "supplied_text" if texts else "not_connected",
        },
        "temporal_tracks": sorted({item["tracking_id"] for item in observations}),
        "capabilities_not_connected": _missing(observations),
    }


def _faces(user_id: str, faces: list[dict[str, Any]], consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "face"):
        return _blocked("face")
    return {
        "detection": "present" if faces else "absent",
        "tracking": [item["tracking_id"] for item in faces],
        "analysis": [
            {
                "tracking_id": item["tracking_id"],
                "expression": item.get("label") or "unspecified",
                "confidence": item["confidence"],
                "certain": False,
            }
            for item in faces
        ],
        "identity_recognition": "separate_permission",
    }


def recognize_identity(user_id: str, candidate: dict[str, Any] | None, consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "identity"):
        return _blocked("identity")
    data = candidate or {}
    score = clamp_confidence(float(data.get("confidence") or 0))
    name = str(data.get("name") or "")
    if not name or score < 0.8:
        return {
            "status": "uncertain",
            "name": "",
            "confidence": score,
            "certain": False,
            "reason": "below_threshold_or_missing_candidate",
        }
    return {
        "status": "possible_match",
        "name": name,
        "confidence": score,
        "certain": False,
        "provenance": "supplied_candidate",
    }


def _eyes(user_id: str, eyes: list[dict[str, Any]], flags: dict[str, Any], consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "eyes"):
        return _blocked("eyes")
    if not eyes or flags.get("light") == "low" or flags.get("occlusion"):
        return {
            "status": "insufficient_quality",
            "signal": None,
            "confidence": 0.2,
            "quality_score": quality_score(flags),
            "medical_diagnosis": False,
        }
    blinks = [item.get("blinks_per_min") for item in eyes if isinstance(item.get("blinks_per_min"), (int, float))]
    fatigue = "uncertain"
    if blinks and blinks[0] >= 25:
        fatigue = "elevated_visual_fatigue_estimate"
    return {
        "status": "estimated",
        "signal": eyes[0].get("label") or "gaze_unspecified",
        "blinks_per_min": blinks[0] if blinks else None,
        "fatigue_estimate": fatigue,
        "confidence": eyes[0]["confidence"],
        "quality_score": quality_score(flags),
        "medical_diagnosis": False,
        "certain": False,
    }


def _hands(user_id: str, hands: list[dict[str, Any]], consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "hands"):
        return _blocked("hands")
    if not hands:
        return {"status": "absent", "gestures": [], "control_ready": False}
    gestures = [str(item.get("label")) for item in hands if item.get("label")]
    return {
        "status": "present",
        "count": len(hands),
        "gestures": gestures,
        "prepared_interactions": ["gesture_control", "sign_based", "ui_control", "creative", "future_ar"],
        "control_executed": False,
        "certain": False,
    }


def analyze_screen(user_id: str, screen: dict[str, Any] | None, consent: ConsentLedger) -> dict[str, Any]:
    if not consent.allows(user_id, "screen"):
        return _blocked("screen")
    data = screen or {}
    elements = [str(item) for item in data.get("elements") or []]
    if not elements and not data.get("text"):
        return {
            "observed": False,
            "reason": "screen_not_observed",
            "control_taken": False,
        }
    guidance = CopilotAgent().handle(
        AgentTask(
            agent_id="omni_copilot",
            objective="Décrire l'écran.",
            context={"elements": elements},
        )
    )
    return {
        "observed": True,
        "elements": elements,
        "text": data.get("text") or "",
        "steps": guidance["result"]["steps"],
        "clicked": False,
        "control_taken": False,
        "executor_ready": False,
        "certain": False,
    }


def _missing(observations: list[dict[str, Any]]) -> list[str]:
    present = {item["type"] for item in observations}
    missing = []
    for kind, label in (
        ("object", "segmentation"),
        ("pose", "pose_estimation"),
        ("ocr", "ocr"),
    ):
        if kind not in present:
            missing.append(label)
    return missing


def _blocked(channel: str) -> dict[str, Any]:
    return {
        "captured": False,
        "reason": "consent_required",
        "channel": channel,
        "state": "not_granted",
        "observations": [],
    }
