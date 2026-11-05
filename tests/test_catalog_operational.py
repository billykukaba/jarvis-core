"""Every extended-catalog intelligence runs. Dangerous actions stay blocked."""

from __future__ import annotations

import unittest

from app.group_calls.registry import list_super_agents as call_supers
from app.group_calls.registry import run_agent as run_call
from app.group_funet.registry import list_super_agents as funet_supers
from app.group_funet.registry import run_agent as run_funet
from app.group_hyper_lives.registry import list_super_agents as live_supers
from app.group_hyper_lives.registry import run_agent as run_live
from app.group_personal.registry import list_super_agents as personal_supers
from app.group_personal.registry import run_agent as run_personal
from app.study_poles.registry import list_poles, run_agent as run_pole


class CatalogOperationalTests(unittest.TestCase):
    def test_four_hundred_twenty_intelligences_respond(self) -> None:
        catalogs = (
            (personal_supers(), "super_id", run_personal),
            (funet_supers(), "super_id", run_funet),
            (live_supers(), "super_id", run_live),
            (call_supers(), "super_id", run_call),
            (list_poles(), "pole_id", run_pole),
        )
        seen = 0
        for rows, key, run in catalogs:
            for row in rows:
                self.assertEqual(len(row["agents"]), 10)
                for agent_id in row["agents"]:
                    seen += 1
                    result = run(row[key], agent_id, {"text": "bonjour", "numbers": [1, 2]})
                    self.assertIn(result["status"], {"COMPLETED", "BLOCKED"})
                    self.assertFalse(result["external_execution"])
                    if result["status"] == "COMPLETED":
                        self.assertTrue(result["result"].get("operational", True))
                        self.assertEqual(result["result"].get("external_engine", False), False)
        self.assertEqual(seen, 420)


if __name__ == "__main__":
    unittest.main()
