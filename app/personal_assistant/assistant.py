"""Local reading of text the caller already has.

These helpers do not listen to a microphone, read a screen, send a message,
or call a language model.
"""

from __future__ import annotations

import re

_COMMAND_SPLIT = re.compile(
    r"\s*(?:;|\bpuis\b|\bet ensuite\b|\band then\b)\s*",
    re.IGNORECASE,
)
_HIGH = (
    "urgent",
    "paiement",
    "paie",
    "sécurité",
    "securite",
    "security",
    "mot de passe",
    "password",
    "maintenant",
)
_LOW = ("promo", "newsletter", "publicité", "publicite", "suggestion")


def split_commands(text: str) -> list[str]:
    parts = [part.strip(" .") for part in _COMMAND_SPLIT.split(text) if part.strip(" .")]
    return parts


def notification_priority(title: str, message: str) -> str:
    blob = f"{title} {message}".lower()
    if any(token in blob for token in _HIGH):
        return "high"
    if any(token in blob for token in _LOW):
        return "low"
    return "normal"


def session_link(
    *,
    packets_received: int,
    packets_expected: int,
    transcript: str = "",
) -> dict[str, object]:
    expected = max(0, packets_expected)
    received = max(0, min(packets_received, expected)) if expected else max(0, packets_received)
    missing = max(0, expected - received)
    return {
        "missing_packets": missing,
        "reconnect_after_ms": 1000 if missing else 0,
        "captions": transcript.strip(),
        "media_reconstructed": False,
        "words_reconstructed": False,
        "translation": "not_connected",
        "spatial_audio": "not_connected",
        "lip_sync": "not_connected",
    }


def compute_placement(*, online: bool, battery_percent: float | None) -> dict[str, object]:
    low_battery = isinstance(battery_percent, (int, float)) and not isinstance(battery_percent, bool) and battery_percent < 20
    if not online or low_battery:
        choice = "local_edge"
    else:
        choice = "local_or_cloud"
    return {
        "placement": choice,
        "low_battery": low_battery,
        "p2p": False,
        "federated_learning": False,
        "quantum_hardware": False,
    }


def suspicious_message(text: str) -> dict[str, object]:
    lowered = text.lower()
    reasons: list[str] = []
    if any(token in lowered for token in ("mot de passe", "password", "seed phrase", "wallet")):
        reasons.append("credential_request")
    if "http://" in lowered or "bit.ly" in lowered or "tinyurl" in lowered:
        reasons.append("untrusted_link")
    return {
        "flagged": bool(reasons),
        "reasons": reasons,
        "blocked_automatically": False,
        "security_guarantee": False,
    }


def meeting_prep(event_name: str) -> dict[str, object]:
    name = event_name.strip() or "rencontre"
    return {
        "event": name,
        "checklist": ["relire le sujet", "préparer une question", "vérifier l'heure"],
        "medical_advice": False,
        "scanner": "not_connected",
    }


def summarize_messages(messages: list[str], limit: int = 3) -> dict[str, object]:
    cleaned = [item.strip() for item in messages if isinstance(item, str) and item.strip()]
    shown = cleaned[: max(0, limit)]
    return {
        "summary": " | ".join(shown),
        "count": len(cleaned),
        "shown": len(shown),
        "model_used": False,
    }
