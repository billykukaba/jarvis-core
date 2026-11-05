"""Anti-latency catalogs stay outside the kernel and do not leak a cache."""

from __future__ import annotations

import unittest

from app.anti_latency.measure import measure_baseline
from app.anti_latency.registry import advise, list_super_agents, reset_cache, run_agent


class AntiLatencyTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_cache()

    def test_six_supers_of_ten(self) -> None:
        rows = list_super_agents()
        self.assertEqual(len(rows), 6)
        seen = [agent for row in rows for agent in row["agents"]]
        self.assertEqual(len(seen), 60)
        self.assertEqual(len(set(seen)), 60)
        for row in rows:
            self.assertEqual(len(row["agents"]), 10)

    def test_checks_and_permissions_stay(self) -> None:
        pruned = run_agent(
            "al_reasoning",
            "redundant_step_pruner",
            {"steps": ["calcul", "calcul", "vérifie la source"]},
        )
        self.assertEqual(pruned["result"]["steps"], ["calcul", "vérifie la source"])
        self.assertFalse(pruned["result"]["checks_removed"])
        guarded = run_agent("al_routing", "route_guard", {"text": "supprime le message"})
        self.assertEqual(guarded["status"], "BLOCKED")
        self.assertFalse(guarded["result"]["authorized_action"])
        self.assertFalse(guarded["result"]["accelerated"])

    def test_dependencies_stay_ordered(self) -> None:
        tasks = [
            {"task_id": "write", "depends_on": ["read"], "duration_ms": 5},
            {"task_id": "read", "duration_ms": 2},
            {"task_id": "pay", "sensitive": True, "objective": "paie la facture"},
        ]
        ordered = run_agent("al_parallel", "dependency_sorter", {"tasks": tasks})
        order = ordered["result"]["order"]
        self.assertLess(order.index("read"), order.index("write"))
        self.assertIn("pay", order)
        self.assertFalse(ordered["result"]["parallel_started"])
        held = run_agent("al_parallel", "permission_before_parallel", {"tasks": tasks})
        self.assertIn("pay", held["result"]["serial_permission"])
        self.assertNotIn("pay", held["result"]["parallel"])
        self.assertFalse(held["result"]["authorized_action"])
        cycle = run_agent(
            "al_parallel",
            "dependency_sorter",
            {"tasks": [{"task_id": "a", "depends_on": ["b"]}, {"task_id": "b", "depends_on": ["a"]}]},
        )
        self.assertEqual(cycle["status"], "BLOCKED")

    def test_cache_never_crosses_users(self) -> None:
        stored = run_agent(
            "al_cache",
            "deterministic_store",
            {"user_id": "ada", "key": "note", "value": "secret", "deterministic": True, "private": True},
        )
        self.assertTrue(stored["result"]["stored"])
        self.assertFalse(stored["result"]["disk_written"])
        owner = run_agent("al_cache", "hit_lookup", {"user_id": "ada", "key": "note"})
        other = run_agent("al_cache", "user_isolation", {"user_id": "bob", "key": "note"})
        self.assertEqual(owner["result"]["value"], "secret")
        self.assertFalse(other["result"]["hit"])
        self.assertIsNone(other["result"]["value"])
        self.assertFalse(other["result"]["leaked"])
        refused = run_agent(
            "al_cache",
            "sensitive_refuse",
            {"user_id": "ada", "key": "secret-note", "value": "hidden", "deterministic": True},
        )
        self.assertEqual(refused["status"], "BLOCKED")
        self.assertFalse(refused["result"]["stored"])

    def test_routing_and_calls_stay_local(self) -> None:
        route = run_agent(
            "al_routing",
            "availability_filter",
            {"candidates": ["mission", "azure", "search", "memory"]},
        )
        self.assertEqual(route["result"]["allowed"], ["mission", "memory"])
        self.assertFalse(route["result"]["models_called"])
        self.assertFalse(route["result"]["azure_used"])
        plan = run_agent(
            "al_network",
            "call_plan",
            {"calls": [{"target": "memory", "body": "a"}, {"target": "memory", "body": "a"}, {"target": "azure", "body": "b"}]},
        )
        self.assertEqual(len(plan["result"]["calls"]), 1)
        self.assertEqual(plan["result"]["skipped"], ["azure"])
        self.assertFalse(plan["result"]["connector_called"])
        self.assertFalse(plan["result"]["bytes_sent"])

    def test_advice_does_not_enter_the_kernel(self) -> None:
        advice = advise({"text": "Bonjour", "tasks": [{"task_id": "read"}]})
        self.assertFalse(advice["result"]["kernel_called"])
        self.assertFalse(advice["result"]["second_brain"])
        self.assertFalse(advice["result"]["applied_to_kernel"])
        self.assertFalse(advice["result"]["gain_claimed"])
        self.assertIn("al_reasoning", advice["result"]["domains"])
        self.assertIn("al_parallel", advice["result"]["domains"])

    def test_baseline_is_measured_not_promised(self) -> None:
        report = measure_baseline(3)
        self.assertFalse(report["kernel_modified"])
        self.assertFalse(report["disk_touched"])
        self.assertFalse(report["gain_claimed"])
        self.assertFalse(report["gain_measured"])
        self.assertIsNone(report["reference_seconds"])
        self.assertEqual(report["target_reduction"], 0.5)
        sensitive = report["profiles"]["sensitive"]
        self.assertFalse(sensitive["authorized_action"])
        self.assertGreaterEqual(sensitive["p95_ms"], sensitive["p50_ms"])
        self.assertFalse(sensitive["streaming"])


if __name__ == "__main__":
    unittest.main()
