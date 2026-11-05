"""Public views and HITL helpers for sovereign missions.

Does not invent success. External execution flags stay false unless the
sovereign runtime itself marks them.
"""

from __future__ import annotations

from typing import Any

from app.sovereign_autonomy.security import authorize, permission_level


def public_mission(mission: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(mission, dict):
        return {
            "mission_id": "",
            "state": "missing",
            "subtasks": [],
            "agents": [],
            "executed_external": False,
            "claimed_success": False,
            "requires_human": True,
            "model_used": False,
        }
    result = mission.get("final_result") if isinstance(mission.get("final_result"), dict) else {}
    tasks = []
    for item in mission.get("subtasks") or []:
        if not isinstance(item, dict):
            continue
        tasks.append({
            "task_id": item.get("task_id") or "",
            "action": item.get("action") or "",
            "agent": item.get("agent") or "",
            "status": item.get("status") or "",
            "depends_on": list(item.get("depends_on") or []),
            "verified": bool(item.get("verified")),
            "executed": bool(item.get("executed")),
        })
    state = str(mission.get("state") or "")
    requires_human = state in {"PAUSED", "ESCALATED", "WAITING"} or bool(
        (mission.get("verification") or {}).get("reason") in {
            "explicit_confirmation_required",
            "external_permission_required",
            "privilege_escalation_blocked",
        }
    )
    return {
        "mission_id": str(mission.get("mission_id") or ""),
        "state": state,
        "objective": str(mission.get("objective") or mission.get("user_goal") or ""),
        "subtasks": tasks,
        "agents": list(mission.get("agents") or []),
        "permission_level": mission.get("permission_level"),
        "executed_external": bool(mission.get("executed_external")),
        "frames_rendered": bool(mission.get("frames_rendered")),
        "source_modified": bool(mission.get("source_modified")),
        "claimed_success": bool(result.get("claimed_success")),
        "result_text": str(result.get("text") or ""),
        "failures": list(mission.get("failures") or []),
        "corrections": list(mission.get("corrections") or []),
        "requires_human": requires_human,
        "authorizes_action": False,
        "model_used": False,
        "published": False,
        "sent": False,
    }


def preview_authorization(goal: str, *, grants: list[str] | None = None, confirm: bool = False) -> dict[str, Any]:
    decision = authorize(goal, set(grants or []), confirm=confirm)
    return {
        "level": permission_level(goal),
        "allowed": bool(decision.get("allowed")),
        "reason": str(decision.get("reason") or ""),
        "blind_autonomy_blocked": bool(decision.get("blind_autonomy_blocked")),
        "executed": False,
        "confirm_required": permission_level(goal) >= 5 and not confirm,
    }
