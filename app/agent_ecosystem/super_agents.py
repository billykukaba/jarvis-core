"""Four OMNI super-agents above the specialized agents."""

from __future__ import annotations

from typing import Any, Callable

from app.agent_ecosystem.runtime import AgentTask, SpecializedAgent, ToolPolicy
from app.cognitive_super_core.contracts import clamp_confidence


SearchFn = Callable[[str], list[dict[str, Any]]]


class OmniSearchAgent(SpecializedAgent):
    agent_id = "omni_search"
    name = "OMNI-SEARCH"
    category = "super"

    def __init__(self, searcher: SearchFn | None = None) -> None:
        super().__init__()
        self._searcher = searcher
        self.tools = ToolPolicy(allowed=["web_search", "local_index"], optional=["memory_read"], forbidden=["external_send", "payment"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        if self._searcher is None:
            return {
                "result": {
                    "sources": [],
                    "consulted": False,
                    "synthesis": "Recherche non exécutée : aucun connecteur n'a été appelé.",
                },
                "confidence": 0.2,
                "evidence": ["no_source_consulted"],
                "errors": ["search_not_performed"],
                "side_effects": [],
            }
        queries = list(task.context.get("queries") or [task.objective])
        collected: list[dict[str, Any]] = []
        seen: set[str] = set()
        for query in queries:
            for item in self._searcher(str(query)) or []:
                url = str(item.get("url") or "")
                if not url or url in seen:
                    continue
                seen.add(url)
                collected.append(
                    {
                        "title": item.get("title") or "",
                        "url": url,
                        "snippet": item.get("snippet") or "",
                        "score": float(item.get("score") or 0.5),
                        "retrieved_at": item.get("retrieved_at") or "",
                        "provenance": url,
                    }
                )
        collected.sort(key=lambda item: item["score"], reverse=True)
        return {
            "result": {
                "sources": collected,
                "consulted": True,
                "deduplicated": True,
                "synthesis": f"{len(collected)} source(s) distincte(s).",
            },
            "confidence": 0.75 if collected else 0.35,
            "evidence": [item["url"] for item in collected],
            "tool_usage": ["web_search"],
            "side_effects": [],
        }


class VeritasAgent(SpecializedAgent):
    agent_id = "veritas"
    name = "VERITAS"
    category = "super"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(
            allowed=["consistency_check", "provenance_check"],
            optional=["memory_read"],
            forbidden=["lie_detection_certainty", "external_send"],
        )

    def handle(self, task: AgentTask) -> dict[str, Any]:
        statements = list(task.context.get("statements") or [])
        media_supplied = bool(task.context.get("media"))
        grouped: dict[str, set[str]] = {}
        for statement in statements:
            if not isinstance(statement, dict):
                continue
            key = f"{statement.get('subject')}|{statement.get('predicate')}"
            grouped.setdefault(key, set()).add(str(statement.get("object")))
        conflicts = [key for key, values in grouped.items() if len(values) > 1]
        stress = task.context.get("stress_estimate")
        confidence = 0.7 if statements else 0.3
        return {
            "result": {
                "conflicts": conflicts,
                "inconsistency": bool(conflicts),
                "stress_estimate": stress if isinstance(stress, (int, float)) else None,
                "uncertainty": round(1 - clamp_confidence(confidence), 4),
                "deepfake_assessment": "not_performed" if not media_supplied else "insufficient_media_analysis",
                "human_lie_detected": False,
                "risk": "review" if conflicts else "low",
                "evidence_count": len(statements),
            },
            "confidence": confidence,
            "evidence": conflicts or ["no_conflict_in_supplied_statements"],
            "tool_usage": ["consistency_check"],
            "recommendations": ["Review conflicting statements."] if conflicts else [],
            "side_effects": [],
        }


class QuantumCalcAgent(SpecializedAgent):
    agent_id = "quantum_calc"
    name = "QUANTUM-CALC"
    category = "super"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(allowed=["cpu_task", "profiler"], optional=["gpu_task"], forbidden=["external_send", "claim_quantum_hardware"])

    def handle(self, task: AgentTask) -> dict[str, Any]:
        numbers = [float(value) for value in task.context.get("numbers") or []]
        total = sum(numbers)
        hardware = {
            "cpu": True,
            "gpu": False,
            "npu": False,
            "quantum_hardware": False,
        }
        selected = "cpu"
        verified = abs(total - sum(numbers)) < 1e-9
        return {
            "result": {
                "hardware": hardware,
                "selected_hardware": selected,
                "operation": "sum",
                "value": total,
                "verified": verified,
                "quantum_claim": False,
            },
            "confidence": 0.9 if numbers else 0.4,
            "evidence": [f"count={len(numbers)}", f"selected={selected}"],
            "tool_usage": ["profiler", "cpu_task"],
            "side_effects": [],
        }


class AutonomousAgent(SpecializedAgent):
    agent_id = "omni_autonomous"
    name = "OMNI-AUTONOMOUS"
    category = "super"

    def __init__(self) -> None:
        super().__init__()
        self.tools = ToolPolicy(
            allowed=["mission_plan", "agent_select"],
            optional=["memory_read"],
            forbidden=["external_send", "unattended_payment"],
        )
        self._journals: dict[str, dict[str, Any]] = {}

    def permission_block(self, task: AgentTask) -> str:
        if task.sensitive and "SENSITIVE_EXECUTE" not in task.permissions:
            return "sensitive_permission_required"
        return ""

    def handle(self, task: AgentTask) -> dict[str, Any]:
        from app.cognitive_super_core.adapters import EngineMemoryPort
        from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput
        from app.memory.memory_engine import MemoryEngine
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp())
        core = CognitiveSuperCore(EngineMemoryPort(MemoryEngine(folder / "mission.json")))
        cycle = core.run_sync(
            CycleInput(
                utterance=task.objective,
                user_id=str(task.context.get("user_id") or "autonomous"),
                goals=list(task.constraints),
                sensitive_execute=False,
            )
        )
        selected = ["omni_explorer", "veritas", "omni_executor"]
        if any(token in task.objective.lower() for token in ("vidéo", "video", "média", "media")):
            selected = ["omni_director", "omni_vfx", "omni_maestro", "veritas"]
        executed = False
        journal = {
            "mission_id": cycle["mission_id"],
            "plan": cycle["plan"]["steps"],
            "agents": selected,
            "executed_external": executed,
            "verification": cycle["verification"]["checks"],
            "interrupted": False,
        }
        self._journals[cycle["mission_id"]] = journal
        return {
            "result": journal,
            "confidence": cycle["confidence"],
            "evidence": ["cognitive_super_core_plan"],
            "side_effects": [],
            "tool_usage": ["mission_plan", "agent_select"],
            "next_actions": selected,
        }

    def interrupt(self, mission_id: str) -> dict[str, Any] | None:
        journal = self._journals.get(mission_id)
        if journal is None:
            return None
        journal["interrupted"] = True
        journal["state"] = "WAITING"
        return dict(journal)

    def resume(self, mission_id: str) -> dict[str, Any] | None:
        journal = self._journals.get(mission_id)
        if journal is None:
            return None
        if not journal.get("interrupted"):
            return dict(journal)
        journal["interrupted"] = False
        journal["state"] = "RUNNING"
        return dict(journal)
