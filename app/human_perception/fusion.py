"""Timestamped multimodal fusion. Contradictions stay visible."""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.contracts import clamp_confidence
from app.human_perception.quality import source_weight


def fuse(sources: list[dict[str, Any]]) -> dict[str, Any]:
    usable = []
    inconclusive = []
    for source in sources:
        if not isinstance(source, dict):
            continue
        if source.get("inconclusive") or source.get("label") in {None, "", "uncertain"}:
            inconclusive.append(str(source.get("modality") or "unknown"))
            continue
        weight = source_weight(
            float(source.get("score") or source.get("confidence") or 0.3),
            source.get("quality") if isinstance(source.get("quality"), dict) else {"stable": True},
            source.get("age_seconds") if isinstance(source.get("age_seconds"), (int, float)) else None,
        )
        usable.append({**source, "weight": weight})
    if not usable:
        return {
            "label": "uncertain",
            "stress_estimate": None,
            "confidence": 0.2,
            "uncertainty": 0.8,
            "evidence": inconclusive or ["no_usable_signal"],
            "contradiction": False,
            "certain": False,
        }
    totals: dict[str, float] = {}
    for source in usable:
        label = str(source.get("label"))
        totals[label] = totals.get(label, 0.0) + float(source["weight"])
    ranked = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    winner, winner_weight = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0.0
    contradiction = second > 0 and winner_weight > 0 and (second / (winner_weight + second)) > 0.35
    mass = sum(totals.values()) or 1
    confidence = clamp_confidence((winner_weight / mass) * (0.55 if contradiction else 0.85))
    if inconclusive:
        confidence = clamp_confidence(confidence * 0.8)
    label = "uncertain" if contradiction else winner
    stress_scores = [
        float(source.get("score") or 0) * float(source["weight"])
        for source in usable
        if source.get("label") == "stressed"
    ]
    stress_weights = [float(source["weight"]) for source in usable if source.get("label") == "stressed"]
    stress = None
    if stress_weights:
        stress = round(sum(stress_scores) / sum(stress_weights), 4)
    return {
        "label": label,
        "stress_estimate": stress,
        "confidence": confidence,
        "uncertainty": round(1 - confidence, 4),
        "evidence": [
            f"{source.get('modality')}:{source.get('label')}:{source['weight']}" for source in usable
        ] + [f"inconclusive:{name}" for name in inconclusive],
        "contradiction": contradiction,
        "weights": {key: round(value, 4) for key, value in totals.items()},
        "certain": False,
        "perfect_emotion_reading": False,
    }
