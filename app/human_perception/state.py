"""Current user state from derived signals only."""

from __future__ import annotations

from typing import Any

from app.human_perception.consent import ConsentLedger
from app.human_perception.contracts import new_id, utc_now


class HumanStateEngine:
    def __init__(self) -> None:
        self._states: dict[str, dict[str, Any]] = {}

    def update(
        self,
        user_id: str,
        derived: dict[str, Any],
        consent: ConsentLedger,
    ) -> dict[str, Any]:
        state = {
            "state_id": new_id("state"),
            "updated_at": utc_now(),
            "raw_observations_stored": False,
            "categories": {
                "cognitive": derived.get("cognitive") or {"label": "unknown", "confidence": 0.2},
                "emotional": derived.get("emotional") or {"label": "uncertain", "confidence": 0.2},
                "physical_signal": derived.get("physical_signal") or {"available": False},
                "conversational": derived.get("conversational") or {"transcript": ""},
                "environmental": derived.get("environmental") or {"known": False},
                "performance": derived.get("performance") or {"mode": "idle"},
            },
            "consent": {
                "storage": consent.get(user_id, "storage").state.value,
            },
            "retention": "derived_session" if consent.allows(user_id, "storage") else "not_retained",
            "expires_at": derived.get("expires_at") or "",
            "privacy": {
                "raw_video": False,
                "raw_audio": False,
                "biometrics_stored": False,
            },
        }
        if consent.allows(user_id, "storage"):
            self._states[user_id] = state
        else:
            self._states.pop(user_id, None)
        return state

    def get(self, user_id: str) -> dict[str, Any] | None:
        return self._states.get(user_id)

    def forget(self, user_id: str) -> dict[str, Any]:
        removed = self._states.pop(user_id, None) is not None
        return {"user_id": user_id, "forgotten": True, "had_state": removed, "raw_deleted": True}
