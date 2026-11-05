"""Capabilities added by the sovereign autonomy layer."""

from __future__ import annotations


def sovereign_capability_specs() -> list[tuple[str, str, str]]:
    provider = "app.sovereign_autonomy"
    return [
        ("sovereign_missions", "Persistent autonomous missions", provider),
        ("omni_action_firewall", "Action firewall and permission levels", provider),
        ("omni_self_healing", "Detect, isolate, fallback; no source rewrite", provider),
        ("funet_context", "Minimized FUNET event context", provider),
    ]
