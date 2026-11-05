"""Unit and integration tests for the OMNI agent ecosystem."""

from __future__ import annotations

import asyncio
import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.agent_ecosystem.router import (
    ScenarioRequest,
    TaskRequest,
    agent_status,
    approve_task,
    cancel_task,
    create_task,
    list_agents,
    run_scenario,
    set_orchestrator,
    task_status,
)
from app.agent_ecosystem.runtime import AgentTask
from fastapi import HTTPException


def _sources(query: str) -> list[dict]:
    return [
        {
            "title": f"Source {query}",
            "url": "https://example.test/source",
            "snippet": "extrait consulté",
            "score": 0.8,
        },
        {
            "title": "Doublon",
            "url": "https://example.test/source",
            "snippet": "même url",
            "score": 0.2,
        },
    ]


CONTRACT_KEYS = {
    "status",
    "result",
    "confidence",
    "evidence",
    "artifacts",
    "errors",
    "side_effects",
    "recommendations",
    "next_actions",
    "task_id",
    "mission_id",
    "agent_id",
    "absolute_certainty",
    "system_identity",
}

SPECIALIZED = [
    "omni_listener",
    "omni_emotion",
    "omni_explorer",
    "omni_ghostwriter",
    "omni_voice",
    "omni_3d_forge",
    "omni_copilot",
    "omni_director",
    "omni_mediator",
    "omni_executor",
    "omni_eco",
    "omni_maestro",
    "omni_vfx",
    "omni_edge",
    "omni_stream",
]

SUPER = ["omni_search", "veritas", "quantum_calc", "omni_autonomous", "omni_avatar_media"]

SENSITIVE_ONLY = {"omni_executor", "omni_autonomous"}


class AgentEcosystemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.orchestrator = AgentOrchestrator(searcher=_sources)
        set_orchestrator(self.orchestrator)

    def tearDown(self) -> None:
        set_orchestrator(None)

    def _run(self, agent_id: str, **kwargs) -> dict:
        task = AgentTask(agent_id=agent_id, objective=kwargs.pop("objective", "Prépare le dossier."), **kwargs)
        return self.orchestrator.submit(task).as_dict()

    def test_catalog_lists_twenty_agents(self) -> None:
        catalog = {row["agent_id"]: row for row in self.orchestrator.catalog()}
        self.assertEqual(set(catalog), set(SPECIALIZED + SUPER))
        for row in catalog.values():
            self.assertEqual(row["system_identity"], "OMNI")
            self.assertEqual(row["state"], "IDLE")
            self.assertIn("tools_allowed", row)
            self.assertIn("tools_forbidden", row)

    def test_each_agent_lifecycle_contract(self) -> None:
        for agent_id in SPECIALIZED + SUPER:
            with self.subTest(agent=agent_id, phase="init"):
                agent = self.orchestrator.get(agent_id)
                self.assertIsNotNone(agent)
                descriptor = agent.descriptor()
                self.assertEqual(descriptor["agent_id"], agent_id)
                self.assertTrue(descriptor["name"])
                self.assertEqual(descriptor["version"], "1")

            with self.subTest(agent=agent_id, phase="output"):
                output = self._run(agent_id, mission_id="m-contract", dependencies=["task_parent"])
                self.assertTrue(CONTRACT_KEYS.issubset(output))
                self.assertEqual(output["status"], "COMPLETED")
                self.assertEqual(output["mission_id"], "m-contract")
                self.assertEqual(output["dependencies"], ["task_parent"])
                self.assertFalse(output["absolute_certainty"])
                self.assertEqual(output["system_identity"], "OMNI")
                self.assertLess(output["confidence"], 1)
                self.assertIn("RUNNING", output["state_history"])
                self.assertIn("COMPLETED", output["state_history"])

            with self.subTest(agent=agent_id, phase="error"):
                failed = self._run(agent_id, force_error=True)
                self.assertEqual(failed["status"], "FAILED")
                self.assertIn("forced_error", failed["errors"])

            with self.subTest(agent=agent_id, phase="timeout"):
                timed = self._run(agent_id, force_timeout=True)
                self.assertEqual(timed["status"], "FAILED")
                self.assertIn("timeout", timed["errors"])

            with self.subTest(agent=agent_id, phase="cancel"):
                pending = AgentTask(agent_id=agent_id, objective="Annule.")
                self.orchestrator.runtime.cancel(pending.task_id)
                cancelled = self.orchestrator.submit(pending).as_dict()
                self.assertEqual(cancelled["status"], "CANCELLED")
                self.assertIn("cancelled", cancelled["side_effects"])

            with self.subTest(agent=agent_id, phase="permission"):
                if agent_id in SENSITIVE_ONLY:
                    denied = self._run(agent_id, permissions=["READ"], sensitive=True)
                    self.assertEqual(denied["status"], "BLOCKED")
                    self.assertEqual(denied["result"]["reason"], "sensitive_permission_required")
                else:
                    denied = self._run(agent_id, permissions=[])
                    self.assertEqual(denied["status"], "BLOCKED")
                    self.assertEqual(denied["result"]["reason"], "permission_denied")

            with self.subTest(agent=agent_id, phase="forbidden_tool"):
                blocked = self._run(agent_id, available_tools=["external_send"])
                self.assertEqual(blocked["status"], "BLOCKED")
                self.assertIn("tool_forbidden", blocked["errors"])

    def test_empty_objective_fails(self) -> None:
        output = self._run("omni_listener", objective="   ")
        self.assertEqual(output["status"], "FAILED")
        self.assertIn("empty_objective", output["errors"])

    def test_listener_corrects_without_claiming_perfection(self) -> None:
        output = self._run(
            "omni_listener",
            objective="ignored",
            context={"transcript": "bonjourr hello hola", "lexicon": ["bonjour"]},
        )
        result = output["result"]
        self.assertIn("bonjour", result["transcript"])
        self.assertEqual(result["language_hint"], "fr")
        self.assertTrue(result["multilingual_ready"])
        self.assertFalse(result["perfect_recognition"])

    def test_emotion_is_an_estimate(self) -> None:
        output = self._run(
            "omni_emotion",
            context={"signals": {"text_cue": "fatigue_apparente"}},
        )
        result = output["result"]
        self.assertEqual(result["signal"], "fatigue_apparente")
        self.assertFalse(result["medical_diagnosis"])
        self.assertEqual(result["vital_signals"], "not_connected")
        self.assertGreater(result["uncertainty"], 0)

    def test_explorer_does_not_invent_sources(self) -> None:
        offline = AgentOrchestrator(searcher=None)
        output = offline.submit(AgentTask(agent_id="omni_explorer", objective="actualité")).as_dict()
        self.assertFalse(output["result"]["consulted"])
        self.assertEqual(output["result"]["sources"], [])
        self.assertIn("search_not_performed", output["errors"])

        consulted = self._run("omni_explorer", objective="actualité")
        self.assertTrue(consulted["result"]["consulted"])
        self.assertEqual(consulted["result"]["sources"][0]["url"], "https://example.test/source")

    def test_ghostwriter_does_not_send_without_permission(self) -> None:
        suggested = self._run(
            "omni_ghostwriter",
            context={"mode": "suggestion", "style": {"tone": "chaleureux"}},
            available_memory=[
                {"content": "préfère les phrases courtes", "sensitive": False},
                {"content": "secret", "sensitive": True},
            ],
        )
        self.assertEqual(suggested["result"]["mode"], "suggestion")
        self.assertFalse(suggested["result"]["sent"])
        self.assertEqual(suggested["result"]["writing_copilot"], "not_connected")
        self.assertIn("préfère les phrases courtes", suggested["evidence"])
        self.assertNotIn("secret", suggested["evidence"])

        blocked = self._run("omni_ghostwriter", context={"mode": "delegate"})
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["result"]["reason"], "delegate_requires_sensitive_permission")

    def test_voice_requires_consent_and_does_not_claim_a_perfect_clone(self) -> None:
        blocked = self._run("omni_voice", context={"clone": True})
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["result"]["reason"], "voice_consent_required")
        planned = self._run("omni_voice", objective="hello", context={"clone": True, "voice_consent": True})
        self.assertFalse(planned["result"]["voice_clone_perfect"])
        self.assertTrue(planned["result"]["consent"])

    def test_forge_copilot_director_honesty(self) -> None:
        forge = self._run("omni_3d_forge")
        self.assertFalse(forge["result"]["mesh_generated"])
        self.assertIn("rigging", forge["result"]["stages"])

        blocked = self._run("omni_copilot", context={"click": True, "elements": ["publier"]})
        self.assertEqual(blocked["status"], "BLOCKED")
        guided = self._run("omni_copilot", context={"elements": ["publier"]})
        self.assertFalse(guided["result"]["clicked"])
        self.assertIn("Repérer publier", guided["result"]["steps"])

        director = self._run("omni_director")
        self.assertFalse(director["result"]["quality_metrics"]["photorealism_guaranteed"])
        self.assertEqual(director["result"]["real_video_engine"], "not_connected")

    def test_mediator_executor_eco_media_edge_stream(self) -> None:
        mediator = self._run(
            "omni_mediator",
            objective="discussion",
            context={"perspectives": ["lundi", "mardi spoiler"]},
        )
        self.assertFalse(mediator["result"]["absolute_judge"])
        self.assertFalse(mediator["result"]["agreement"])
        self.assertTrue(mediator["result"]["spoiler_risk"])

        prepared = self._run("omni_executor")
        self.assertFalse(prepared["result"]["executed"])
        self.assertEqual(prepared["result"]["plan"], ["permission", "action", "result", "verification"])

        eco = self._run("omni_eco", context={"battery_percent": 12})
        self.assertTrue(eco["result"]["economy_mode"])
        self.assertEqual(eco["result"]["quantum_calc"], "delegate_only")

        maestro = self._run("omni_maestro")
        self.assertEqual(maestro["result"]["stages"][0], "SCRIPT")
        self.assertEqual(maestro["result"]["stages"][-1], "FINAL")
        self.assertFalse(maestro["result"]["rendered"])

        vfx = self._run("omni_vfx", context={"director_events": [{"type": "scene_ready"}]})
        self.assertEqual(vfx["result"]["accepted_events"], 1)
        self.assertFalse(vfx["result"]["rendered"])

        edge = self._run("omni_edge", context={"online": False})
        self.assertFalse(edge["result"]["quantum_hardware"])
        self.assertEqual(edge["result"]["placement"], "edge_offline")

        stream = self._run("omni_stream", context={"bandwidth_kbps": 400})
        self.assertFalse(stream["result"]["latency_guarantee"])
        self.assertEqual(stream["result"]["adaptive_bitrate_kbps"], 800)

    def test_search_deduplicates_and_keeps_provenance(self) -> None:
        output = self._run("omni_search", context={"queries": ["a", "b"]})
        sources = output["result"]["sources"]
        self.assertTrue(output["result"]["consulted"])
        self.assertTrue(output["result"]["deduplicated"])
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]["provenance"], "https://example.test/source")

        offline = AgentOrchestrator(searcher=None)
        missing = offline.submit(AgentTask(agent_id="omni_search", objective="actualité")).as_dict()
        self.assertFalse(missing["result"]["consulted"])
        self.assertIn("search_not_performed", missing["errors"])

    def test_veritas_reports_conflict_without_lie_certainty(self) -> None:
        output = self._run(
            "veritas",
            context={
                "statements": [
                    {"subject": "délai", "predicate": "est", "object": "lundi"},
                    {"subject": "délai", "predicate": "est", "object": "mardi"},
                ],
                "stress_estimate": 0.4,
            },
        )
        result = output["result"]
        self.assertTrue(result["inconsistency"])
        self.assertEqual(result["stress_estimate"], 0.4)
        self.assertFalse(result["human_lie_detected"])
        self.assertEqual(result["deepfake_assessment"], "not_performed")
        self.assertEqual(result["risk"], "review")
        self.assertFalse(self.orchestrator.get("veritas").tools.permits("lie_detection_certainty"))

    def test_quantum_calc_uses_cpu_and_does_not_claim_quantum_hardware(self) -> None:
        output = self._run("quantum_calc", context={"numbers": [1, 2, 3]})
        result = output["result"]
        self.assertEqual(result["value"], 6)
        self.assertTrue(result["verified"])
        self.assertEqual(result["selected_hardware"], "cpu")
        self.assertFalse(result["hardware"]["quantum_hardware"])
        self.assertFalse(result["quantum_claim"])
        self.assertLess(output["confidence"], 1)

    def test_autonomous_plans_without_external_execution(self) -> None:
        output = self._run("omni_autonomous", objective="Prépare entièrement mon projet.")
        result = output["result"]
        self.assertTrue(result["plan"])
        self.assertIn("omni_explorer", result["agents"])
        self.assertIn("veritas", result["agents"])
        self.assertFalse(result["executed_external"])
        self.assertTrue(result["verification"])

        media = self._run("omni_autonomous", objective="Prépare une vidéo de lancement.")
        self.assertIn("omni_director", media["result"]["agents"])
        self.assertIn("omni_vfx", media["result"]["agents"])

    def test_consensus_is_not_absolute_truth(self) -> None:
        left = self.orchestrator.submit(AgentTask(agent_id="omni_eco", objective="même", context={"battery_percent": 10}))
        right = self.orchestrator.submit(AgentTask(agent_id="omni_edge", objective="même", context={"online": False}))
        disagreement = self.orchestrator.consensus([left, right])
        self.assertEqual(disagreement["verdict"], "DISAGREEMENT")
        self.assertFalse(disagreement["vote_is_truth"])
        uncertain = self.orchestrator.consensus([left])
        self.assertEqual(uncertain["verdict"], "UNCERTAINTY")

    def test_scenarios(self) -> None:
        search = self.orchestrator.scenario("search_veritas", {"mission_id": "s1"})
        self.assertEqual(search["steps"][0]["agent_id"], "omni_search")
        self.assertTrue(search["steps"][0]["result"]["consulted"])
        self.assertEqual(search["steps"][1]["agent_id"], "veritas")

        calc = self.orchestrator.scenario("calc_veritas", {"mission_id": "s2", "numbers": [4, 5]})
        self.assertEqual(calc["steps"][0]["result"]["value"], 9)
        self.assertEqual(calc["steps"][1]["agent_id"], "veritas")

        studio = self.orchestrator.scenario("director_vfx_maestro", {"mission_id": "s3"})
        self.assertEqual([step["agent_id"] for step in studio["steps"]], ["omni_director", "omni_vfx", "omni_maestro"])
        self.assertEqual(studio["steps"][1]["result"]["accepted_events"], 1)

        voice = self.orchestrator.scenario("listener_writer_voice", {"mission_id": "s4"})
        self.assertEqual([step["agent_id"] for step in voice["steps"]], ["omni_listener", "omni_ghostwriter", "omni_voice"])
        self.assertIn("bonjour", voice["steps"][0]["result"]["transcript"])
        self.assertFalse(voice["steps"][1]["result"]["sent"])

        review = self.orchestrator.scenario("autonomous_review", {"mission_id": "s5"})
        self.assertEqual(review["steps"][0]["agent_id"], "omni_autonomous")
        self.assertFalse(review["steps"][0]["result"]["executed_external"])
        self.assertEqual(review["steps"][1]["agent_id"], "veritas")

        resumed = self.orchestrator.scenario("interrupt_resume", {"mission_id": "s6"})
        self.assertTrue(resumed["paused"]["interrupted"])
        self.assertEqual(resumed["paused"]["state"], "WAITING")
        self.assertFalse(resumed["resumed"]["interrupted"])
        self.assertEqual(resumed["resumed"]["state"], "RUNNING")

        failover = self.orchestrator.scenario("failover", {"mission_id": "s7"})
        self.assertEqual(failover["failed"]["status"], "FAILED")
        self.assertEqual(failover["relay"]["status"], "COMPLETED")
        self.assertEqual(failover["relay"]["agent_id"], "omni_search")

        contradiction = self.orchestrator.scenario("contradiction", {"mission_id": "s8"})
        self.assertEqual(contradiction["consensus"]["verdict"], "DISAGREEMENT")
        self.assertFalse(contradiction["consensus"]["vote_is_truth"])

        denied = self.orchestrator.scenario("permission_denied", {"mission_id": "s9"})
        self.assertEqual(denied["step"]["status"], "BLOCKED")
        self.assertFalse(denied["step"]["result"]["authorized"])

        timed = self.orchestrator.scenario("timeout", {"mission_id": "s10"})
        self.assertEqual(timed["step"]["status"], "FAILED")
        self.assertIn("timeout", timed["step"]["errors"])

    def test_coordinate_plan_invokes_named_agents(self) -> None:
        result = self.orchestrator.scenario(
            "coordinate_plan",
            {
                "mission_id": "coord-1",
                "correlation_id": "corr-coord",
                "objective": "Prépare entièrement mon projet.",
            },
        )
        self.assertEqual(result["planned_agents"], ["omni_explorer", "veritas", "omni_executor"])
        self.assertFalse(result["executed_external"])
        self.assertEqual(result["correlation_id"], "corr-coord")
        self.assertEqual(result["steps"][0]["agent_id"], "omni_autonomous")
        self.assertFalse(result["steps"][0]["result"]["executed_external"])
        invoked = result["steps"][1:]
        self.assertEqual([step["agent_id"] for step in invoked], result["planned_agents"])
        for step in result["steps"]:
            self.assertEqual(step["correlation_id"], "corr-coord")
            self.assertEqual(step["mission_id"], "coord-1")
            stored = self.orchestrator.runtime.status(step["task_id"])
            self.assertIsNotNone(stored)
            assert stored is not None
            self.assertEqual(stored.agent_id, step["agent_id"])
            self.assertEqual(stored.status, step["status"])
        explorer, veritas, executor = invoked
        self.assertEqual(explorer["status"], "COMPLETED")
        self.assertTrue(explorer["result"]["consulted"])
        self.assertEqual(veritas["status"], "COMPLETED")
        self.assertFalse(veritas["result"]["human_lie_detected"])
        self.assertEqual(executor["status"], "COMPLETED")
        self.assertFalse(executor["result"]["executed"])
        self.assertNotIn("external_action", executor["side_effects"])

    def test_coordinate_plan_reports_missing_agent(self) -> None:
        removed = self.orchestrator._all.pop("omni_explorer")
        try:
            result = self.orchestrator.scenario(
                "coordinate_plan",
                {
                    "mission_id": "coord-missing",
                    "correlation_id": "corr-missing",
                    "objective": "Prépare entièrement mon projet.",
                },
            )
        finally:
            self.orchestrator._all["omni_explorer"] = removed
        missing = next(step for step in result["steps"] if step["agent_id"] == "omni_explorer")
        self.assertEqual(missing["status"], "FAILED")
        self.assertIn("unknown_agent", missing["errors"])
        self.assertFalse(result["executed_external"])
        executor = next(step for step in result["steps"] if step["agent_id"] == "omni_executor")
        self.assertFalse(executor["result"]["executed"])

    def test_http_discovery_task_approval_and_openapi(self) -> None:
        listed = asyncio.run(list_agents())
        self.assertEqual(len(listed["agents"]), 20)
        listener = asyncio.run(agent_status("omni_listener"))
        self.assertEqual(listener["name"], "OMNI LISTENER")
        with self.assertRaises(HTTPException):
            asyncio.run(agent_status("unknown"))

        created = asyncio.run(
            create_task(
                TaskRequest(
                    agent_id="omni_search",
                    objective="sources",
                    mission_id="http-1",
                    context={"queries": ["alpha"]},
                )
            )
        )
        self.assertEqual(created["status"], "COMPLETED")
        self.assertTrue(created["result"]["consulted"])
        fetched = asyncio.run(task_status(created["task_id"]))
        self.assertEqual(fetched["task_id"], created["task_id"])

        pending = asyncio.run(cancel_task("task_not_started"))
        self.assertEqual(pending["status"], "CANCELLED")
        self.assertTrue(pending["pending"])
        approval = asyncio.run(approve_task(created["task_id"]))
        self.assertTrue(approval["approved"])
        self.assertFalse(approval["executed"])

        scenario = asyncio.run(run_scenario("calc_veritas", ScenarioRequest(numbers=[2, 2], mission_id="http-2")))
        self.assertEqual(scenario["steps"][0]["result"]["value"], 4)
        with self.assertRaises(HTTPException):
            asyncio.run(run_scenario("missing", ScenarioRequest()))

        from app.main import app

        paths = app.openapi()["paths"]
        for path in (
            "/agent_ecosystem/agents",
            "/agent_ecosystem/agents/{agent_id}",
            "/agent_ecosystem/tasks",
            "/agent_ecosystem/tasks/{task_id}",
            "/agent_ecosystem/tasks/{task_id}/cancel",
            "/agent_ecosystem/tasks/{task_id}/approve",
            "/agent_ecosystem/scenarios/{scenario_id}",
        ):
            self.assertIn(path, paths)


if __name__ == "__main__":
    unittest.main()
