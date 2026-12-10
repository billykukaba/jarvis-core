"""A10.4 — finish remaining adapter prompts + finalize olmo_connected report.

Reuses proven cpu_disk_offload path. Short greedy generations for stability.
"""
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
PREV = META / "a104_adapter_validate_report.json"
OUT = META / "a104_adapter_final_report.json"


def save(data: dict) -> None:
    META.mkdir(parents=True, exist_ok=True)
    data["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    OUT.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    # Also refresh the validate report path for continuity.
    PREV.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    print(
        json.dumps(
            {
                "phase": data.get("phase"),
                "olmo_connected": data.get("olmo_connected"),
                "n_gens": len(data.get("generations") or []),
            },
            ensure_ascii=True,
        ),
        flush=True,
    )


def main() -> int:
    prior: dict = {}
    if PREV.is_file():
        prior = json.loads(PREV.read_text(encoding="utf-8"))

    report: dict = {
        "phase": "start",
        "olmo_connected": False,
        "local_inference_validated": False,
        "cycle_integration_validated": False,
        "generations": list(prior.get("generations") or []),
        "prior_load": prior.get("load"),
        "notes": [
            "Continuing from interrupted adapter validate; keeping prior OK generations.",
            "Remaining: multi_constraint + multi_turn if missing.",
        ],
    }
    save(report)

    reset_adapter()
    adapter = OlmoAdapter()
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

    have = {g.get("id") for g in report["generations"]}
    history: list[str] = []
    for g in report["generations"]:
        if g.get("status") == "OK" and g.get("text"):
            history.append(f"user: {g.get('prompt') or g.get('id')}")
            history.append(f"assistant: {g.get('text')}")

    pending = []
    if "multi_constraint" not in have:
        pending.append(
            (
                "multi_constraint",
                "Donne exactement trois fruits, en français, séparés par des virgules, sans autre texte.",
                16,
            )
        )
    if "multi_turn" not in have:
        pending.append(
            (
                "multi_turn",
                "En un seul mot, quel pays ai-je mentionné plus tôt ?",
                8,
            )
        )

    for pid, text, tokens in pending:
        report["phase"] = f"gen_{pid}"
        save(report)
        t1 = time.time()
        out = adapter.generate(
            "a104-adapter",
            text,
            history=list(history),
            max_new_tokens=tokens,
        )
        entry = {
            "id": pid,
            "prompt": text,
            "status": out.get("status"),
            "text": (out.get("text") or "")[:400],
            "reason": out.get("reason"),
            "models_called": out.get("models_called"),
            "olmo_connected": out.get("olmo_connected"),
            "backend": out.get("backend"),
            "model_id": out.get("model_id"),
            "elapsed_sec": round(time.time() - t1, 2),
            "max_new_tokens": tokens,
        }
        report["generations"].append(entry)
        print(json.dumps(entry, ensure_ascii=True), flush=True)
        if out.get("status") == "OK" and out.get("text"):
            history.append(f"user: {text}")
            history.append(f"assistant: {out.get('text')}")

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
    report["cycle_integration_validated"] = False  # A10.5 only
    ok_ids = [g.get("id") for g in report["generations"] if g.get("status") == "OK" and g.get("models_called")]
    report["ok_generation_ids"] = ok_ids
    report["required_coverage"] = {
        "fr_simple": "fr_simple" in ok_ids,
        "en_simple": "en_simple" in ok_ids,
        "fr_explain": "fr_explain" in ok_ids,
        "multi_constraint": "multi_constraint" in ok_ids,
        "multi_turn": "multi_turn" in ok_ids,
    }
    adapter.release_resources()
    report["unloaded"] = True
    report["phase"] = "done"
    save(report)
    return 0 if report["olmo_connected"] and report["required_coverage"]["fr_simple"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
