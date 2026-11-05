"""Ephemeral mailbox for a direct call between two FUNET devices.

The mailbox keeps one offer, one answer, and one ICE payload in memory.
It does not open a microphone, a camera, or a media relay. Nothing is written
to disk. A stored signal is not a completed call.
"""

from __future__ import annotations

STUN_SERVER = "stun:stun.l.google.com:19302"
_ROLES = {"offer", "answer", "ice"}
_BOX: dict[tuple[str, str], dict[str, str]] = {}


def put_signal(user_id: str, session_id: str, role: str, payload: str) -> dict[str, object]:
    if role not in _ROLES or not user_id.strip() or not session_id.strip() or not payload.strip():
        return {"stored": False, "reason": "missing", "media": False, "turn_configured": False, "stun": STUN_SERVER}
    if len(payload) > 100_000:
        return {"stored": False, "reason": "too_large", "media": False, "turn_configured": False, "stun": STUN_SERVER}
    _BOX.setdefault((user_id, session_id), {})[role] = payload
    return {"stored": True, "media": False, "turn_configured": False, "stun": STUN_SERVER, "webrtc_media": False}


def read_signal(user_id: str, session_id: str, role: str) -> dict[str, object]:
    payload = _BOX.get((user_id, session_id), {}).get(role, "")
    return {"payload": payload, "media": False, "turn_configured": False, "stun": STUN_SERVER}


def drop_session(user_id: str, session_id: str) -> None:
    _BOX.pop((user_id, session_id), None)
