"""A7 entry that reuses SovereignRuntime and the existing cognitive cycle.

Missions become CycleInput signals. No second orchestrator, no private
memory store, and no external action without sovereign authorization.
"""

from __future__ import annotations

from typing import Any

from app.collaboration.bridge import preview_authorization, public_mission
from app.cognitive_super_core.orchestration import CycleInput
from app.sovereign_autonomy.engine import SovereignRuntime


class AutonomyAssist:
    def __init__(self, core: Any, memory: Any | None = None, searcher: Any | None = None) -> None:
        self.core = core
        self.memory = memory
        self.searcher = searcher

    def mission(
        self,
        user_id: str,
        goal: str = "",
        *,
        action: str = "start",
        mission_id: str = "",
        grants: list[str] | None = None,
        confirm: bool = False,
        pause_after: int | None = None,
        sensitive_execute: bool = False,
    ) -> dict[str, Any]:
        return assist_mission(
            self.core,
            user_id,
            goal,
            memory=self.memory,
            action=action,
            mission_id=mission_id,
            grants=grants,
            confirm=confirm,
            pause_after=pause_after,
            sensitive_execute=sensitive_execute,
            searcher=self.searcher,
        )


def assist_mission(
    core: Any,
    user_id: str,
    goal: str = "",
    *,
    memory: Any | None = None,
    action: str = "start",
    mission_id: str = "",
    grants: list[str] | None = None,
    confirm: bool = False,
    pause_after: int | None = None,
    sensitive_execute: bool = False,
    searcher: Any | None = None,
) -> dict[str, Any]:
    port = memory if memory is not None else _memory_for(core)
    runtime = SovereignRuntime(port, orchestrator=_orchestrator_for(core, searcher))
    mode = (action or "start").strip().lower()
    mission: dict[str, Any] | None = None
    if mode == "status":
        mission = runtime.load(user_id, mission_id) if mission_id else None
    elif mode == "resume":
        mission = runtime.resume(user_id, mission_id) if mission_id else None
    elif mode == "cancel":
        mission = runtime.cancel(user_id, mission_id) if mission_id else None
    else:
        text = goal.strip()
        if not text:
            preview = preview_authorization("", grants=grants, confirm=confirm)
            signal = {
                **public_mission(None),
                **preview,
                "state": "preview",
                "requires_human": True,
            }
            return _cycle_bundle(core, user_id, "Statut de la mission autonome.", signal, sensitive_execute)
        mission = runtime.start(
            user_id,
            text,
            grants=grants,
            confirm=confirm or sensitive_execute,
            pause_after=pause_after,
        )

    signal = public_mission(mission)
    if mission is None:
        signal["state"] = "missing"
        signal["requires_human"] = True
        utterance = goal.strip() or f"Statut de la mission {mission_id}".strip() or "Statut de la mission autonome."
    else:
        utterance = goal.strip() or mission.get("user_goal") or f"Mission autonome {mission.get('mission_id')}"
        if mode == "cancel":
            utterance = f"Annule la mission {mission.get('mission_id')}"
        elif mode == "resume":
            utterance = f"Reprends la mission {mission.get('mission_id')}"
        elif mode == "status":
            utterance = f"Statut de la mission {mission.get('mission_id')}"
        else:
            utterance = f"Mission autonome : {utterance}"

    return _cycle_bundle(core, user_id, utterance, signal, sensitive_execute)


def _cycle_bundle(
    core: Any,
    user_id: str,
    utterance: str,
    signal: dict[str, Any],
    sensitive_execute: bool,
) -> dict[str, Any]:
    cycle = core.run_sync(
        CycleInput(
            utterance=utterance,
            user_id=user_id,
            signals={"autonomy": signal},
            sensitive_execute=sensitive_execute,
        )
    )
    public = cycle.get("autonomy") or signal
    return {
        "status": cycle.get("status"),
        "capability_id": cycle.get("capability_id"),
        "user_visible": cycle.get("user_visible") or "",
        "reply": cycle.get("reply"),
        "authorized_action": bool(cycle.get("authorized_action")),
        "autonomy": public,
        "mission_id": public.get("mission_id") or "",
        "mission_state": public.get("state") or "",
        "executed_external": bool(public.get("executed_external")),
        "claimed_success": bool(public.get("claimed_success")),
        "requires_human": bool(public.get("requires_human")),
        "model_used": False,
        "invented": False,
        "delegation": cycle.get("delegation"),
        "coordination": cycle.get("coordination"),
    }


def _memory_for(core: Any) -> Any:
    conversation = getattr(core, "conversation", None)
    candidate = getattr(conversation, "_port", None) if conversation is not None else None
    if candidate is not None and hasattr(candidate, "remember") and hasattr(candidate, "recall"):
        return candidate
    from app.cognitive_super_core.memory_hub import central_port

    return central_port()


def _local_notes(query: str) -> list[dict[str, Any]]:
    """Offline prepare notes. Not a web search and not an invented citation."""
    return [
        {
            "title": "Note locale OMNI",
            "url": "local://omni/prepare",
            "snippet": (query or "")[:240],
            "score": 0.4,
        }
    ]


def _orchestrator_for(core: Any, searcher: Any | None) -> Any:
    from app.agent_ecosystem.agents import build_specialized_agents
    from app.agent_ecosystem.super_agents import OmniSearchAgent

    orch = core.agent_orchestrator()
    active = searcher if searcher is not None else getattr(orch, "searcher", None)
    if active is None:
        active = _local_notes
    if getattr(orch, "searcher", None) is active:
        return orch
    orch.searcher = active
    orch.agents = build_specialized_agents(active)
    supers = getattr(orch, "super_agents", None)
    if isinstance(supers, dict):
        supers["omni_search"] = OmniSearchAgent(active)
        orch._all = {**orch.agents, **supers}
    else:
        orch._all = {**orch.agents, **getattr(orch, "super_agents", {})}
    return orch
