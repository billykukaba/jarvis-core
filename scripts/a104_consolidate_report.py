"""A10.4 — consolidate existing real-run reports without reloading the model."""
from __future__ import annotations

import json
import os
from pathlib import Path

META = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct" / "omni_meta"
OUT = META / "a104_final_report.json"


def load(name: str) -> dict:
    path = META / name
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"_error": str(exc), "_path": str(path)}


def main() -> int:
    minimal = load("a104_minimal_infer_report.json")
    adapter = load("a104_adapter_validate_report.json")
    crash = load("a104_offload_crash.json")
    audit = load("a104_strategy_audit.json")
    verify = load("weights_verify_all.json")

    gens = list(adapter.get("generations") or [])
    ok_ids = [g.get("id") for g in gens if g.get("status") == "OK" and g.get("models_called")]
    # Session-level connection was true on successful adapter generates.
    any_adapter_connected = any(bool(g.get("olmo_connected")) for g in gens if g.get("status") == "OK")

    report = {
        "phase": "A10.4_CONSOLIDATED",
        "method_retained": "cpu_disk_offload",
        "alternatives": {
            "bf16_full_cpu": "BLOCKED_by_hardware_gate",
            "bnb_4bit_8bit": "BLOCKED_cuda_required_torch_cpu",
            "gguf_q4_llamacpp": "NOT_READY_no_llama_cpp_no_gguf_file",
        },
        "artifacts": {
            "weights_complete": verify.get("weights_complete"),
            "all_sha256_ok": verify.get("all_sha256_ok"),
            "index_ok": verify.get("index_ok"),
            "tokenizer_complete": verify.get("tokenizer_complete"),
        },
        "load_real": {
            "minimal_backend": {
                "model_loaded": minimal.get("model_loaded"),
                "arch": ((minimal.get("load") or {}).get("load_meta") or {}).get("arch")
                or ((minimal.get("generation") or {}).get("arch")),
                "param_count": ((minimal.get("load") or {}).get("load_meta") or {}).get("param_count"),
                "elapsed_sec": (minimal.get("load") or {}).get("elapsed_sec") or minimal.get("load_elapsed_sec"),
                "strategy": ((minimal.get("load") or {}).get("strategy")),
            },
            "adapter": {
                "model_loaded": (adapter.get("load") or {}).get("model_loaded"),
                "elapsed_sec": adapter.get("load_elapsed_sec") or (adapter.get("load") or {}).get("elapsed_sec"),
                "strategy": (adapter.get("load") or {}).get("strategy"),
                "arch": ((adapter.get("load") or {}).get("load_meta") or {}).get("arch"),
                "param_count": ((adapter.get("load") or {}).get("load_meta") or {}).get("param_count"),
            },
        },
        "generations_real": {
            "backend_minimal": {
                "fr": (minimal.get("generation") or {}).get("text"),
                "fr_elapsed_sec": (minimal.get("generation") or {}).get("elapsed_sec"),
                "en": (minimal.get("generation_en") or {}).get("text"),
                "en_elapsed_sec": (minimal.get("generation_en") or {}).get("elapsed_sec"),
                "real_inference": minimal.get("real_inference"),
            },
            "adapter": gens,
            "ok_ids": ok_ids,
            "coverage": {
                "fr_simple": "fr_simple" in ok_ids,
                "en_simple": "en_simple" in ok_ids,
                "fr_explain": "fr_explain" in ok_ids,
                "multi_constraint": "multi_constraint" in ok_ids,
                "multi_turn": "multi_turn" in ok_ids,
            },
        },
        "crash_sampling": crash,
        "strategy_audit_snapshot": {
            "selected": (audit.get("selected") if audit else None),
            "hardware": (audit.get("hardware") if audit else None),
        },
        "olmo_connected": {
            "cold_start_default": False,
            "after_successful_adapter_generate": bool(any_adapter_connected),
            "cycle_integration_validated": False,
            "note": (
                "OlmoAdapter.generate sets olmo_connected=true only after status=OK and models_called. "
                "cycle_integration_validated stays false until A10.5."
            ),
        },
        "remaining_before_a10_5": [
            "Human validation of this A10.4 report",
            "Optional: complete multi_constraint + multi_turn when RAM >= ~3 GiB free",
            "Do not start A10.5 automatically",
        ],
        "simulated": False,
    }
    META.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"wrote": str(OUT), "ok_ids": ok_ids, "adapter_connected_seen": any_adapter_connected}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
