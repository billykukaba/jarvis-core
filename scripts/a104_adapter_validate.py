"""A10.4 — validate OlmoAdapter real generate + olmo_connected criteria."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault(
    "OMNI_OLMO_LOCAL_PATH",
    str(Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"),
)
os.environ["OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD"] = "1"
os.environ.setdefault("OMNI_OLMO_MAX_CPU_MEM", "2500MiB")

from app.foundation_model.adapter import OlmoAdapter, reset_adapter  # noqa: E402

META = Path(os.environ["OMNI_OLMO_LOCAL_PATH"]) / "omni_meta"
REPORT = META / "a104_adapter_validate_report.json"


def save(data: dict) -> None:
    META.mkdir(parents=True, exist_ok=True)
    data["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    REPORT.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"phase": data.get("phase"), "olmo_connected": data.get("olmo_connected")}, ensure_ascii=True), flush=True)


def main() -> int:
    report: dict = {
        "phase": "start",
        "olmo_connected": False,
        "local_inference_validated": False,
        "cycle_integration_validated": False,
        "generations": [],
    }
    save(report)
    reset_adapter()
    adapter = OlmoAdapter()

    # Force strategy selection path: probe load first.
    report["phase"] = "load"
    save(report)
    t0 = time.time()
    loaded = adapter.backend.try_load_model(strategy_id="cpu_disk_offload")
    report["load"] = loaded
    report["load_elapsed_sec"] = round(time.time() - t0, 2)
    if not loaded.get("model_loaded"):
        report["phase"] = "load_failed"
        save(report)
        return 1

    prompts = [
        ("fr_simple", "Réponds en un mot : Paris est la capitale de quel pays ?"),
        ("en_simple", "Reply with one word: what color is the sky on a clear day?"),
        ("fr_explain", "Explique en une phrase courte ce qu'est FUNET sans inventer."),
    ]
    history: list[str] = []
    for pid, text in prompts:
        report["phase"] = f"gen_{pid}"
        save(report)
        t1 = time.time()
        out = adapter.generate(
            "a104-adapter",
            text,
            history=list(history),
            max_new_tokens=12,
        )
        entry = {
            "id": pid,
            "prompt": text,
            "status": out.get("status"),
            "text": (out.get("text") or "")[:300],
            "reason": out.get("reason"),
            "models_called": out.get("models_called"),
            "olmo_connected": out.get("olmo_connected"),
            "backend": out.get("backend"),
            "model_id": out.get("model_id"),
            "elapsed_sec": round(time.time() - t1, 2),
        }
        report["generations"].append(entry)
        print(json.dumps(entry, ensure_ascii=True), flush=True)
        if out.get("status") == "OK" and out.get("text"):
            history.append(f"user: {text}")
            history.append(f"assistant: {out.get('text')}")

    # Multi-turn recall
    report["phase"] = "gen_multi_turn"
    save(report)
    t2 = time.time()
    out = adapter.generate(
        "a104-adapter",
        "En un mot, quel sujet ai-je mentionné juste avant ?",
        history=list(history),
        max_new_tokens=8,
    )
    report["generations"].append(
        {
            "id": "multi_turn",
            "status": out.get("status"),
            "text": (out.get("text") or "")[:300],
            "models_called": out.get("models_called"),
            "olmo_connected": out.get("olmo_connected"),
            "elapsed_sec": round(time.time() - t2, 2),
        }
    )
    print(json.dumps(report["generations"][-1], ensure_ascii=True), flush=True)

    st = adapter.status()
    report["adapter_status"] = {
        "model_loaded": st.get("model_loaded"),
        "local_inference_validated": st.get("local_inference_validated"),
        "olmo_connected": st.get("olmo_connected"),
        "cycle_integration_validated": st.get("cycle_integration_validated"),
        "backend": st.get("backend"),
    }
    report["olmo_connected"] = bool(st.get("olmo_connected"))
    report["local_inference_validated"] = bool(st.get("local_inference_validated"))
    report["cycle_integration_validated"] = bool(st.get("cycle_integration_validated"))
    adapter.release_resources()
    report["unloaded"] = True
    report["phase"] = "done"
    save(report)
    return 0 if report["olmo_connected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
