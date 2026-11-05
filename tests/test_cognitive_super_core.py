"""Cognitive Super-Core unit and integration tests."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.contracts import EpistemicKind, MissionState
from app.cognitive_super_core.memory_layer import MemoryStatus
from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput
from app.cognitive_super_core.router import (
    cancel_mission,
    pause_mission,
    resume_mission,
    run_cycle,
    set_kernel,
)
from app.cognitive_super_core.schemas import CycleClaim, CycleRequest, MissionControlRequest
from app.memory.memory_engine import MemoryEngine


def _core() -> tuple[CognitiveSuperCore, Path]:
    directory = tempfile.mkdtemp()
    engine = MemoryEngine(Path(directory) / "memories.json")
    return CognitiveSuperCore(EngineMemoryPort(engine)), Path(directory)


class CognitiveSuperCoreTests(unittest.TestCase):
    def test_simple_request_builds_canonical_context(self) -> None:
        core, _ = _core()
        result = core.run_sync(CycleInput(utterance="Bonjour", user_id="u-context"))
        context = result["context"]
        self.assertTrue(context["context_id"])
        self.assertTrue(context["channels"])
        self.assertIn("long_term_memory", context["gaps"])
        self.assertLess(result["confidence"], 1)

    def test_relevant_memory_enters_context(self) -> None:
        core, _ = _core()
        core.remember_text(
            "u-mem",
            "Le résumé technique reste court.",
            subject="résumé",
            predicate="style",
            obj="court",
        )
        result = core.run_sync(
            CycleInput(utterance="Prépare mon résumé technique.", user_id="u-mem")
        )
        contents = [channel["content"] for channel in result["context"]["channels"]]
        self.assertIn("Le résumé technique reste court.", contents)

    def test_memory_contradiction_is_kept(self) -> None:
        core, _ = _core()
        core.remember_text(
            "u-conflict",
            "Utilisateur préfère X",
            subject="utilisateur",
            predicate="prefers",
            obj="X",
        )
        result = core.run_sync(
            CycleInput(
                utterance="Note cette préférence.",
                user_id="u-conflict",
                claims=[{"subject": "utilisateur", "predicate": "prefers", "object": "Y"}],
            )
        )
        self.assertEqual(result["contradiction"]["status"], MemoryStatus.CONFLICTING.value)
        self.assertFalse(result["contradiction"]["overwritten"])
        stored = core.genome.find_by_claim("u-conflict", "utilisateur", "prefers")
        self.assertEqual([entry.obj for entry in stored], ["X"])

    def test_goal_conflict_is_explicit(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(
                utterance="Réponds rapidement et précisément.",
                user_id="u-goals",
                goals=["répondre rapidement", "répondre précisément"],
            )
        )
        self.assertTrue(result["conflict"]["detected"])
        self.assertTrue(result["conflict"]["priorities"])
        self.assertTrue(result["conflict"]["compromise"])

    def test_complex_mission_is_decomposed(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(utterance="Prépare entièrement mon projet.", user_id="u-mission")
        )
        self.assertGreaterEqual(len(result["mission"]["subtasks"]), 5)
        self.assertEqual(result["plan"]["goal"], "Prépare entièrement mon projet.")
        self.assertIn("mission_engine", result["plan"]["required_capabilities"])

    def test_two_scenarios_are_compared(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(utterance="Prépare un plan.", user_id="u-sim")
        )
        names = {item["name"] for item in result["scenarios"]}
        self.assertEqual(names, {"option_verify_first", "option_answer_directly"})
        self.assertIn("selected_action", result["decision"])
        self.assertTrue(result["decision"]["confidence_is_not_truth"])
        self.assertLess(result["decision"]["confidence"], 1)

    def test_important_decision_is_verified(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(utterance="Prépare entièrement mon projet.", user_id="u-verify")
        )
        checks = result["verification"]["checks"]
        self.assertTrue(checks["data"])
        self.assertTrue(checks["plan"])
        self.assertIn("contradictions", checks)
        self.assertFalse(result["verification"]["absolute_certainty"])
        self.assertEqual(
            [step["state"] for step in result["mission"]["history"]],
            [
                MissionState.CREATED.value,
                MissionState.PLANNED.value,
                MissionState.RUNNING.value,
                MissionState.VERIFYING.value,
                MissionState.COMPLETED.value,
            ],
        )

    def test_failure_creates_a_reusable_lesson(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(
                utterance="Prépare entièrement mon projet.",
                user_id="u-fail",
                simulate_failure=True,
            )
        )
        self.assertEqual(result["mission_state"], MissionState.FAILED.value)
        self.assertFalse(result["lesson"]["modifies_source_code"])
        self.assertTrue(result["lesson"]["cause"])
        self.assertTrue(result["lesson"]["future_prevention"])
        self.assertEqual(result["evaluation"]["verdict"], "FAIL")

    def test_predicted_intent_does_not_authorize_action(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(utterance="J'ai une réunion dans 20 minutes.", user_id="u-predict")
        )
        self.assertEqual(result["predicted_intent"]["kind"], "PREDICTED_INTENT")
        self.assertFalse(result["predicted_intent"]["authorized_action"])
        self.assertFalse(result["authorized_action"])
        self.assertEqual(result["permission_level"], "SUGGEST")

    def test_context_handoff_drops_secrets(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(
                utterance="Prépare mon résumé.",
                user_id="u-secret",
                signals={"screen": "password=hunter2"},
            )
        )
        blob = str(result["handoff"]) + str(result["agent_contract"]["context"])
        self.assertNotIn("hunter2", blob)

    def test_context_to_mission_to_agent_contract(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(
                utterance="Prépare entièrement mon projet.",
                user_id="u-chain",
                client="funet",
                agent_result={"status": "PREPARED", "errors": [], "result": "draft"},
            )
        )
        self.assertEqual(result["client"], "funet")
        self.assertEqual(result["agent_contract"]["status"], "PREPARED")
        self.assertEqual(result["agent_contract"]["mission_id"], result["mission_id"])
        self.assertTrue(result["verification"]["checks"]["agent_result_present"])
        self.assertTrue(result["capability_available"])
        capability = core.registry.get(result["capability_id"])
        self.assertIsNotNone(capability)
        self.assertTrue(result["task_graph"])

    def test_unavailable_search_does_not_invent_results(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(utterance="Fais une recherche sur le web.", user_id="u-search")
        )
        self.assertEqual(result["capability_id"], "omni_search")
        self.assertFalse(result["capability_available"])
        self.assertEqual(result["mission_state"], MissionState.BLOCKED.value)
        self.assertIn("inventé", result["user_visible"])

    def test_hypothesis_is_not_stored_as_fact(self) -> None:
        core, _ = _core()
        core.run_sync(
            CycleInput(
                utterance="Note cette piste.",
                user_id="u-world",
                claims=[
                    {
                        "subject": "service_y",
                        "predicate": "depends_on",
                        "object": "réseau",
                        "kind": "FACT",
                        "confidence": 0.4,
                    }
                ],
            )
        )
        statements = core.world.snapshot("u-world")
        self.assertTrue(statements)
        self.assertEqual(statements[0].kind, EpistemicKind.HYPOTHESIS.value)
        self.assertFalse(statements[0].as_dict()["is_fact"])

    def test_time_machine_does_not_invent_history(self) -> None:
        core, _ = _core()
        empty = core.time_machine.reconstruct(core.genome, "u-time", as_of="2000-01-01T00:00:00+00:00")
        self.assertFalse(empty["found"])
        core.remember_text("u-time", "Architecture choisie pour le noyau.", subject="architecture")
        later = core.time_machine.reconstruct(core.genome, "u-time", as_of="2999-01-01T00:00:00+00:00")
        self.assertTrue(later["found"])
        self.assertEqual(len(later["items"]), 1)

    def test_forgetting_policy_keeps_critical_memory(self) -> None:
        core, _ = _core()
        entry = core.remember_text(
            "u-keep",
            "Leçon de procédure.",
            kind="procedural",
            importance=0.95,
        )
        self.assertEqual(core.forgetting.classify(entry), "keep")

    def test_provenance_chain(self) -> None:
        core, _ = _core()
        entry = core.remember_text("u-prov", "Information fournie par l'utilisateur.", source="user")
        chain = core.provenance.explain(entry, used_by=["mission"])
        self.assertEqual(
            chain.as_dict()["chain"],
            ["SOURCE", "EXTRACTION", "TRANSFORMATION", "MEMORISATION", "UTILISATION"],
        )
        self.assertEqual(chain.source, "user")

    def test_mission_can_wait_and_cancel(self) -> None:
        core, _ = _core()
        mission = core.missions.create("u-life", "Prépare le dossier.")
        mission.transition(MissionState.RUNNING)
        core.missions.save("u-life", mission)
        paused = core.missions.pause("u-life", mission.mission_id)
        self.assertIsNotNone(paused)
        assert paused is not None
        self.assertEqual(paused.state, MissionState.WAITING.value)
        resumed = core.missions.resume("u-life", mission.mission_id)
        self.assertIsNotNone(resumed)
        assert resumed is not None
        self.assertEqual(resumed.state, MissionState.RUNNING.value)
        cancelled = core.missions.cancel("u-life", mission.mission_id)
        self.assertIsNotNone(cancelled)
        assert cancelled is not None
        self.assertEqual(cancelled.state, MissionState.CANCELLED.value)

    def test_funet_cycle_contract(self) -> None:
        core, _ = _core()
        set_kernel(core)
        try:
            result = asyncio.run(
                run_cycle(
                    CycleRequest(
                        utterance="Prépare entièrement mon projet.",
                        user_id="funet-user",
                        client="funet",
                        goals=["précision"],
                        claims=[
                            CycleClaim(subject="projet", predicate="depends_on", object="mémoire")
                        ],
                    )
                )
            )
        finally:
            set_kernel(None)
        self.assertEqual(result["client"], "funet")
        self.assertTrue(result["user_visible"])
        self.assertTrue(result["correlation_id"])
        self.assertNotIn("internal", str(result["user_visible"]))
        self.assertLess(result["confidence"], 1)

    def test_openapi_registers_super_core_routes(self) -> None:
        from app.main import app

        paths = app.openapi()["paths"]
        self.assertIn("/cognitive_super_core/cycle", paths)
        self.assertIn("/cognitive_super_core/capabilities", paths)
        self.assertIn("/cognitive_super_core/missions/{mission_id}/cancel", paths)

    def test_mission_controls_over_http_contract(self) -> None:
        core, _ = _core()
        set_kernel(core)
        try:
            created = asyncio.run(
                run_cycle(
                    CycleRequest(utterance="Prépare le dossier.", user_id="funet-life")
                )
            )
            mission = core.missions.get("funet-life", created["mission_id"])
            self.assertIsNotNone(mission)
            assert mission is not None
            mission.transition(MissionState.RUNNING)
            core.missions.save("funet-life", mission)
            paused = asyncio.run(
                pause_mission(
                    mission.mission_id,
                    MissionControlRequest(user_id="funet-life"),
                )
            )
            self.assertEqual(paused["state"], MissionState.WAITING.value)
            resumed = asyncio.run(
                resume_mission(
                    mission.mission_id,
                    MissionControlRequest(user_id="funet-life"),
                )
            )
            self.assertEqual(resumed["state"], MissionState.RUNNING.value)
            cancelled = asyncio.run(
                cancel_mission(
                    mission.mission_id,
                    MissionControlRequest(user_id="funet-life"),
                )
            )
            self.assertEqual(cancelled["state"], MissionState.CANCELLED.value)
        finally:
            set_kernel(None)

    def test_funet_action_delegates_to_executor_and_blocks(self) -> None:
        core, _ = _core()
        result = core.run_sync(CycleInput(utterance="Publie le message.", user_id="u-delegate"))
        delegation = result["delegation"]
        self.assertIsNotNone(delegation)
        self.assertTrue(delegation["invoked"])
        self.assertEqual(delegation["agent_id"], "omni_executor")
        self.assertEqual(delegation["status"], "BLOCKED")
        self.assertEqual(delegation["result"]["reason"], "sensitive_permission_required")
        self.assertFalse(delegation["result"]["authorized"])
        self.assertFalse(delegation["executed_external"])
        self.assertEqual(delegation["correlation_id"], result["correlation_id"])
        self.assertEqual(result["agent_contract"]["agent_id"], "omni_executor")
        self.assertEqual(result["agent_contract"]["mission_id"], result["mission_id"])
        self.assertEqual(result["mission_state"], MissionState.BLOCKED.value)
        self.assertFalse(result["authorized_action"])
        self.assertEqual(result["permission_level"], "PREPARE")
        self.assertIn("non autorisée", result["user_visible"])
        stored = core.agent_orchestrator().runtime.status(delegation["task_id"])
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored.agent_id, "omni_executor")
        self.assertEqual(stored.status, "BLOCKED")

    def test_sensitive_execute_does_not_call_a_connector(self) -> None:
        core, _ = _core()
        result = core.run_sync(
            CycleInput(
                utterance="Publie le message.",
                user_id="u-grant",
                sensitive_execute=True,
            )
        )
        delegation = result["delegation"]
        self.assertEqual(delegation["agent_id"], "omni_executor")
        self.assertEqual(delegation["status"], "COMPLETED")
        self.assertEqual(
            delegation["result"]["plan"],
            ["permission", "action", "result", "verification"],
        )
        self.assertTrue(delegation["result"]["executed"])
        self.assertFalse(delegation["executed_external"])
        self.assertIn("Aucun connecteur", result["user_visible"])
        self.assertNotIn("http", result["user_visible"])

    def test_unavailable_search_stays_unassigned(self) -> None:
        core, _ = _core()
        result = core.run_sync(CycleInput(utterance="Fais une recherche sur le web.", user_id="u-still"))
        self.assertIsNone(result["delegation"])
        self.assertEqual(result["agent_contract"]["agent_id"], "unassigned")
        self.assertEqual(result["mission_state"], MissionState.BLOCKED.value)
        self.assertIsNone(result["coordination"])

    def test_full_project_plan_calls_coordinate_plan(self) -> None:
        core, _ = _core()
        orchestrator = core.agent_orchestrator()
        calls: list[tuple[str, dict]] = []
        original = orchestrator.scenario

        def spy(name: str, payload: dict | None = None) -> dict:
            calls.append((name, dict(payload or {})))
            return original(name, payload)

        orchestrator.scenario = spy
        result = core.run_sync(
            CycleInput(utterance="Prépare entièrement mon projet.", user_id="u-coord")
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "coordinate_plan")
        payload = calls[0][1]
        self.assertEqual(payload["mission_id"], result["mission_id"])
        self.assertEqual(payload["correlation_id"], result["correlation_id"])
        self.assertEqual(payload["objective"], "Prépare entièrement mon projet.")
        self.assertEqual(payload["user_id"], "u-coord")
        self.assertNotIn("available_tools", payload)
        self.assertNotIn("sensitive_execute", payload)
        coordination = result["coordination"]
        self.assertEqual(coordination["scenario"], "coordinate_plan")
        self.assertEqual(coordination["correlation_id"], result["correlation_id"])
        self.assertEqual(coordination["permissions"], ["READ", "SUGGEST", "PREPARE"])
        self.assertFalse(coordination["executed_external"])
        self.assertEqual(
            [step["agent_id"] for step in coordination["steps"]],
            ["omni_autonomous", "omni_explorer", "veritas", "omni_executor"],
        )
        self.assertEqual(coordination["step_statuses"]["COMPLETED"], 4)
        self.assertEqual(coordination["step_statuses"]["FAILED"], 0)
        explorer = coordination["steps"][1]
        self.assertFalse(explorer["result"]["consulted"])
        self.assertIn("search_not_performed", explorer["errors"])
        executor = coordination["steps"][3]
        self.assertFalse(executor["result"]["executed"])
        self.assertNotIn("external_action", executor["side_effects"])
        for step in coordination["steps"]:
            self.assertEqual(step["correlation_id"], result["correlation_id"])
            stored = orchestrator.runtime.status(step["task_id"])
            self.assertIsNotNone(stored)
            assert stored is not None
            self.assertEqual(stored.agent_id, step["agent_id"])
        ordinary = core.run_sync(CycleInput(utterance="Prépare un plan.", user_id="u-coord"))
        self.assertIsNone(ordinary["coordination"])

    def test_full_project_plan_reports_unknown_agent(self) -> None:
        core, _ = _core()
        orchestrator = core.agent_orchestrator()
        removed = orchestrator._all.pop("veritas")
        try:
            result = core.run_sync(
                CycleInput(utterance="Prépare entièrement mon projet.", user_id="u-missing")
            )
        finally:
            orchestrator._all["veritas"] = removed
        coordination = result["coordination"]
        missing = next(step for step in coordination["steps"] if step["agent_id"] == "veritas")
        self.assertEqual(missing["status"], "FAILED")
        self.assertIn("unknown_agent", missing["errors"])
        self.assertEqual(coordination["step_statuses"]["FAILED"], 1)
        self.assertFalse(coordination["executed_external"])
        self.assertFalse(missing["result"])


if __name__ == "__main__":
    unittest.main()
