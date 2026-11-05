"""Persistent intelligence and the twelve study poles stay outside the kernel."""

from __future__ import annotations

import unittest

from app.persistent_intelligence.registry import list_capabilities, run_capability
from app.study_poles.registry import list_poles, run_agent


class PersistentIntelligenceTests(unittest.TestCase):
    def test_thirty_five_capabilities(self) -> None:
        identifiers = list_capabilities()
        self.assertEqual(len(identifiers), 35)
        self.assertEqual(len(set(identifiers)), 35)

    def test_kernel_helpers_stay_bounded(self) -> None:
        intent = run_capability("intent_prediction", {"text": "Prépare la réunion"})
        self.assertEqual(intent["result"]["label"], "prepare_meeting")
        self.assertFalse(intent["result"]["authorized_action"])
        futures = run_capability("future_simulation", {"text": "Prépare le plan"})
        self.assertEqual(len(futures["result"]["scenarios"]), 2)
        self.assertFalse(futures["result"]["forecast_guaranteed"])
        conflict = run_capability("contradiction_memory", {"left": "A", "right": "B"})
        self.assertTrue(conflict["result"]["conflict"])
        self.assertFalse(conflict["result"]["overwritten"])
        relation = run_capability("relationship_levels", {"level": "unknown", "event": "trust"})
        self.assertEqual(relation["result"]["level"], "familiar")
        self.assertFalse(relation["result"]["inferred"])

    def test_missing_engines_do_not_run(self) -> None:
        router = run_capability("model_agnostic_router", {})
        self.assertFalse(router["result"]["models_called"])
        collective = run_capability("omni_collective", {"share": True, "authorized_results": ["résumé"]})
        self.assertEqual(collective["result"]["shared"], ["résumé"])
        self.assertFalse(collective["result"]["private_memory_read"])
        self.assertFalse(collective["result"]["memories_merged"])
        lab = run_capability("self_improvement_lab", {})
        self.assertFalse(lab["result"]["source_modified"])
        media = run_capability("self_media", {})
        self.assertFalse(media["result"]["media_written"])
        loop = run_capability("discovery_loop", {})
        self.assertFalse(loop["result"]["executed"])
        self.assertFalse(router["external_execution"])

    def test_unknown_capability_fails(self) -> None:
        missing = run_capability("not_in_plan", {})
        self.assertEqual(missing["status"], "FAILED")


class StudyPoleTests(unittest.TestCase):
    def test_twelve_poles_keep_named_agents(self) -> None:
        poles = list_poles()
        self.assertEqual(len(poles), 12)
        identifiers = [agent for pole in poles for agent in pole["agents"]]
        self.assertEqual(len(identifiers), 120)
        self.assertEqual(len(set(identifiers)), 120)
        self.assertEqual(poles[0]["agents"][:4], [
            "formal_proof",
            "symbolic_solver",
            "constraint_verifier",
            "math_error_detector",
        ])
        for pole in poles:
            self.assertEqual(len(pole["agents"]), 10)

    def test_local_checks_and_blocked_actions(self) -> None:
        math = run_agent("formal_reasoning", "math_error_detector", {"expression": "2+3*4"})
        self.assertEqual(math["result"]["value"], 14)
        self.assertFalse(math["result"]["proof"])
        syntax = run_agent("software_factory", "syntax_check", {"source": "value = 1"})
        self.assertTrue(syntax["result"]["valid"])
        self.assertFalse(syntax["result"]["executed"])
        robot = run_agent("embodied_intelligence", "safe_control", {"confirmed": True})
        self.assertFalse(robot["result"]["actuated"])
        climate = run_agent("earth_systems", "climate_scenario", {})
        self.assertFalse(climate["result"]["modeled"])
        legal = run_agent("legal_compliance", "legal_document_analysis", {"clauses": ["article 1"]})
        self.assertFalse(legal["result"]["legal_advice"])
        gate = run_agent("scientific_instruments", "protocol_gate", {})
        self.assertEqual(gate["status"], "BLOCKED")
        self.assertFalse(gate["result"]["controlled"])
        self.assertFalse(robot["external_execution"])


if __name__ == "__main__":
    unittest.main()
