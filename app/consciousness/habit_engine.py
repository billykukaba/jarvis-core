from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class HabitRecord:
    user_id: str
    activity: str
    hour: int
    frequency_count: int


@dataclass(frozen=True)
class HabitPrediction:
    predicted_activity: str | None
    confidence: float


_HABIT_KEY = "cognitive_super_core.habits"


class HabitEngine:
    def __init__(self, port: Any | None = None) -> None:
        self._habits: dict[str, dict[int, dict[str, int]]] = {}
        self._lock = Lock()
        self._port = port

    def attach_port(self, port: Any) -> None:
        with self._lock:
            self._port = port

    def record_activity(self, user_id: str, activity: str) -> HabitRecord:
        hour = self._current_hour()
        normalized_activity = activity.strip().lower()

        with self._lock:
            user_habits = self._read(user_id)
            hourly_habits = user_habits.setdefault(hour, {})
            hourly_habits[normalized_activity] = hourly_habits.get(normalized_activity, 0) + 1
            self._write(user_id, user_habits)
            return HabitRecord(
                user_id=user_id,
                activity=normalized_activity,
                hour=hour,
                frequency_count=hourly_habits[normalized_activity],
            )

    def get_habits(self, user_id: str) -> list[HabitRecord]:
        with self._lock:
            user_habits = self._read(user_id)
            records = [
                HabitRecord(
                    user_id=user_id,
                    activity=activity,
                    hour=hour,
                    frequency_count=frequency_count,
                )
                for hour, activities in user_habits.items()
                for activity, frequency_count in activities.items()
            ]

        return sorted(records, key=lambda record: (record.hour, record.activity))

    def predict_next_activity(self, user_id: str) -> HabitPrediction:
        hour = self._current_hour()

        with self._lock:
            hourly_habits = self._read(user_id).get(hour, {})
            if not hourly_habits:
                return HabitPrediction(predicted_activity=None, confidence=0.0)

            predicted_activity, frequency_count = max(
                hourly_habits.items(),
                key=lambda item: item[1],
            )
            total_count = sum(hourly_habits.values())

        return HabitPrediction(
            predicted_activity=predicted_activity,
            confidence=frequency_count / total_count,
        )

    def forget_content(self, user_id: str, content: str) -> bool:
        needle = content.strip().lower()
        if not needle:
            return True
        with self._lock:
            data = self._read(user_id)
            for hour in list(data):
                for name in list(data[hour]):
                    if needle in name or name in needle:
                        del data[hour][name]
                if not data[hour]:
                    del data[hour]
            self._write(user_id, data)
            remaining = " ".join(name for activities in data.values() for name in activities)
            return needle not in remaining

    def forget_activity(self, user_id: str, activity: str) -> bool:
        normalized = activity.strip().lower()
        if not normalized:
            return False
        with self._lock:
            data = self._read(user_id)
            removed = False
            for hour in list(data):
                if data[hour].pop(normalized, None) is not None:
                    removed = True
                if not data[hour]:
                    del data[hour]
            self._write(user_id, data)
            return removed

    def forget_user(self, user_id: str) -> int:
        with self._lock:
            data = self._read(user_id)
            count = sum(len(activities) for activities in data.values())
            self._write(user_id, {})
            return count

    def _read(self, user_id: str) -> dict[int, dict[str, int]]:
        if self._port is None:
            return self._habits.setdefault(user_id, {})
        raw = self._port.recall(user_id, _HABIT_KEY)
        parsed: dict[int, dict[str, int]] = {}
        if isinstance(raw, dict):
            for hour, activities in raw.items():
                if not isinstance(activities, dict):
                    continue
                try:
                    hour_number = int(hour)
                except (TypeError, ValueError):
                    continue
                bucket: dict[str, int] = {}
                for name, count in activities.items():
                    if isinstance(name, str) and isinstance(count, int) and not isinstance(count, bool):
                        bucket[name] = count
                if bucket:
                    parsed[hour_number] = bucket
        return parsed

    def _write(self, user_id: str, data: dict[int, dict[str, int]]) -> None:
        if self._port is None:
            self._habits[user_id] = data
            return
        payload = {
            str(hour): dict(activities)
            for hour, activities in data.items()
            if activities
        }
        if payload:
            self._port.remember(user_id, _HABIT_KEY, payload)
            return
        forget = getattr(self._port, "forget_key", None)
        if callable(forget):
            forget(user_id, _HABIT_KEY)
        else:
            self._port.remember(user_id, _HABIT_KEY, {})

    @staticmethod
    def _current_hour() -> int:
        return datetime.now(timezone.utc).hour
