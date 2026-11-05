"""Gates for OMNI-to-OMNI exchange and collective learning.

Private memory never crosses instances without explicit consent grants.
"""

from __future__ import annotations

from typing import Any

from app.engines import audit_log
from app.privacy.guards import shared_context_view
from app.sovereign_autonomy.security import authorize


def exchange_between_instances(
    *,
    source_user: str,
    target_instance: str,
    payload: dict[str, Any] | None = None,
    grants: list[str] | None = None,
    confirm: bool = False,
    include_private: bool = False,
) -> dict[str, Any]:
    body = payload if isinstance(payload, dict) else {}
    grant_set = set(grants or [])
    decision = authorize(
        f"partage vers {target_instance}",
        grant_set,
        confirm=confirm,
    )
    if include_private:
        audit_log.record(
            "instance_share_blocked",
            detail={"reason": "private_memory_not_exportable", "target": target_instance},
        )
        return {
            "status": "BLOCKED",
            "reason": "private_memory_not_exportable",
            "shared": False,
            "private_included": False,
            "executed": False,
            "source_user": source_user,
            "target_instance": target_instance,
        }
    if "share" not in grant_set or not confirm:
        return {
            "status": "BLOCKED",
            "reason": "explicit_share_consent_required",
            "shared": False,
            "private_included": False,
            "executed": False,
            "authorization": decision,
        }
    view = shared_context_view(
        user_id=source_user,
        preferences=list(body.get("preferences") or []),
        history=list(body.get("history") or []),
        private_memories=list(body.get("private_memories") or []),
        share=True,
    )
    audit_log.record(
        "instance_share_prepared",
        detail={"target": target_instance, "private_included": False, "executed": False},
    )
    return {
        "status": "PREPARED",
        "reason": "local_share_pack_only",
        "shared": False,
        "private_included": False,
        "executed": False,
        "pack": view,
        "sent_external": False,
    }


def collective_learning(
    *,
    user_id: str,
    private_samples: list[str] | None = None,
    consent: bool = False,
    grants: list[str] | None = None,
) -> dict[str, Any]:
    samples = [item for item in (private_samples or []) if isinstance(item, str) and item.strip()]
    if samples and not consent:
        return {
            "status": "BLOCKED",
            "reason": "collective_learning_consent_required",
            "trained": False,
            "private_samples_used": 0,
            "weights_updated": False,
            "executed": False,
            "user_id": user_id,
        }
    if samples and "collective_learn" not in set(grants or []):
        return {
            "status": "BLOCKED",
            "reason": "collective_learning_grant_required",
            "trained": False,
            "private_samples_used": 0,
            "weights_updated": False,
            "executed": False,
        }
    # Even with consent, A9 does not mutate shared weights from private text.
    return {
        "status": "COMPLETED",
        "reason": "private_samples_held_local",
        "trained": False,
        "private_samples_used": 0,
        "weights_updated": False,
        "executed": False,
        "consent": bool(consent),
    }
