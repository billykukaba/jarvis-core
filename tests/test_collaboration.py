"""A7 autonomy and collaboration bridge. No second orchestrator."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.collaboration.bridge import preview_authorization, public_mission
from app.collaboration.session import assist_mission
from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.orchestration import CognitiveRouter, CognitiveSuperCore, CycleInput
from app.memory.memory_engine import MemoryEngine
from app.personality.catalog import list_profiles
from app.sovereign_autonomy.engine import SovereignRuntime


def _core(path: Path) -> tuple[CognitiveSuperCore, EngineMemoryPort]:
    port = EngineMemoryPort(MemoryEngine(path))
    return CognitiveSuperCore(port), port


class CollaborationTests(unittest.TestCase):
    def test_existing_catalogs_and_router_are_preserved(self) -> None:
        self.assertEqual(len(AgentOrchestrator().catalog()), 20)
        self.assertEqual(len(list_profiles()), 110)
        self.assertEqual(CognitiveRouter().route("Mission autonome : prépare le dossier."), "omni_autonomy_collab")
        self.assertEqual(CognitiveRouter().route("Coordonne les agents pour ce projet."), "omni_autonomy_collab")
        self.assertEqual(CognitiveRouter().route("Prépare le dossier."), "mission_engine")
        self.assertEqual(CognitiveRouter().route("Bonjour."), "direct_response")

    def test_preview_blocks_blind_external_without_claiming_success(self) -> None:
        preview = preview_authorization("Publie ce message.")
        self.assertFalse(preview["allowed"])
        self.assertFalse(preview["executed"])
        self.assertGreaterEqual(preview["level"], 3)
        public = public_mission(None)
        self.assertFalse(public["claimed_success"])
        self.assertFalse(public["executed_external"])
        self.assertTrue(public["requires_human"])

    def test_assist_mission_uses_sovereign_runtime_and_cycle(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core, port = _core(path)
        result = assist_mission(core, "ada", "Prépare le dossier.", memory=port)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["capability_id"], "omni_autonomy_collab")
        self.assertFalse(result["authorized_action"])
        self.assertFalse(result["executed_external"])
        self.assertFalse(result["model_used"])
        self.assertEqual(result["mission_state"], "COMPLETED")
        self.assertTrue(result["mission_id"])
        self.assertGreaterEqual(len(result["autonomy"]["subtasks"]), 2)
        self.assertIn("omni_explorer", result["autonomy"]["agents"])
        self.assertIn("sous-tâche", result["user_visible"])

    def test_sensitive_action_escalates_without_external_execution(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core, port = _core(path)
        denied = assist_mission(core, "ada", "Publie ce message.", memory=port)
        self.assertEqual(denied["mission_state"], "ESCALATED")
        self.assertFalse(denied["executed_external"])
        self.assertFalse(denied["claimed_success"])
        self.assertTrue(denied["requires_human"])
        self.assertFalse(denied["authorized_action"])
        critical = assist_mission(core, "ada", "Supprime le compte.", memory=port)
        self.assertEqual(critical["mission_state"], "ESCALATED")
        self.assertFalse(critical["executed_external"])

    def test_pause_resume_cancel_and_agent_fallback(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core, port = _core(path)
        paused = assist_mission(
            core,
            "ada",
            "Prépare le dossier.",
            memory=port,
            pause_after=1,
        )
        self.assertEqual(paused["mission_state"], "PAUSED")
        mission_id = paused["mission_id"]
        self.assertTrue(mission_id)
        resumed = assist_mission(
            core,
            "ada",
            action="resume",
            mission_id=mission_id,
            memory=port,
        )
        self.assertIn(resumed["mission_state"], {"COMPLETED", "ESCALATED", "FAILED"})
        cancelled = assist_mission(
            core,
            "ada",
            "Prépare le dossier pour annulation.",
            memory=port,
            pause_after=0,
        )
        stop = assist_mission(
            core,
            "ada",
            action="cancel",
            mission_id=cancelled["mission_id"],
            memory=port,
        )
        self.assertEqual(stop["mission_state"], "CANCELLED")
        self.assertFalse(stop["executed_external"])

        runtime = SovereignRuntime(port, orchestrator=core.agent_orchestrator())
        healed = runtime.start("ada", "Prépare le dossier.", fail_agent="omni_explorer")
        self.assertEqual(healed["corrections"][0]["to"], "omni_search")
        self.assertEqual(healed["state"], "COMPLETED")

    def test_cycle_preview_path_does_not_execute(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core, _port = _core(path)
        cycle = core.run_sync(
            CycleInput(
                utterance="Statut de la mission autonome",
                user_id="bob",
            )
        )
        self.assertEqual(cycle["status"], "ok")
        self.assertEqual(cycle["capability_id"], "omni_autonomy_collab")
        self.assertEqual(cycle["autonomy"]["state"], "preview")
        self.assertFalse(cycle["autonomy"]["executed_external"])
        self.assertFalse(cycle["authorized_action"])
        self.assertIn("Aperçu", cycle["user_visible"])

    def test_multi_agent_coordination_signal_stays_on_existing_orchestrator(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core, port = _core(path)
        result = assist_mission(
            core,
            "ada",
            "Coordonne les agents : prépare entièrement le plan projet.",
            memory=port,
        )
        self.assertEqual(result["capability_id"], "omni_autonomy_collab")
        self.assertEqual(len(core.agent_orchestrator().catalog()), 20)
        self.assertFalse(result["executed_external"])


if __name__ == "__main__":
    unittest.main()
