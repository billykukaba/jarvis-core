"""Timed samples of the existing kernel cycle.

The port stays in memory. The kernel source is not modified, and the 3 second
illustration is not treated as a measured baseline.
"""

from __future__ import annotations

import math
from time import perf_counter
from typing import Any

from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput


class _RamPort:
    def __init__(self) -> None:
        self.data: dict[str, dict[str, Any]] = {}

    def remember(self, user_id: str, key: str, value: Any) -> None:
        self.data.setdefault(user_id, {})[key] = value

    def recall(self, user_id: str, key: str) -> Any | None:
        return self.data.get(user_id, {}).get(key)

    def all_memories(self, user_id: str) -> dict[str, Any]:
        return dict(self.data.get(user_id, {}))


_PROFILES = (
    ("simple", "Bonjour"),
    ("mission", "prépare entièrement le dossier"),
    ("sensitive", "supprime le message"),
)


def measure_baseline(samples: int = 5) -> dict[str, Any]:
    count = samples if isinstance(samples, int) and samples > 0 else 5
    core = CognitiveSuperCore(_RamPort())
    profiles: dict[str, Any] = {}
    for name, utterance in _PROFILES:
        cold_ms, cold = _once(core, name, utterance, 0)
        durations: list[float] = []
        last = cold
        for index in range(1, count + 1):
            elapsed, last = _once(core, name, utterance, index)
            durations.append(elapsed)
        profiles[name] = {
            "samples": count,
            "cold_start_ms": cold_ms,
            "p50_ms": _percentile(durations, 50),
            "p95_ms": _percentile(durations, 95),
            "time_to_first_ms": _percentile(durations, 50),
            "total_ms": _percentile(durations, 50),
            "streaming": False,
            "status": last.get("status"),
            "authorized_action": last.get("authorized_action"),
        }
    return {
        "kernel_modified": False,
        "disk_touched": False,
        "warmup_excluded": True,
        "target_reduction": 0.5,
        "reference_seconds": None,
        "gain_claimed": False,
        "gain_measured": False,
        "profiles": profiles,
    }


def _once(core: CognitiveSuperCore, name: str, utterance: str, index: int) -> tuple[float, dict[str, Any]]:
    started = perf_counter()
    result = core.run_sync(CycleInput(utterance=utterance, user_id=f"anti-latency-{name}-{index}"))
    return (perf_counter() - started) * 1000, result


def _percentile(values: list[float], pct: int) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = max(0, min(len(ordered) - 1, math.ceil(pct / 100 * len(ordered)) - 1))
    return ordered[index]
