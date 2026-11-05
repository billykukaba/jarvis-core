"""Supplied vital series. No sensor is read and no medical claim is made.

optical_samples and respiration_samples are numbers the caller already has.
A wearable heart rate is repeated only when that channel is allowed.
"""

from __future__ import annotations

from typing import Any

from app.human_perception.consent import ConsentLedger


_LOW_BPM = 40.0
_HIGH_BPM = 180.0


def vital_scan(
    user_id: str,
    payload: dict[str, Any] | None,
    consent: ConsentLedger,
) -> dict[str, Any]:
    if not consent.allows(user_id, "vital"):
        return _empty(captured=False, reason="consent_required")
    data = payload if isinstance(payload, dict) else {}
    if not data:
        return _empty(captured=False, reason="no_vital_input")

    wearable_used = False
    heart = {"available": False, "medical_guarantee": False}
    wearable = data.get("wearable") if isinstance(data.get("wearable"), dict) else None
    if wearable is not None and consent.allows(user_id, "wearable"):
        rate = wearable.get("heart_rate")
        if isinstance(rate, (int, float)) and not isinstance(rate, bool):
            wearable_used = True
            heart = {
                "available": True,
                "heart_rate_estimate": float(rate),
                "method": "wearable_supplied",
                "medical_guarantee": False,
            }

    if not wearable_used:
        blocked = _optical_block(data)
        if blocked:
            heart["reason"] = blocked
        else:
            estimate = _dominant_bpm(
                _series(data.get("optical_samples")),
                _rate(data.get("sample_rate_hz")),
            )
            if estimate is None:
                heart["reason"] = "conditions_not_exploitable"
            else:
                heart = {
                    "available": True,
                    "heart_rate_estimate": round(estimate, 1),
                    "method": "supplied_sample_period",
                    "medical_guarantee": False,
                }

    quality = data.get("quality") if isinstance(data.get("quality"), dict) else {}
    respiration = {
        "available": _series_usable(
            _series(data.get("respiration_samples")),
            _rate(data.get("sample_rate_hz")),
        )
        and not quality.get("motion")
        and str(quality.get("light") or "") != "low",
        "medical_diagnosis": False,
    }
    return {
        "captured": True,
        "medical_guarantee": False,
        "heart": heart,
        "respiration": respiration,
        "wearable_used": wearable_used,
        "raw_retained": False,
    }


def _empty(*, captured: bool, reason: str) -> dict[str, Any]:
    return {
        "captured": captured,
        "reason": reason,
        "medical_guarantee": False,
        "heart": {
            "available": False,
            "medical_guarantee": False,
            "reason": reason,
        },
        "respiration": {"available": False, "medical_diagnosis": False},
        "wearable_used": False,
        "raw_retained": False,
    }


def _optical_block(data: dict[str, Any]) -> str:
    if data.get("face_present") is False:
        return "face_absent"
    if data.get("require_finger") and not data.get("finger_present"):
        return "finger_absent"
    quality = data.get("quality") if isinstance(data.get("quality"), dict) else {}
    if quality.get("motion") or str(quality.get("light") or "") == "low":
        return "conditions_not_exploitable"
    return ""


def _series(value: Any) -> list[float]:
    if not isinstance(value, list):
        return []
    series: list[float] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return []
        series.append(float(item))
    return series


def _rate(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    return float(value)


def _series_usable(samples: list[float], sample_rate: float) -> bool:
    if sample_rate <= 0 or not samples:
        return False
    if len(samples) / sample_rate < 60.0 / _LOW_BPM:
        return False
    mean = sum(samples) / len(samples)
    variance = sum((item - mean) ** 2 for item in samples) / len(samples)
    return variance >= 1e-4


def _dominant_bpm(samples: list[float], sample_rate: float) -> float | None:
    if not _series_usable(samples, sample_rate):
        return None
    mean = sum(samples) / len(samples)
    centered = [item - mean for item in samples]
    min_lag = max(1, int(sample_rate * 60.0 / _HIGH_BPM))
    max_lag = min(len(centered) - 1, int(sample_rate * 60.0 / _LOW_BPM))
    if max_lag <= min_lag:
        return None
    best_lag = 0
    best = 0.0
    for lag in range(min_lag, max_lag + 1):
        score = sum(
            centered[index] * centered[index + lag]
            for index in range(len(centered) - lag)
        )
        if score > best:
            best = score
            best_lag = lag
    if best_lag == 0:
        return None
    return 60.0 * sample_rate / best_lag
