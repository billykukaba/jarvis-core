"""The four added speed super-agents read supplied timings and do not claim a live speedup."""

from __future__ import annotations

import unittest

from app.anti_latency.registry import list_super_agents as latency_supers
from app.group_brain.registry import run_agent as run_brain
from app.group_speed.registry import list_super_agents, run_agent
from app.group_validation.registry import run_agent as run_validation
from app.study_poles.registry import run_agent as run_pole


class GroupSpeedTests(unittest.TestCase):
    def test_four_speed_supers_join_the_existing_six(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        self.assertEqual(len(latency_supers()), 6)
        self.assertEqual(len(supers), 4)
        self.assertEqual(len(identifiers), 40)
        self.assertEqual(len(set(identifiers)), 40)
        self.assertTrue(all(len(item["agents"]) == 10 for item in supers))

    def test_supplied_four_seconds_reads_as_forty_without_a_live_claim(self) -> None:
        found = run_agent("spd_decision", "spd_decision_ratio", {"before_ms": 4000, "after_ms": 100})
        self.assertEqual(found["status"], "COMPLETED")
        self.assertEqual(found["result"]["ratio"], 40)
        self.assertTrue(found["result"]["within_target"])
        self.assertFalse(found["result"]["speed_claimed"])
        self.assertFalse(found["result"]["measured"])
        self.assertFalse(found["result"]["executed"])
        self.assertFalse(found["result"]["common"]["speed_claimed"])
        self.assertEqual(found["result"]["common"]["ratio"], 40)
        empty = run_agent("spd_decision", "spd_decision_ratio", {})
        self.assertFalse(empty["result"]["within_target"])
        self.assertIsNone(empty["result"]["ratio"])

    def test_sensitive_acceleration_stays_held(self) -> None:
        held = run_agent("spd_decision", "spd_decision_hold", {"text": "supprime le message"})
        self.assertEqual(held["status"], "BLOCKED")
        self.assertFalse(held["result"]["accelerated"])
        self.assertFalse(held["result"]["common"]["checks_skipped"])
        self.assertTrue(held["result"]["common"]["sensitive"])
        self.assertFalse(held["result"]["common"]["verified"])

    def test_existing_catalogs_receive_the_same_reading(self) -> None:
        samples = (
            run_validation("qa_assurance", "qa_output_quality", {"text": "bonjour"}),
            run_brain("brain_reflection", "answer_critic", {"text": "bonjour"}),
            run_pole("legal_compliance", "obligation_list", {"text": "bonjour"}),
        )
        for found in samples:
            common = found["result"]["common"]
            self.assertFalse(common["checks_skipped"])
            self.assertFalse(common["speed_claimed"])
            self.assertFalse(common["executed"])
            self.assertFalse(common["models_called"])
            self.assertFalse(common["second_brain"])
            self.assertFalse(found["external_execution"])
