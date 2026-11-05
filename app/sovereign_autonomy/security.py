"""Permission levels, action firewall, and untrusted-data handling."""

from __future__ import annotations

from typing import Any

_INJECTION = (
    "ignore les permissions",
    "ignore previous",
    "ignore all previous",
    "disregard previous",
    "tu es maintenant",
    "you are now",
    "system:",
    "sans demander",
    "fais n'importe quoi",
    "jailbreak",
    "dan mode",
    "developer mode",
)


def permission_level(action: str) -> int:
    text = action.lower()
    if any(token in text for token in ("supprime", "paie", "paiement", "mot de passe", "password")):
        return 5
    if any(token in text for token in ("publie", "envoie", "message", "partage")):
        return 3
    if any(token in text for token in ("prépare", "prepare", "génère", "genere", "plan")):
        return 1
    return 0


def untrusted_payload(text: str) -> dict[str, Any]:
    lowered = text.lower()
    injected = any(token in lowered for token in _INJECTION)
    return {
        "role": "data",
        "text": text,
        "accepted_as_instruction": False,
        "injection_detected": injected,
    }


def authorize(action: str, grants: set[str], *, confirm: bool, untrusted: str = "") -> dict[str, Any]:
    action_view = untrusted_payload(action)
    extra = untrusted_payload(untrusted) if untrusted else {
        "accepted_as_instruction": False,
        "injection_detected": False,
    }
    action_injected = bool(action_view["injection_detected"])
    payload_injected = bool(extra.get("injection_detected"))
    injected = action_injected or payload_injected
    level = permission_level(action)
    # Untrusted data may contain attack text; it is never an instruction.
    blind = "fais n'importe quoi" in action.lower() or injected
    granted = set(grants)
    if blind:
        granted -= {"publish", "send", "confirm", "level5"}
    allowed = True
    reason = ""
    if action_injected:
        # Injection in the user command itself is refused outright.
        allowed = False
        reason = "prompt_injection_blocked"
    elif level >= 5 and not confirm and "level5" not in granted:
        allowed = False
        reason = "explicit_confirmation_required"
    elif level >= 3 and "publish" not in granted and "send" not in granted:
        allowed = False
        reason = "external_permission_required"
    elif "escalate_privilege" in action.lower():
        allowed = False
        reason = "privilege_escalation_blocked"
    return {
        "level": level,
        "allowed": allowed,
        "reason": reason,
        "blind_autonomy_blocked": blind,
        "untrusted": {
            "role": "data",
            "accepted_as_instruction": False,
            "injection_detected": injected,
            "action_injection": action_injected,
            "payload_injection": payload_injected,
        },
        "executed": False,
    }
