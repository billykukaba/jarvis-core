"""Modules 51–60 of the construction roadmap.

Modules 1–50 keep their existing owners. These ten modules plan, coordinate,
and refuse external execution. No paid model and no cloud provider is called.
"""

from __future__ import annotations

from typing import Any

from app.cognitive_super_core.cognition import MissionEngine
from app.cognitive_super_core.contracts import MissionState, TaskNode
from app.cognitive_super_core.memory_layer import MemoryGenome
from app.engines.registry import list_engines
from app.personal_assistant.assistant import summarize_messages

_HIGH = ("publie", "envoie", "paie", "supprime", "external")
_DIRECTOR = (
    "idée",
    "concept",
    "scénario",
    "storyboard",
    "images",
    "musique",
    "voix",
    "avatar",
    "montage",
    "sous-titres",
    "traduction",
    "thumbnail",
    "validation",
    "publication",
)


class _RamPort:
    def __init__(self) -> None:
        self.data: dict[str, dict[str, Any]] = {}

    def remember(self, user_id: str, key: str, value: Any) -> None:
        self.data.setdefault(user_id, {})[key] = value

    def recall(self, user_id: str, key: str) -> Any | None:
        return self.data.get(user_id, {}).get(key)

    def all_memories(self, user_id: str) -> dict[str, Any]:
        return dict(self.data.get(user_id, {}))


def list_modules() -> list[dict[str, Any]]:
    rows = [{"module": index, "name": f"existing_{index}", "implemented_here": False} for index in range(1, 51)]
    rows.extend(
        {"module": number, "name": name, "implemented_here": True}
        for number, name in (
            (51, "advanced_planning"),
            (52, "agent_collaboration"),
            (53, "visual_identity"),
            (54, "avatar_presence"),
            (55, "federation"),
            (56, "generative_media"),
            (57, "creative_director"),
            (58, "scene_understanding"),
            (59, "collective_session"),
            (60, "capability_synthesis"),
        )
    )
    return rows


def run_module(module: int, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    handler = _HANDLERS.get(module)
    if handler is None:
        return {
            "module": module,
            "status": "FAILED",
            "result": {"reason": "unknown_module", "llm_used": False, "azure_used": False},
            "external_execution": False,
        }
    status, result = handler(payload or {})
    result["llm_used"] = False
    result["azure_used"] = False
    return {"module": module, "status": status, "result": result, "external_execution": False}


def _planning(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    text = str(payload.get("text") or "objectif")
    engine = MissionEngine(MemoryGenome(_RamPort()))
    mission = engine.create("roadmap-local", text, priority=str(payload.get("priority") or "normal"))
    operation = str(payload.get("operation") or "plan")
    if operation == "pause":
        mission.transition(MissionState.RUNNING)
        mission = engine.pause("roadmap-local", mission.mission_id) or mission
    elif operation == "resume":
        mission.transition(MissionState.RUNNING)
        mission = engine.pause("roadmap-local", mission.mission_id) or mission
        mission = engine.resume("roadmap-local", mission.mission_id) or mission
    elif operation == "cancel":
        mission = engine.cancel("roadmap-local", mission.mission_id) or mission
    high = any(token in text.lower() for token in _HIGH)
    approved = str(payload.get("approved_action") or "")
    if high and approved != text:
        status = "BLOCKED"
        validation = "required"
    else:
        status = "COMPLETED"
        validation = "not_required"
    nodes = [
        TaskNode(
            task_id=f"task-{index}",
            name=name,
            status="PREPARED",
            depends_on=[] if index == 0 else [f"task-{index - 1}"],
            timeout_ms=30000,
        ).as_dict()
        for index, name in enumerate(mission.subtasks)
    ]
    return status, {
        "objective": mission.objective,
        "plan": list(mission.subtasks),
        "tasks": nodes,
        "mission_state": mission.state,
        "risk": "high" if high else "low",
        "human_validation": validation,
        "executed": False,
        "persisted_to_user_disk": False,
    }


def _collaboration(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    roles = _strings(payload.get("roles")) or ["research", "planning", "security", "creative"]
    high = any(token in str(payload.get("text") or "").lower() for token in _HIGH)
    approved = str(payload.get("approved_action") or "") == str(payload.get("text") or "")
    steps = []
    status = "COMPLETED"
    for role in roles:
        if role == "security" and high and not approved:
            steps.append({"role": role, "status": "BLOCKED"})
            status = "BLOCKED"
            break
        steps.append({"role": role, "status": "PREPARED", "executed": False})
    return status, {"steps": steps, "final_owner": "OMNI", "swarm_spawned": False}


def _identity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not payload.get("consent"):
        return "BLOCKED", {"samples_taken": False, "reason": "consent_required"}
    appearance = str(payload.get("appearance") or "emoji_face")
    return "COMPLETED", {"appearance": appearance, "body": False, "recognized": False, "image_read": False}


def _presence(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    voice = str(payload.get("voice") or "feminine")
    if voice not in {"feminine", "custom"}:
        voice = "feminine"
    return "COMPLETED", {
        "voice_default": "feminine",
        "voice": voice,
        "audio_written": False,
        "lip_sync_rendered": False,
        "rendered": False,
    }


def _federation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if not payload.get("share"):
        return "BLOCKED", {"private_memory_read": False, "memories_merged": False, "reason": "share_not_authorized"}
    return "COMPLETED", {
        "shared": _strings(payload.get("authorized")),
        "private_memory_read": False,
        "memories_merged": False,
    }


def _media(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "NOT_CONNECTED", {"images_written": False, "videos_written": False}


def _director(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", {
        "objective": str(payload.get("text") or ""),
        "steps": list(_DIRECTOR),
        "frames_rendered": False,
        "published": False,
    }


def _scene(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    del payload
    return "NOT_CONNECTED", {"frames_read": False, "events_detected": False}


def _session(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    lines = [str(item) for item in payload.get("lines") or [] if isinstance(item, str)]
    summary = summarize_messages(lines)
    decisions = [line.strip() for line in lines if line.strip().lower().startswith(("décision:", "decision:"))]
    retain = bool(payload.get("retain"))
    return "COMPLETED", {
        "summary": summary["summary"],
        "decisions": decisions,
        "context_retained": retain,
        "medical_advice": False,
    }


def _synthesis(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    known = {row["engine_id"] for row in list_engines()}
    requested = _strings(payload.get("capabilities"))
    return "COMPLETED", {
        "matched": [item for item in requested if item in known],
        "missing": [item for item in requested if item not in known],
        "new_capability_created": False,
    }


_HANDLERS = {
    51: _planning,
    52: _collaboration,
    53: _identity,
    54: _presence,
    55: _federation,
    56: _media,
    57: _director,
    58: _scene,
    59: _session,
    60: _synthesis,
}


def _strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]
