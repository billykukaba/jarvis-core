"""A10 OLMo adapter tests. No weights are downloaded; olmo stays disconnected."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.orchestration import CognitiveRouter, CognitiveSuperCore, CycleInput
from app.engines.registry import list_engines, run_engine
from app.foundation_model.adapter import OlmoAdapter, get_adapter, reset_adapter
from app.foundation_model.cycle_bridge import assist_with_foundation
from app.foundation_model.hardware import load_decision, probe_hardware
from app.foundation_model.inventory import TARGET_MODEL_ID, official_inventory, weight_bytes_total
from app.memory.memory_engine import MemoryEngine
from app.personality.catalog import list_profiles


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


class FoundationOlmoA10Tests(unittest.TestCase):
    def setUp(self) -> None:
        reset_adapter()

    def test_inventory_and_hardware_gate_refuse_load(self) -> None:
        inventory = official_inventory()
        self.assertEqual(inventory["target_model_id"], TARGET_MODEL_ID)
        self.assertEqual(inventory["license_weights"], "Apache-2.0")
        self.assertFalse(inventory["weights_downloaded"])
        self.assertGreater(weight_bytes_total(), 13 * 1024**3)
        self.assertLess(weight_bytes_total(), 15 * 1024**3)
        hw = probe_hardware()
        self.assertIn("gpu", hw)
        decision = load_decision()
        self.assertFalse(decision["allowed"])
        self.assertFalse(decision["olmo_connected"])
        self.assertFalse(decision["auto_download"])
        self.assertTrue(decision["reasons"])

    def test_adapter_stays_disconnected_and_blocks_private_memory(self) -> None:
        adapter = OlmoAdapter()
        status = adapter.status()
        self.assertFalse(status["olmo_connected"])
        self.assertFalse(status["models_called"])
        self.assertFalse(status["azure_used"])
        denied = adapter.generate("ada", "Bonjour", private_memories=["SECRET"], include_private=True)
        self.assertEqual(denied["status"], "BLOCKED")
        self.assertEqual(denied["reason"], "private_memory_not_sent_to_foundation_model")
        self.assertFalse(denied["private_memory_sent"])
        reply = adapter.generate("ada", "Explique OLMo sans action externe.")
        self.assertIn(reply["status"], {"NOT_CONNECTED", "BLOCKED"})
        self.assertFalse(reply["olmo_connected"])
        self.assertFalse(reply["models_called"])
        self.assertFalse(reply["executed_external"])

    def test_cycle_bridge_and_router_keep_control(self) -> None:
        self.assertEqual(CognitiveRouter().route("Utilise OLMo pour résumer cette idée."), "omni_foundation_olmo")
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        result = assist_with_foundation(core, "ada", "Appelle OLMo pour une explication.")
        self.assertEqual(result["status"], "ok")
        self.assertFalse(result["authorized_action"])
        self.assertFalse(result["olmo_connected"])
        self.assertIn("n'est pas connecté", result["user_visible"])
        self.assertFalse(result["foundation_model"]["olmo_connected"])
        cycle = core.run_sync(CycleInput(utterance="Parle avec le foundation model.", user_id="ada"))
        self.assertEqual(cycle["capability_id"], "omni_foundation_olmo")
        self.assertFalse(cycle["foundation_model"]["olmo_connected"])

    def test_gateway_engines_and_catalogs_preserved(self) -> None:
        gateway = run_engine("llm_gateway", {})
        self.assertEqual(gateway["status"], "NOT_CONNECTED")
        self.assertFalse(gateway["result"]["olmo_connected"])
        router = run_engine("model_router", {})
        self.assertEqual(router["status"], "NOT_CONNECTED")
        self.assertFalse(router["result"]["connected"])
        provider = run_engine("provider_adapter", {})
        self.assertEqual(provider["result"]["providers"]["olmo"]["status"], "not_connected")
        self.assertEqual(provider["result"]["providers"]["azure"]["status"], "not_connected")
        self.assertEqual(len(list_engines()), 35)
        self.assertEqual(len(AgentOrchestrator().catalog()), 20)
        self.assertEqual(len(list_profiles()), 110)
        self.assertFalse(get_adapter().status()["olmo_connected"])


if __name__ == "__main__":
    unittest.main()
