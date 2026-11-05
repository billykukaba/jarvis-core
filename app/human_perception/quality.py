"""Signal quality. A weak signal must not outweigh a reliable one."""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.contracts import clamp_confidence


def quality_score(flags: dict[str, Any] | None) -> float:
    data = flags or {}
    score = 0.75
    light = str(data.get("light") or "unknown")
    if light == "low":
        score -= 0.35
    elif light == "unknown":
        score -= 0.2
    if data.get("occlusion"):
        score -= 0.3
    if data.get("motion"):
        score -= 0.25
    if data.get("silence"):
        score -= 0.4
    if data.get("noise"):
        score -= 0.25
    if data.get("stable") is True:
        score += 0.1
    return round(max(0.05, min(score, 0.95)), 4)


def freshness_factor(age_seconds: float | None) -> float:
    if age_seconds is None:
        return 0.6
    if age_seconds <= 2:
        return 1.0
    if age_seconds <= 10:
        return 0.55
    return 0.2


def source_weight(confidence: float, flags: dict[str, Any] | None, age_seconds: float | None) -> float:
    return round(
        clamp_confidence(confidence) * quality_score(flags) * freshness_factor(age_seconds),
        4,
    )
