"""A10.4 load-strategy tests — unit/simulated vs optional real."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from app.foundation_model.adapter import OlmoAdapter, get_adapter, reset_adapter
from app.foundation_model.artifacts import verify_local_artifacts
from app.foundation_model.hardware import load_decision
from app.foundation_model.load_strategy import audit_all_strategies, evaluate_strategy, STRATEGIES
from app.foundation_model.tool_parse import parse_tool_proposal


class FoundationA104LoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
        os.environ["OMNI_OLMO_LOCAL_PATH"] = str(root)

    def setUp(self) -> None:
        reset_adapter()
        os.environ.pop("OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD", None)

    def test_01_artifacts_still_complete(self) -> None:
        verify = verify_local_artifacts()
        self.assertTrue(verify.get("tokenizer_complete"))
        # Weights may be complete on the A10.3 machine; assert structure always.
        self.assertIn("weights_complete", verify)
        self.assertIn("weights", verify)

    def test_02_bf16_gate_not_bypassed(self) -> None:
        decision = load_decision()
        self.assertIn("allowed", decision)
        bf16 = next(s for s in STRATEGIES if s.id == "bf16_full_cpu")
        evaluated = evaluate_strategy(bf16)
        # On this constrained host, BF16 must remain blocked.
        if (decision.get("hardware") or {}).get("ram_total_gib", 99) < 16:
            self.assertFalse(evaluated["allowed"])
            self.assertFalse(decision["allowed"])

    def test_03_strategy_audit_lists_all(self) -> None:
        audit = audit_all_strategies()
        ids = {row["strategy"]["id"] for row in audit["strategies"]}
        self.assertEqual(
            ids,
            {"bf16_full_cpu", "cpu_disk_offload", "bnb_8bit", "bnb_4bit", "gguf_q4_llamacpp"},
        )
        self.assertFalse(audit["olmo_connected"])
        self.assertIn("selected", audit)

    def test_04_experimental_flag_required_for_offload(self) -> None:
        off = next(s for s in STRATEGIES if s.id == "cpu_disk_offload")
        denied = evaluate_strategy(off)
        self.assertFalse(denied["allowed"])
        self.assertIn("experimental_flag_required", denied["reasons"])
        os.environ["OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD"] = "1"
        allowed = evaluate_strategy(off)
        # May still have soft RAM warning but should be allowed experimental when accelerate present.
        if not allowed.get("missing_deps"):
            self.assertTrue(allowed["allowed"])
            self.assertTrue(allowed["experimental"])

    def test_05_bnb_blocked_without_cuda(self) -> None:
        for sid in ("bnb_4bit", "bnb_8bit"):
            strat = next(s for s in STRATEGIES if s.id == sid)
            row = evaluate_strategy(strat)
            self.assertFalse(row["allowed"])
            self.assertTrue(
                any("cuda" in r or "missing_deps" in r for r in row["reasons"])
            )

    def test_06_adapter_status_distinguishes_stages(self) -> None:
        status = OlmoAdapter().status()
        self.assertIn("model_loaded", status)
        self.assertIn("local_inference_validated", status)
        self.assertIn("cycle_integration_validated", status)
        self.assertIn("olmo_connected", status)
        self.assertFalse(status["cycle_integration_validated"])
        # Fresh adapter: not connected until real OK generation.
        self.assertFalse(status["olmo_connected"])

    def test_07_a10_1_contracts_preserved(self) -> None:
        parsed = parse_tool_proposal(
            {"name": "memory_recall_public", "arguments": {"key": "prefs"}}
        )
        self.assertTrue(parsed.parsed)
        self.assertFalse(parsed.executed)
        self.assertFalse(get_adapter().status()["olmo_connected"])

    def test_08_probe_bf16_stays_blocked_or_honest(self) -> None:
        adapter = OlmoAdapter()
        if not hasattr(adapter.backend, "try_load_model"):
            self.skipTest("backend has no load API")
        result = adapter.backend.try_load_model(strategy_id="bf16_full_cpu")
        self.assertIn(result.get("status"), {"BLOCKED", "NOT_READY", "FAILED", "READY"})
        if result.get("status") != "READY":
            self.assertFalse(result.get("model_loaded"))
        self.assertFalse(result.get("olmo_connected", False))

    def test_09_real_inference_optional(self) -> None:
        """REAL — only if a prior A10.4 attempt already loaded a model in-process.

        This test does not force a multi-GB load; it checks honesty of generate()
        when the model is not loaded.
        """
        adapter = OlmoAdapter()
        out = adapter.generate("test-user", "Bonjour", max_new_tokens=8)
        self.assertIn(out.get("status"), {"BLOCKED", "NOT_CONNECTED", "FAILED", "OK"})
        if out.get("status") != "OK":
            self.assertFalse(out.get("models_called"))
            self.assertFalse(out.get("olmo_connected"))
        else:
            self.assertTrue(out.get("models_called"))
            self.assertTrue(out.get("local_inference_validated"))

    def test_10_minimal_infer_report_if_present(self) -> None:
        """If a prior real A10.4 run left a report, assert it records non-simulated success."""
        root = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
        report_path = root / "omni_meta" / "a104_minimal_infer_report.json"
        if not report_path.is_file():
            self.skipTest("no a104_minimal_infer_report.json yet")
        import json

        data = json.loads(report_path.read_text(encoding="utf-8"))
        if not data.get("real_inference"):
            self.skipTest("report present but real_inference not true")
        self.assertTrue(data.get("model_loaded"))
        self.assertEqual((data.get("load") or {}).get("strategy"), "cpu_disk_offload")
        self.assertEqual((data.get("generation") or {}).get("arch"), "Olmo3ForCausalLM")
        self.assertTrue(str((data.get("generation") or {}).get("text") or "").strip())
        # Connection to cycle remains a separate stage.
        self.assertFalse(data.get("olmo_connected"))


if __name__ == "__main__":
    unittest.main()
