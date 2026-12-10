"""A10.3 artifact tests — real tokenizer checks; weights/load gated honestly."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from app.foundation_model.adapter import OlmoAdapter, reset_adapter
from app.foundation_model.artifacts import (
    OFFICIAL_REVISION,
    official_ref,
    test_tokenizer_roundtrip,
    verify_local_artifacts,
)
from app.foundation_model.hardware import load_decision
from app.foundation_model.inventory import (
    TARGET_MODEL_ID,
    WEIGHT_SHARD_SHA256,
    WEIGHT_SHARDS,
    weight_bytes_total,
)
from app.foundation_model.tool_parse import parse_tool_proposal


class FoundationA103ArtifactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
        os.environ["OMNI_OLMO_LOCAL_PATH"] = str(root)

    def setUp(self) -> None:
        reset_adapter()
        # Unit suite must never trigger experimental multi-GB load.
        os.environ.pop("OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD", None)
        os.environ.pop("OMNI_OLMO_CALL_IN_CYCLE", None)

    def test_01_official_ref(self) -> None:
        ref = official_ref()
        self.assertEqual(ref["model_id"], TARGET_MODEL_ID)
        self.assertEqual(ref["revision"], OFFICIAL_REVISION)
        self.assertEqual(ref["license_card"], "Apache-2.0")
        self.assertEqual(ref["weight_bytes_expected"], weight_bytes_total())
        self.assertEqual(len(ref["weight_shards_expected"]), 3)

    def test_02_verify_detects_incomplete_shards(self) -> None:
        verify = verify_local_artifacts()
        self.assertTrue(verify["tokenizer_complete"])
        if not verify["weights_complete"]:
            bad = [
                name
                for name, info in verify["weights"].items()
                if not info.get("size_ok")
            ]
            self.assertTrue(bad)

    def test_03_real_tokenizer_encode_decode(self) -> None:
        """REAL — skips if tokenizer files absent."""
        verify = verify_local_artifacts()
        if not verify["tokenizer_complete"]:
            self.skipTest("tokenizer artifacts not present yet")
        result = test_tokenizer_roundtrip()
        self.assertEqual(result["status"], "OK")
        self.assertTrue(result.get("real_load") or result.get("roundtrip_ok") or result.get("samples"))
        samples = result.get("samples") or []
        if samples:
            self.assertTrue(all(s.get("roundtrip_ok") for s in samples))

    def test_04_adapter_artifacts_status(self) -> None:
        adapter = OlmoAdapter()
        status = adapter.artifacts_status()
        self.assertEqual(status["official"]["model_id"], TARGET_MODEL_ID)
        self.assertFalse(status["olmo_connected"])
        self.assertIn("verify", status)

    def test_05_download_blocked_without_allow(self) -> None:
        adapter = OlmoAdapter()
        denied = adapter.download_weight_artifacts(allow=False)
        self.assertEqual(denied["status"], "BLOCKED")
        self.assertEqual(denied["reason"], "download_not_authorized")

    def test_06_shard_size_table_matches_inventory(self) -> None:
        total = sum(size for _, size in WEIGHT_SHARDS)
        self.assertEqual(total, 14_596_063_712)
        self.assertGreater(total, 13 * 1024**3)

    def test_07_load_gate_not_bypassed(self) -> None:
        decision = load_decision()
        self.assertIn("allowed", decision)
        self.assertIn("reasons", decision)
        adapter = OlmoAdapter()
        loaded = adapter.probe_model_load()
        self.assertIn(loaded["status"], {"BLOCKED", "NOT_READY", "FAILED", "READY", "NOT_CONNECTED"})
        if loaded["status"] != "READY":
            self.assertFalse(loaded.get("model_loaded"))
        self.assertFalse(loaded.get("olmo_connected", False))

    def test_08_parse_still_no_execute(self) -> None:
        parsed = parse_tool_proposal(
            {"name": "memory_recall_public", "arguments": {"key": "prefs"}}
        )
        self.assertTrue(parsed.parsed)
        self.assertFalse(parsed.executed)

    def test_09_weights_complete_implies_size_ok(self) -> None:
        verify = verify_local_artifacts()
        if verify["weights_complete"]:
            for name, expected in WEIGHT_SHARDS:
                info = verify["weights"][name]
                self.assertTrue(info["size_ok"], msg=name)
                self.assertEqual(info["size"], expected)
            self.assertEqual(verify["weight_bytes_on_disk"], weight_bytes_total())
        else:
            self.assertLess(verify["weight_bytes_on_disk"], weight_bytes_total())

    def test_10_official_sha256_table_present(self) -> None:
        self.assertEqual(len(WEIGHT_SHARD_SHA256), 3)
        for name, _expected in WEIGHT_SHARDS:
            digest = WEIGHT_SHARD_SHA256[name]
            self.assertEqual(len(digest), 64)
            self.assertTrue(all(c in "0123456789abcdef" for c in digest))
        ref = official_ref()
        self.assertTrue(ref["http_range_supported"])
        for shard in ref["weight_shards_expected"]:
            self.assertEqual(shard["sha256"], WEIGHT_SHARD_SHA256[shard["name"]])

    def test_11_partial_never_counts_as_complete(self) -> None:
        verify = verify_local_artifacts()
        for name, info in verify["weights"].items():
            if info.get("incomplete"):
                self.assertFalse(info.get("size_ok"))
        for name, part in (verify.get("weight_partials") or {}).items():
            self.assertFalse(part.get("complete"))
            self.assertEqual(part.get("note"), "partial_not_final")
            if not verify["weights"][name]["size_ok"]:
                self.assertFalse(verify["weights_complete"])


if __name__ == "__main__":
    unittest.main()
