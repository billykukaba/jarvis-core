"""Supervision, consensus, and multi-agent scenarios."""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.agents import build_specialized_agents
from app.agent_ecosystem.runtime import AgentOutput, AgentRuntime, AgentState, AgentTask
from app.agent_ecosystem.super_agents import (
    AutonomousAgent,
    OmniSearchAgent,
    QuantumCalcAgent,
    VeritasAgent,
)

SearchFn = Callable[[str], list[dict[str, Any]]]


class AgentOrchestrator:
    def __init__(self, searcher: SearchFn | None = None) -> None:
        self.runtime = AgentRuntime()
        self.searcher = searcher
        self.agents = build_specialized_agents(searcher)
        from app.avatar_media.agent import AvatarMediaAgent

        self.super_agents = {
            "omni_search": OmniSearchAgent(searcher),
            "veritas": VeritasAgent(),
            "quantum_calc": QuantumCalcAgent(),
            "omni_autonomous": AutonomousAgent(),
            "omni_avatar_media": AvatarMediaAgent(),
        }
        self._all = {**self.agents, **self.super_agents}

    def catalog(self) -> list[dict[str, Any]]:
        rows = []
        for agent in self._all.values():
            row = agent.descriptor()
            row["state"] = self.runtime.agent_state(agent.agent_id)
            rows.append(row)
        return rows

    def get(self, agent_id: str) -> Any | None:
        return self._all.get(agent_id)

    def submit(self, task: AgentTask) -> AgentOutput:
        agent = self._all.get(task.agent_id)
        if agent is None:
            missing = AgentOutput(
                task_id=task.task_id,
                mission_id=task.mission_id,
                agent_id=task.agent_id,
                status=AgentState.FAILED.value,
                result={},
                confidence=0.0,
                evidence=[],
                artifacts=[],
                errors=["unknown_agent"],
                side_effects=[],
                recommendations=[],
                next_actions=[],
                state_history=[AgentState.FAILED.value],
            )
            self.runtime._tasks[task.task_id] = missing
            return missing
        return self.runtime.run(agent, task)

    def consensus(self, outputs: list[AgentOutput]) -> dict[str, Any]:
        if len(outputs) < 2:
            return {"verdict": "UNCERTAINTY", "vote_is_truth": False, "reason": "not_enough_agents"}
        signatures = [str(item.result) for item in outputs]
        if len(set(signatures)) == 1:
            verdict = "AGREEMENT"
        elif any(item.errors for item in outputs):
            verdict = "NEED_REVIEW"
        else:
            verdict = "DISAGREEMENT"
        return {"verdict": verdict, "vote_is_truth": False, "agents": [item.agent_id for item in outputs]}

    def scenario(self, name: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = payload or {}
        mission_id = str(data.get("mission_id") or "scenario")
        if name == "search_veritas":
            search = self.submit(_task("omni_search", "sources officielles", mission_id, data))
            veritas = self.submit(
                _task(
                    "veritas",
                    "vérifier les sources",
                    mission_id,
                    {"statements": data.get("statements") or []},
                )
            )
            return {"steps": [search.as_dict(), veritas.as_dict()]}
        if name == "calc_veritas":
            calc = self.submit(_task("quantum_calc", "somme", mission_id, {"numbers": data.get("numbers") or [1, 2, 3]}))
            veritas = self.submit(_task("veritas", "vérifier le calcul", mission_id, {"statements": []}))
            return {"steps": [calc.as_dict(), veritas.as_dict()]}
        if name == "director_vfx_maestro":
            director = self.submit(_task("omni_director", "scène d'ouverture", mission_id))
            events = director.result.get("events") if isinstance(director.result, dict) else []
            vfx = self.submit(_task("omni_vfx", "effets", mission_id, {"director_events": events}))
            maestro = self.submit(_task("omni_maestro", "bande son", mission_id))
            return {"steps": [director.as_dict(), vfx.as_dict(), maestro.as_dict()]}
        if name == "listener_writer_voice":
            listener = self.submit(
                _task("omni_listener", "bonjourr", mission_id, {"transcript": "bonjourr", "lexicon": ["bonjour"]})
            )
            writer = self.submit(_task("omni_ghostwriter", "Rédige une réponse courte.", mission_id, {"mode": "suggestion"}))
            voice = self.submit(_task("omni_voice", writer.result.get("draft", "") if isinstance(writer.result, dict) else "", mission_id))
            return {"steps": [listener.as_dict(), writer.as_dict(), voice.as_dict()]}
        if name == "autonomous_review":
            autonomous = self.submit(_task("omni_autonomous", "Prépare entièrement mon projet.", mission_id))
            veritas = self.submit(_task("veritas", "vérifier le plan", mission_id, {"statements": []}))
            return {"steps": [autonomous.as_dict(), veritas.as_dict()]}
        if name == "interrupt_resume":
            autonomous = self.super_agents["omni_autonomous"]
            first = self.submit(_task("omni_autonomous", "Prépare le dossier.", mission_id))
            journal_id = first.result.get("mission_id") if isinstance(first.result, dict) else ""
            paused = autonomous.interrupt(str(journal_id))
            resumed = autonomous.resume(str(journal_id))
            return {"first": first.as_dict(), "paused": paused, "resumed": resumed}
        if name == "failover":
            failed = self.submit(_task("omni_explorer", "chercher", mission_id, {}, force_error=True))
            relay = self.submit(_task("omni_search", "chercher", mission_id, data))
            return {"failed": failed.as_dict(), "relay": relay.as_dict()}
        if name == "contradiction":
            left = self.submit(_task("omni_ghostwriter", "Le délai est lundi.", mission_id, {"mode": "suggestion"}))
            right = self.submit(_task("omni_mediator", "Le délai est mardi.", mission_id, {"perspectives": ["lundi", "mardi"]}))
            return {"consensus": self.consensus([left, right]), "steps": [left.as_dict(), right.as_dict()]}
        if name == "permission_denied":
            denied = self.submit(
                _task(
                    "omni_executor",
                    "Publie le message.",
                    mission_id,
                    {},
                    permissions=["READ"],
                    sensitive=True,
                )
            )
            return {"step": denied.as_dict()}
        if name == "timeout":
            timed = self.submit(_task("omni_listener", "écoute", mission_id, {}, force_timeout=True))
            return {"step": timed.as_dict()}
        if name == "coordinate_plan":
            return self._coordinate_plan(mission_id, data)
        return {"error": "unknown_scenario"}

    def _coordinate_plan(self, mission_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Run the agents named by an autonomous plan. Nothing is sent externally."""
        correlation_id = str(data.get("correlation_id") or "")
        objective = str(data.get("objective") or "Prépare entièrement mon projet.")
        context = {
            "correlation_id": correlation_id,
            "user_id": str(data.get("user_id") or "coordinate"),
        }
        autonomous = self.submit(_task("omni_autonomous", objective, mission_id, context))
        planned = []
        if isinstance(autonomous.result, dict):
            planned = [str(item) for item in autonomous.result.get("agents") or []]
        steps = [_with_correlation(autonomous, correlation_id)]
        for agent_id in planned:
            child = self.submit(
                _task(
                    agent_id,
                    objective,
                    mission_id,
                    {"correlation_id": correlation_id, "planned": True},
                    permissions=["READ", "SUGGEST", "PREPARE"],
                    sensitive=False,
                )
            )
            steps.append(_with_correlation(child, correlation_id))
        return {
            "planned_agents": planned,
            "steps": steps,
            "executed_external": False,
            "correlation_id": correlation_id,
        }


def _with_correlation(output: AgentOutput, correlation_id: str) -> dict[str, Any]:
    body = output.as_dict()
    body["correlation_id"] = correlation_id
    return body


def _task(
    agent_id: str,
    objective: str,
    mission_id: str,
    context: dict[str, Any] | None = None,
    *,
    permissions: list[str] | None = None,
    sensitive: bool = False,
    force_error: bool = False,
    force_timeout: bool = False,
) -> AgentTask:
    return AgentTask(
        agent_id=agent_id,
        objective=objective,
        mission_id=mission_id,
        context=context or {},
        permissions=permissions or ["READ", "SUGGEST", "PREPARE"],
        sensitive=sensitive,
        force_error=force_error,
        force_timeout=force_timeout,
    )


def duckduckgo_search(query: str) -> list[dict[str, Any]]:
    """Call the existing WebSearchEngine. Empty list means nothing was retrieved."""
    from app.websearch.websearch_engine import WebSearchEngine

    engine = WebSearchEngine(max_results=5, timeout_seconds=8)
    return [
        {
            "title": item.title,
            "url": item.url,
            "snippet": item.snippet,
            "score": 0.5,
        }
        for item in engine.search(query)
    ]
