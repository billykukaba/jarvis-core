"""A10.4 — isolated subprocess: load via disk offload + tiny generate.

Runs in its own process so an access violation cannot kill the parent agent.
Writes JSON report; never invents success.
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ["OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD"] = "1"
os.environ["OMNI_OLMO_LOCAL_PATH"] = str(
    Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
)
os.environ.setdefault("OMNI_OLMO_MAX_CPU_MEM", "4GiB")
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "2"

META = Path(os.environ["OMNI_OLMO_LOCAL_PATH"]) / "omni_meta"


def main() -> int:
    META.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "strategy": "cpu_disk_offload",
        "olmo_connected": False,
        "model_loaded": False,
        "inference_ok": False,
        "crash": False,
    }
    try:
        from app.foundation_model.backends.transformers_backend import TransformersBackend

        backend = TransformersBackend()
        load = backend.try_load_model(strategy_id="cpu_disk_offload")
        report["load"] = load
        report["model_loaded"] = bool(load.get("model_loaded"))
        if not load.get("model_loaded"):
            (META / "a104_safe_offload_infer.json").write_text(
                json.dumps(report, indent=2, default=str), encoding="utf-8"
            )
            print(json.dumps(report, indent=2, default=str), flush=True)
            return 1

        # Tiny generation only — prove real OLMo text without large decode.
        started = time.time()
        reply = backend.generate(
            [{"role": "user", "content": "Say hi in 3 words."}],
            max_new_tokens=8,
        )
        report["inference"] = reply.as_dict() if hasattr(reply, "as_dict") else dict(reply)
        report["inference_wall_sec"] = round(time.time() - started, 2)
        report["inference_ok"] = reply.status == "OK" and bool(reply.models_called)
        report["text"] = reply.text
        backend.unload()
    except Exception as exc:
        report["error"] = str(exc)
        report["traceback"] = traceback.format_exc()
    (META / "a104_safe_offload_infer.json").write_text(
        json.dumps(report, indent=2, default=str), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, default=str), flush=True)
    return 0 if report.get("inference_ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
