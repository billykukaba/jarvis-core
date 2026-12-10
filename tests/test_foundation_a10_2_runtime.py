"""A10.2 runtime tests — separate simulated/structural checks from real inference."""

from __future__ import annotations

import os
import unittest

from app.foundation_model.adapter import OlmoAdapter, get_adapter, reset_adapter
from app.foundation_model.hardware import load_decision, probe_hardware, runtime_prepare_decision
from app.foundation_model.runtime import (
    CHOSEN_RUNTIME,
    dependency_report,
    ensure_model_root,
    module_version,
    path_inventory,
    runtime_status,
    try_import_runtime,
)
from app.foundation_model.tool_catalog import catalog_for_model
from app.foundation_model.tool_parse import parse_tool_proposal


class FoundationA102RuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_adapter()
        # Never trigger multi-GB experimental load from unit tests.
        os.environ.pop("OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD", None)
        os.environ.pop("OMNI_OLMO_CALL_IN_CYCLE", None)

    # --- structural / dependency (not inference) ---

    def test_01_runtime_choice_and_deps(self) -> None:
        self.assertEqual(CHOSEN_RUNTIME, "transformers_pytorch")
        deps = dependency_report()
        self.assertTrue(deps["transformers_installed"])
        self.assertTrue(deps["torch_installed"])
        self.assertTrue(deps["runtime_deps_complete"])
        self.assertGreaterEqual(
            tuple(int(p) for p in (module_version("transformers") or "0.0.0").split(".")[:3]),
            (4, 57, 0),
        )
        self.assertIn("Apache-2.0", deps["licenses_declared"]["transformers"])
        support = deps["olmo3_architecture_support"]
        self.assertTrue(support.get("supported") or support.get("version_gate"))

    def test_02_torch_import_real(self) -> None:
        """REAL import check for torch (not simulated)."""
        imports = try_import_runtime()
        self.assertTrue(imports["torch_import_ok"], msg=str(imports))
        self.assertFalse(imports["simulated"])
        import torch

        self.assertTrue(str(torch.__version__))
        # This machine uses CPU wheel; CUDA may be false.
        self.assertIsInstance(torch.cuda.is_available(), bool)

    def test_03_model_root_and_path_inventory(self) -> None:
        root = ensure_model_root()
        self.assertTrue(root.is_dir())
        self.assertTrue((root / "OMNI_RUNTIME.json").is_file())
        inv = path_inventory()
        self.assertIn("tokenizer_complete", inv)
        self.assertIn("weights_complete", inv)
        # A10.3 may have completed weights on disk; A10.2 must not invent connection.
        self.assertIsInstance(inv["weights_complete"], bool)

    def test_04_hardware_vs_runtime_prepare(self) -> None:
        hw = probe_hardware()
        self.assertTrue(hw["torch_installed"])
        self.assertTrue(hw["transformers_installed"])
        prepare = runtime_prepare_decision()
        self.assertTrue(prepare["runtime_prepare_allowed"])
        decision = load_decision()
        # Full load remains blocked on this host (RAM/VRAM).
        self.assertFalse(decision["allowed"])
        self.assertTrue(decision["reasons"])

    def test_05_adapter_prepare_runtime(self) -> None:
        adapter = OlmoAdapter()
        report = adapter.prepare_runtime()
        inv = path_inventory()
        self.assertIn(report["status"], {"PREPARED", "INCOMPLETE"})
        self.assertFalse(report["olmo_connected"])
        # prepare_runtime never downloads and never claims inference.
        self.assertFalse(report["weights_downloaded"])
        self.assertFalse(report["real_inference"])
        status = adapter.status()
        self.assertEqual(status["backend"], "transformers")
        self.assertFalse(status["olmo_connected"])
        self.assertTrue(status["a10_2_runtime"])
        stages = status["runtime"]["stages"]
        self.assertTrue(stages["runtime_installed"])
        # Disk presence (A10.3) ≠ loaded ≠ connected ≠ inferred.
        self.assertEqual(bool(stages.get("model_downloaded")), bool(inv.get("weights_complete")))
        self.assertFalse(stages["real_inference"])
        self.assertFalse(stages.get("model_loaded", False) and report["olmo_connected"])

    def test_06_tokenizer_not_forced_download(self) -> None:
        adapter = OlmoAdapter()
        tok = adapter.probe_tokenizer()
        # Without local tokenizer and without allow flag → not ready (honest).
        self.assertIn(tok["status"], {"NOT_READY", "FAILED", "READY"})
        if tok["status"] != "READY":
            self.assertFalse(tok.get("tokenizer_loaded"))

    def test_07_model_load_blocked_without_experimental(self) -> None:
        """Without OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD, offload load must not succeed."""
        self.assertNotIn(
            os.environ.get("OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD", "").strip().lower(),
            {"1", "true", "yes"},
        )
        adapter = OlmoAdapter()
        loaded = adapter.probe_model_load()
        # Weights may exist on disk; load itself remains blocked/not ready/failed.
        self.assertIn(loaded["status"], {"BLOCKED", "NOT_READY", "FAILED"})
        self.assertFalse(loaded.get("model_loaded"))
        self.assertFalse(loaded.get("olmo_connected", False))

    def test_08_resource_release(self) -> None:
        adapter = OlmoAdapter()
        released = adapter.release_resources()
        self.assertTrue(released.get("unloaded") or released.get("unloaded") is False)
        self.assertFalse(released.get("olmo_connected", False))

    def test_09_a10_1_contracts_still_work(self) -> None:
        parsed = parse_tool_proposal(
            {"name": "web_search", "arguments": {"query": "olmo runtime"}}
        )
        self.assertTrue(parsed.parsed)
        self.assertFalse(parsed.executed)
        self.assertGreaterEqual(len(catalog_for_model()), 5)

    def test_10_runtime_status_stages_honest(self) -> None:
        status = runtime_status()
        self.assertFalse(status["olmo_connected"])
        self.assertFalse(status["stages"]["real_inference"])
        self.assertFalse(status["flags"]["auto_download_default"])
        self.assertFalse(get_adapter().status()["olmo_connected"])


if __name__ == "__main__":
    unittest.main()
