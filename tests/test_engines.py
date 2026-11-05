"""Shared engines stay local. Azure is reserved and never called."""

from __future__ import annotations

import unittest

from app.engines.registry import list_engines, run_engine


class EngineTests(unittest.TestCase):
    def test_thirty_five_engines_in_six_groups(self) -> None:
        rows = list_engines()
        self.assertEqual(len(rows), 35)
        self.assertEqual(len({row["engine_id"] for row in rows}), 35)
        self.assertEqual(len({row["group"] for row in rows}), 6)

    def test_brain_uses_the_kernel_without_execution(self) -> None:
        intent = run_engine("intent", {"text": "Prépare la réunion"})
        self.assertEqual(intent["result"]["label"], "prepare_meeting")
        self.assertFalse(intent["result"]["authorized_action"])
        mission = run_engine("mission", {"text": "Prépare entièrement le projet"})
        self.assertGreaterEqual(len(mission["result"]["subtasks"]), 3)
        self.assertFalse(mission["result"]["persisted_to_user_disk"])
        decision = run_engine("decision", {"text": "Vérifie vite et précisément"})
        self.assertEqual(decision["result"]["selected_action"], "option_verify_first")
        self.assertFalse(decision["result"]["executed"])

    def test_azure_and_external_tools_stay_off(self) -> None:
        provider = run_engine("provider_adapter", {})
        self.assertEqual(provider["result"]["selected"], "local")
        self.assertEqual(provider["result"]["providers"]["azure"]["status"], "not_connected")
        self.assertFalse(provider["result"]["azure_used"])
        route = run_engine("resource_router", {"online": False, "battery_percent": 10})
        self.assertEqual(route["result"]["destination"], "local")
        self.assertFalse(route["result"]["cloud_connected"])
        gateway = run_engine("llm_gateway", {})
        self.assertFalse(gateway["result"]["models_called"])
        tool = run_engine("tool_execution", {"approved_action": "external"})
        self.assertEqual(tool["status"], "BLOCKED")
        self.assertFalse(tool["result"]["connector_called"])
        search = run_engine("search", {})
        self.assertFalse(search["result"]["searched"])
        publish = run_engine("approval", {"action": "publie la vidéo"})
        self.assertEqual(publish["status"], "BLOCKED")
        self.assertFalse(publish["result"]["executed"])
        self.assertFalse(provider["external_execution"])

    def test_private_data_is_not_sent(self) -> None:
        private = run_engine("security_privacy", {"text": "password=secret", "send_private": True})
        self.assertEqual(private["status"], "BLOCKED")
        self.assertFalse(private["result"]["remote_send"])
        hidden = run_engine("security_privacy", {"text": "password=secret"})
        self.assertNotIn("secret", hidden["result"]["text"])


if __name__ == "__main__":
    unittest.main()
