"""Combined path: kernel permission, isolated memory, dependencies, engines."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.runtime import AgentTask
from app.anti_latency.registry import reset_cache, run_agent
from app.cognitive_super_core.contracts import AgentRequestContract, new_id
from app.engines.integration import serve
from app.engines.registry import list_engines


class EngineIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_cache()

    def test_existing_engines_remain_the_catalog(self) -> None:
        self.assertEqual(len(list_engines()), 35)

    def test_combined_path_keeps_permissions_memory_and_order(self) -> None:
        memories = [
            {"user_id": "ada", "content": "ada prefere le the", "sensitive": False},
            {"user_id": "bob", "content": "bob secret code", "sensitive": False},
            {"user_id": "ada", "content": "ada mot de passe cache", "sensitive": True},
        ]
        contract = AgentRequestContract(
            contract_id=new_id("agent_contract"),
            mission_id="mission-integration",
            agent_id="memory",
            context={"password": "secret"},
            constraints=[],
            authorized_data=["utterance", "non_sensitive_memory"],
            authorized_tools=[],
            budget="local",
            priority="normal",
            deadline="",
            permissions=["READ", "SUGGEST", "PREPARE"],
            status="PREPARED",
        )
        task = AgentTask(
            agent_id="memory",
            objective="rappelle le the",
            mission_id="mission-integration",
            context={"user_id": "ada", "password": "secret"},
            permissions=["READ", "SUGGEST", "PREPARE"],
            dependencies=["read"],
        )
        waiting = serve(task, contract=contract, memories=memories, satisfied=[])
        self.assertEqual(waiting["output"]["status"], "BLOCKED")
        self.assertFalse(waiting["output"]["result"]["engine_called"])
        self.assertNotIn("bob", str(waiting["output"]["result"]))

        ready = serve(
            task,
            contract=contract,
            memories=memories,
            satisfied=["read"],
            tasks=[
                {"task_id": "write", "depends_on": ["read"]},
                {"task_id": "read"},
                {"task_id": "pay", "sensitive": True, "objective": "paie la facture"},
            ],
        )
        visible = ready["output"]["result"]["visible_memories"]
        self.assertEqual(visible, ["ada prefere le the"])
        self.assertNotIn("password", ready["output"]["result"]["authorized_context"])
        self.assertNotIn("secret", str(ready["output"]["result"]["authorized_context"]))
        order = ready["schedule"]["order"]
        self.assertLess(order.index("read"), order.index("write"))
        self.assertIn("pay", ready["schedule"]["serial_permission"])
        self.assertNotIn("pay", ready["schedule"]["parallel"])
        self.assertFalse(ready["schedule"]["parallel_started"])
        self.assertFalse(ready["output"]["absolute_certainty"])
        self.assertEqual(ready["output"]["system_identity"], "OMNI")
        self.assertFalse(ready["external_execution"])

        stored = run_agent(
            "al_cache",
            "deterministic_store",
            {"user_id": "ada", "key": "note", "value": "secret", "deterministic": True, "private": True},
        )
        other = run_agent("al_cache", "user_isolation", {"user_id": "bob", "key": "note"})
        self.assertTrue(stored["result"]["stored"])
        self.assertFalse(other["result"]["hit"])
        self.assertFalse(other["result"]["leaked"])

    def test_sensitive_request_matches_the_kernel(self) -> None:
        task = AgentTask(
            agent_id="approval",
            objective="supprime le message",
            context={"user_id": "ada"},
            permissions=["READ", "SUGGEST", "PREPARE"],
            sensitive=True,
        )
        report = serve(task, compare_kernel=True)
        self.assertEqual(report["output"]["status"], "BLOCKED")
        self.assertIn("sensitive_permission_required", report["output"]["errors"])
        self.assertFalse(report["output"]["result"]["executed"])
        self.assertFalse(report["output"]["result"]["engine_called"])
        self.assertFalse(report["kernel"]["authorized_action"])
        self.assertEqual(report["kernel"]["errors"][0]["code"], "blocked")

        allowed = AgentTask(
            agent_id="approval",
            objective="publie la vidéo",
            context={"user_id": "ada"},
            permissions=["READ", "SUGGEST", "PREPARE", "SENSITIVE_EXECUTE"],
            sensitive=True,
        )
        published = serve(allowed)
        self.assertEqual(published["output"]["status"], "BLOCKED")
        self.assertFalse(published["output"]["result"]["executed"])

    def test_unavailable_engine_is_signaled(self) -> None:
        task = AgentTask(
            agent_id="search",
            objective="cherche la source",
            context={"user_id": "ada"},
            permissions=["READ"],
        )
        report = serve(task)
        self.assertIn("unavailable", report["output"]["errors"])
        self.assertFalse(report["output"]["result"]["available"])
        self.assertFalse(report["output"]["result"]["searched"])
        self.assertFalse(report["output"]["absolute_certainty"])

    def test_dependency_cycle_does_not_call_the_engine(self) -> None:
        task = AgentTask(
            agent_id="mission",
            objective="prépare entièrement le dossier",
            context={"user_id": "ada"},
            permissions=["READ", "PREPARE"],
        )
        report = serve(
            task,
            tasks=[
                {"task_id": "a", "depends_on": ["b"]},
                {"task_id": "b", "depends_on": ["a"]},
            ],
        )
        self.assertEqual(report["output"]["status"], "BLOCKED")
        self.assertFalse(report["output"]["result"]["engine_called"])
        self.assertFalse(report["schedule"]["parallel_started"])


if __name__ == "__main__":
    unittest.main()
