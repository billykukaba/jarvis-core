"""Secure backup / restore helpers for local memory ports.

Backups redact secrets. Restore never merges another user's private keys.
No cloud upload.
"""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.cognition import scrub_text
from app.engines import audit_log
from app.privacy.crypto_box import seal_key_configured, seal_text


def export_user_backup(
    port: Any,
    user_id: str,
    *,
    confirm: bool = False,
    seal: bool = False,
) -> dict[str, Any]:
    if not confirm:
        return {
            "status": "BLOCKED",
            "reason": "backup_confirmation_required",
            "backup": None,
            "exported": False,
            "external_send": False,
        }
    raw = port.all_memories(user_id) if hasattr(port, "all_memories") else {}
    if not isinstance(raw, dict):
        raw = {}
    redacted: dict[str, Any] = {}
    for key, value in raw.items():
        if isinstance(value, str):
            redacted[str(key)] = scrub_text(value)
        elif isinstance(value, dict):
            redacted[str(key)] = {
                inner_key: scrub_text(inner_val) if isinstance(inner_val, str) else inner_val
                for inner_key, inner_val in value.items()
            }
        else:
            redacted[str(key)] = value
    payload = {
        "user_id": user_id,
        "entries": redacted,
        "private_bodies_included": True,
        "redacted": True,
        "external_send": False,
    }
    sealed_blob = ""
    if seal:
        if not seal_key_configured():
            return {
                "status": "BLOCKED",
                "reason": "seal_key_missing",
                "backup": None,
                "exported": False,
                "external_send": False,
            }
        sealed = seal_text(str(payload), associated=f"backup:{user_id}")
        sealed_blob = sealed.get("ciphertext") or ""
        payload = {"sealed": True, "ciphertext": sealed_blob, "entries": {}}
    audit_log.record("backup_export", detail={"user_id": user_id, "sealed": bool(seal), "exported": True})
    return {
        "status": "COMPLETED",
        "reason": "",
        "backup": payload,
        "exported": True,
        "external_send": False,
        "sealed": bool(seal),
    }


def restore_user_backup(
    port: Any,
    user_id: str,
    backup: dict[str, Any] | None,
    *,
    confirm: bool = False,
    actor_id: str = "",
) -> dict[str, Any]:
    if not confirm:
        return {"status": "BLOCKED", "reason": "restore_confirmation_required", "restored": 0, "executed": False}
    if actor_id and actor_id != user_id:
        return {"status": "BLOCKED", "reason": "cross_user_restore_forbidden", "restored": 0, "executed": False}
    body = backup if isinstance(backup, dict) else {}
    if body.get("sealed"):
        return {"status": "BLOCKED", "reason": "sealed_restore_not_auto_opened", "restored": 0, "executed": False}
    if body.get("user_id") and body.get("user_id") != user_id:
        return {"status": "BLOCKED", "reason": "backup_user_mismatch", "restored": 0, "executed": False}
    entries = body.get("entries") if isinstance(body.get("entries"), dict) else {}
    count = 0
    for key, value in entries.items():
        port.remember(user_id, str(key), value)
        count += 1
    audit_log.record("backup_restore", detail={"user_id": user_id, "restored": count})
    return {"status": "COMPLETED", "reason": "", "restored": count, "executed": False, "external_send": False}
