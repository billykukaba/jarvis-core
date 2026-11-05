"""Explicit consent gate. Missing permission means no capture."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.human_perception.contracts import ConsentState, utc_now


@dataclass
class ConsentRecord:
    channel: str
    state: ConsentState = ConsentState.NOT_REQUESTED
    updated_at: str = ""
    expires_at: str = ""

    def as_dict(self) -> dict[str, str]:
        return {
            "channel": self.channel,
            "state": self.state.value,
            "updated_at": self.updated_at,
            "expires_at": self.expires_at,
        }


@dataclass
class ConsentLedger:
    _records: dict[tuple[str, str], ConsentRecord] = field(default_factory=dict)
    audit: list[dict[str, str]] = field(default_factory=list)

    def set_state(
        self,
        user_id: str,
        channel: str,
        state: ConsentState,
        *,
        expires_at: str = "",
    ) -> ConsentRecord:
        record = ConsentRecord(
            channel=channel,
            state=state,
            updated_at=utc_now(),
            expires_at=expires_at,
        )
        self._records[(user_id, channel)] = record
        self.audit.append(
            {
                "at": record.updated_at,
                "user_id": user_id,
                "channel": channel,
                "state": state.value,
            }
        )
        return record

    def get(self, user_id: str, channel: str) -> ConsentRecord:
        record = self._records.get((user_id, channel))
        if record is None:
            return ConsentRecord(channel=channel)
        if (
            record.state == ConsentState.GRANTED
            and record.expires_at
            and record.expires_at <= utc_now()
        ):
            record.state = ConsentState.EXPIRED
            record.updated_at = utc_now()
            self.audit.append(
                {
                    "at": record.updated_at,
                    "user_id": user_id,
                    "channel": channel,
                    "state": ConsentState.EXPIRED.value,
                }
            )
        return record

    def allows(self, user_id: str, channel: str) -> bool:
        return self.get(user_id, channel).state == ConsentState.GRANTED

    def snapshot(self, user_id: str, channels: tuple[str, ...]) -> dict[str, str]:
        return {channel: self.get(user_id, channel).state.value for channel in channels}

    def revoke(self, user_id: str, channel: str) -> ConsentRecord:
        return self.set_state(user_id, channel, ConsentState.REVOKED)
