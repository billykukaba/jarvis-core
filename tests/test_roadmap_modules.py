"""Roadmap modules 51–60. No paid model, no cloud, no external execution."""

from __future__ import annotations

import unittest

from app.roadmap.registry import list_modules, run_module


class RoadmapModuleTests(unittest.TestCase):
    def test_catalog_keeps_sixty_modules(self) -> None:
        modules = list_modules()
        self.assertEqual(len(modules), 60)
        self.assertEqual([item["module"] for item in modules if item["implemented_here"]], list(range(51, 61)))

    def test_planning_prepares_and_blocks_high_risk(self) -> None:
        plan = run_module(51, {"text": "Prépare le projet", "operation": "plan"})
        self.assertGreaterEqual(len(plan["result"]["tasks"]), 3)
        self.assertFalse(plan["result"]["executed"])
        self.assertFalse(plan["result"]["persisted_to_user_disk"])
        self.assertFalse(plan["result"]["llm_used"])
        paused = run_module(51, {"text": "Prépare le projet", "operation": "pause"})
        self.assertEqual(paused["result"]["mission_state"], "WAITING")
        blocked = run_module(51, {"text": "publie la vidéo"})
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["result"]["human_validation"], "required")
        self.assertFalse(blocked["external_execution"])

    def test_later_modules_do_not_invent_media_or_memory(self) -> None:
        security = run_module(52, {"text": "publie le live", "roles": ["research", "security", "creative"]})
        self.assertEqual(security["status"], "BLOCKED")
        self.assertFalse(security["result"]["swarm_spawned"])
        voice = run_module(54, {})
        self.assertEqual(voice["result"]["voice_default"], "feminine")
        self.assertFalse(voice["result"]["audio_written"])
        shared = run_module(55, {"share": True, "authorized": ["résumé public"]})
        self.assertEqual(shared["result"]["shared"], ["résumé public"])
        self.assertFalse(shared["result"]["private_memory_read"])
        media = run_module(56, {"text": "crée une vidéo"})
        self.assertFalse(media["result"]["videos_written"])
        scene = run_module(58, {})
        self.assertFalse(scene["result"]["frames_read"])
        synthesis = run_module(60, {"capabilities": ["mission", "video_magic"]})
        self.assertEqual(synthesis["result"]["matched"], ["mission"])
        self.assertEqual(synthesis["result"]["missing"], ["video_magic"])
        self.assertFalse(synthesis["result"]["new_capability_created"])


if __name__ == "__main__":
    unittest.main()
