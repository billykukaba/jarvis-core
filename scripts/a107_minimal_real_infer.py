"""A10.7 — isolated subprocess: compact real OLMo generate (+ optional cycle).

Survives native 0xC0000005 without killing the parent. Never invents success.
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
os.environ["OMNI_OLMO_COMPACT_CONTEXT"] = "1"
os.environ["OMNI_OLMO_GREEDY"] = "1"
os.environ["OMNI_OLMO_MAX_NEW_TOKENS"] = "12"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "2"
os.environ.setdefault(
    "OMNI_OLMO_LOCAL_PATH",
    str(Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"),
)

META = Path(os.environ["OMNI_OLMO_LOCAL_PATH"]) / "omni_meta"


def main() -> int:
    META.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "phase": "A10.7_MINIMAL_REAL",
        "simulated": False,
        "crash": False,
        "adapter_generate_ok": False,
        "cycle_collaborate_ok": False,
        "tool_emitted": False,
        "olmo_connected": False,
    }
    try:
        from app.foundation_model.adapter import get_adapter, reset_adapter
        from app.foundation_model.collaboration import collaborate, reset_collaboration_orchestrator

        reset_adapter()
        reset_collaboration_orchestrator()
        adapter = get_adapter()

        t0 = time.time()
        gen = adapter.generate(
            "u_a107",
            "Reply with one word only: France",
            history=[],
            max_new_tokens=8,
        )
        report["adapter_generate"] = {
            "status": gen.get("status"),
            "text": str(gen.get("text") or "")[:300],
            "models_called": bool(gen.get("models_called")),
            "olmo_connected": bool(gen.get("olmo_connected")),
            "reason": str(gen.get("reason") or "")[:300],
            "elapsed_sec": round(time.time() - t0, 2),
            "compact": (gen.get("controlled_context") or {}).get("status"),
        }
        report["adapter_generate_ok"] = gen.get("status") == "OK" and bool(gen.get("models_called"))
        report["olmo_connected"] = bool(gen.get("olmo_connected"))

        t1 = time.time()
        # Tool-oriented compact cycle call
        os.environ["OMNI_OLMO_CALL_IN_CYCLE"] = "1"
        out = collaborate(
            "u_a107",
            'Emit exactly: TOOL_CALL: {"name":"run_engine","arguments":{"engine_id":"intent","text":"hi"}}',
            call_olmo=True,
            reinterpret_with_olmo=False,
            max_rounds=1,
            max_new_tokens=24,
        )
        collab = out.get("collaboration") or {}
        report["cycle_collaborate"] = {
            "status": out.get("status"),
            "models_called": bool(out.get("models_called")),
            "olmo_connected": bool(out.get("olmo_connected")),
            "cycle_integration_validated": bool(out.get("cycle_integration_validated")),
            "tool_requests_emitted_by_model": int(collab.get("tool_requests_emitted_by_model") or 0),
            "tools_executed": (collab.get("metrics") or {}).get("tools_executed"),
            "text": str(out.get("text") or "")[:400],
            "mode": collab.get("mode"),
            "elapsed_sec": round(time.time() - t1, 2),
        }
        report["cycle_collaborate_ok"] = bool(out.get("models_called"))
        report["tool_emitted"] = int(collab.get("tool_requests_emitted_by_model") or 0) > 0
        if out.get("olmo_connected"):
            report["olmo_connected"] = True
        try:
            adapter.release_resources()
        except Exception:
            pass
    except Exception as exc:  # noqa: BLE001
        report["error"] = f"{type(exc).__name__}:{exc}"
        report["traceback"] = traceback.format_exc()[-2500:]

    path = META / "a107_minimal_real_infer.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False), flush=True)
    print("WROTE", path, flush=True)
    return 0 if report.get("adapter_generate_ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
