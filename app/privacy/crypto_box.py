"""Local seal for sensitive strings. Stdlib only (no extra crypto package).

Uses PBKDF2-HMAC-SHA256 key derivation and an HMAC-authenticated XOR stream.
This is for at-rest field sealing when OMNI_SEAL_KEY is set. It is not a
full-disk encryption product and does not send data externally.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from typing import Any

_ENV = "OMNI_SEAL_KEY"
_ITERATIONS = 50_000
_VERSION = 1


def seal_key_configured() -> bool:
    return bool(os.environ.get(_ENV, "").strip())


def seal_status() -> dict[str, Any]:
    return {
        "configured": seal_key_configured(),
        "algorithm": "pbkdf2_hmac_sha256+hmac_xor_v1",
        "library": "stdlib",
        "license": "Python PSF (stdlib)",
        "external_send": False,
        "values_exposed": False,
    }


def seal_text(plaintext: str, *, associated: str = "") -> dict[str, Any]:
    key = os.environ.get(_ENV, "").strip()
    if not key:
        return {
            "status": "BLOCKED",
            "reason": "seal_key_missing",
            "sealed": False,
            "ciphertext": "",
            "stored_plaintext": False,
        }
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(16)
    material = _derive(key.encode("utf-8"), salt)
    raw = (plaintext or "").encode("utf-8")
    stream = _keystream(material, nonce, len(raw))
    body = bytes(a ^ b for a, b in zip(raw, stream))
    tag = hmac.new(material, salt + nonce + associated.encode("utf-8") + body, hashlib.sha256).digest()
    blob = base64.urlsafe_b64encode(
        bytes([_VERSION]) + salt + nonce + tag + body
    ).decode("ascii")
    return {
        "status": "COMPLETED",
        "reason": "",
        "sealed": True,
        "ciphertext": blob,
        "stored_plaintext": False,
        "algorithm": "pbkdf2_hmac_sha256+hmac_xor_v1",
    }


def open_text(ciphertext: str, *, associated: str = "") -> dict[str, Any]:
    key = os.environ.get(_ENV, "").strip()
    if not key:
        return {"status": "BLOCKED", "reason": "seal_key_missing", "plaintext": "", "verified": False}
    try:
        raw = base64.urlsafe_b64decode((ciphertext or "").encode("ascii"))
        if len(raw) < 1 + 16 + 16 + 32:
            raise ValueError("short")
        if raw[0] != _VERSION:
            raise ValueError("version")
        salt = raw[1:17]
        nonce = raw[17:33]
        tag = raw[33:65]
        body = raw[65:]
        material = _derive(key.encode("utf-8"), salt)
        expected = hmac.new(material, salt + nonce + associated.encode("utf-8") + body, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            return {"status": "FAILED", "reason": "integrity_failed", "plaintext": "", "verified": False}
        stream = _keystream(material, nonce, len(body))
        plain = bytes(a ^ b for a, b in zip(body, stream)).decode("utf-8")
        return {"status": "COMPLETED", "reason": "", "plaintext": plain, "verified": True}
    except Exception:
        return {"status": "FAILED", "reason": "decode_failed", "plaintext": "", "verified": False}


def _derive(secret: bytes, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", secret, salt, _ITERATIONS, dklen=32)


def _keystream(material: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(material, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])
