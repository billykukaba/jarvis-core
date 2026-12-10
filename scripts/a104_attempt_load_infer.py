"""A10.4 — honest real load + inference attempts. Never fakes success.

Env:
  OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD=1  required for cpu_disk_offload / gguf
  OMNI_OLMO_MAX_CPU_MEM=2GiB           accelerate CPU budget (default 2GiB on low RAM)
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

os.environ.setdefault(
    "OMNI_OLMO_LOCAL_PATH",
    str(Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"),
)
# Conservative default for ≤8 GiB hosts.
os.environ.setdefault("OMNI_OLMO_MAX_CPU_MEM", "2GiB")

from app.foundation_model.adapter import OlmoAdapter, reset_adapter  # noqa: E402
from app.foundation_model.artifacts import verify_local_artifacts  # noqa: E402
from app.foundation_model.hardware import load_decision, probe_hardware  # noqa: E402
from app.foundation_model.load_strategy import audit_all_strategies  # noqa: E402


META = Path(os.environ["OMNI_OLMO_LOCAL_PATH"]) / "omni_meta"
PROMPTS = [
    {"id": "fr_simple", "lang": "fr", "text": "Réponds en une seule phrase courte : quelle est la capitale de la France ?"},
    {"id": "en_simple", "lang": "en", "text": "Answer in one short sentence: what is the capital of France?"},
    {
        "id": "fr_explain",
        "lang": "fr",
        "text": "Explique en deux phrases ce qu'est un modèle de langage.",
    },
    {
        "id": "multi_constraint",
        "lang": "fr",
        "text": "Donne exactement trois fruits, en français, séparés par des virgules, sans autre texte.",
    },
]


def _mem() -> dict:
    try:
        import psutil

        vm = psutil.virtual_memory()
        return {
            "rss": int(psutil.Process(os.getpid()).memory_info().rss),
            "avail": int(vm.available),
            "percent": float(vm.percent),
        }
    except Exception as exc:
        return {"error": str(exc)}


def main() -> int:
    META.mkdir(parents=True, exist_ok=True)
    report: dict = {
        "phase": "A10.4",
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "olmo_connected": False,
        "model_loaded": False,
        "real_inference": False,
        "artifacts": {},
        "hardware": {},
        "strategy_audit": {},
        "attempts": [],
        "generations": [],
        "errors": [],
    }

    verify = verify_local_artifacts()
    report["artifacts"] = {
        "weights_complete": verify.get("weights_complete"),
        "tokenizer_complete": verify.get("tokenizer_complete"),
        "config_present": verify.get("config_present"),
        "weight_bytes_on_disk": verify.get("weight_bytes_on_disk"),
    }
    report["hardware"] = {
        "probe": {
            k: probe_hardware().get(k)
            for k in ("ram_total_gib", "disk_free_gib", "gpu", "torch_installed", "transformers_installed")
        },
        "bf16_gate": load_decision(),
        "mem": _mem(),
    }
    report["strategy_audit"] = audit_all_strategies()
    print(json.dumps({"audit_selected": report["strategy_audit"].get("selected")}, ensure_ascii=True), flush=True)

    if not verify.get("weights_complete") or not verify.get("tokenizer_complete"):
        report["errors"].append("artifacts_incomplete")
        _write(report)
        return 2

    reset_adapter()
    adapter = OlmoAdapter()

    # 1) BF16 — must stay honestly blocked on this host.
    print("[A10.4] attempt bf16_full_cpu", flush=True)
    t0 = time.time()
    bf16 = adapter.backend.try_load_model(strategy_id="bf16_full_cpu")
    report["attempts"].append(
        {
            "strategy": "bf16_full_cpu",
            "result": bf16,
            "elapsed_sec": round(time.time() - t0, 2),
            "mem": _mem(),
        }
    )
    print(json.dumps({"bf16": {"status": bf16.get("status"), "reason": bf16.get("reason")}}, ensure_ascii=True), flush=True)

    # 2) Experimental CPU/disk offload using A10.3 safetensors.
    os.environ["OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD"] = "1"
    reset_adapter()
    adapter = OlmoAdapter()
    print("[A10.4] attempt cpu_disk_offload (experimental)", flush=True)
    t0 = time.time()
    try:
        off = adapter.backend.try_load_model(strategy_id="cpu_disk_offload")
    except Exception as exc:
        off = {
            "status": "FAILED",
            "reason": str(exc),
            "model_loaded": False,
            "traceback": traceback.format_exc(),
        }
    report["attempts"].append(
        {
            "strategy": "cpu_disk_offload",
            "result": {k: v for k, v in off.items() if k != "traceback"},
            "traceback": off.get("traceback"),
            "elapsed_sec": round(time.time() - t0, 2),
            "mem": _mem(),
        }
    )
    print(
        json.dumps(
            {
                "offload": {
                    "status": off.get("status"),
                    "reason": off.get("reason"),
                    "model_loaded": off.get("model_loaded"),
                    "elapsed_sec": report["attempts"][-1]["elapsed_sec"],
                }
            },
            ensure_ascii=True,
        ),
        flush=True,
    )

    if off.get("model_loaded"):
        report["model_loaded"] = True
        report["load_strategy"] = "cpu_disk_offload"
        report["load_meta"] = off.get("load_meta")
        # Real generations through OlmoAdapter (sets olmo_connected only on OK).
        history: list[str] = []
        for prompt in PROMPTS:
            print(f"[A10.4] generate {prompt['id']}", flush=True)
            g0 = time.time()
            out = adapter.generate(
                "a104-probe",
                prompt["text"],
                history=list(history),
                max_new_tokens=48,
            )
            elapsed = round(time.time() - g0, 2)
            entry = {
                "id": prompt["id"],
                "lang": prompt["lang"],
                "prompt": prompt["text"],
                "status": out.get("status"),
                "reason": out.get("reason"),
                "text": (out.get("text") or "")[:500],
                "models_called": out.get("models_called"),
                "olmo_connected": out.get("olmo_connected"),
                "backend": out.get("backend"),
                "model_id": out.get("model_id"),
                "elapsed_sec": elapsed,
                "mem": _mem(),
            }
            report["generations"].append(entry)
            print(json.dumps({k: entry[k] for k in ("id", "status", "elapsed_sec", "text")}, ensure_ascii=True), flush=True)
            if out.get("status") == "OK" and out.get("models_called"):
                report["real_inference"] = True
                history.append(f"user: {prompt['text']}")
                history.append(f"assistant: {out.get('text') or ''}")

        # Multi-turn with history (if we already have one OK turn).
        if history:
            print("[A10.4] generate multi_turn", flush=True)
            g0 = time.time()
            out = adapter.generate(
                "a104-probe",
                "Rappelle en une phrase ce que je t'ai demandé juste avant.",
                history=list(history),
                max_new_tokens=48,
            )
            report["generations"].append(
                {
                    "id": "multi_turn",
                    "lang": "fr",
                    "status": out.get("status"),
                    "text": (out.get("text") or "")[:500],
                    "models_called": out.get("models_called"),
                    "olmo_connected": out.get("olmo_connected"),
                    "elapsed_sec": round(time.time() - g0, 2),
                    "mem": _mem(),
                }
            )

        st = adapter.status()
        report["adapter_status"] = {
            "model_loaded": st.get("model_loaded"),
            "local_inference_validated": st.get("local_inference_validated"),
            "olmo_connected": st.get("olmo_connected"),
            "cycle_integration_validated": st.get("cycle_integration_validated"),
            "backend": st.get("backend"),
        }
        report["olmo_connected"] = bool(st.get("olmo_connected"))
        adapter.release_resources()
        report["unloaded"] = True
    else:
        # 3) GGUF path probe (no download here — report readiness only).
        print("[A10.4] probe gguf strategy readiness (no auto-download)", flush=True)
        reset_adapter()
        from app.foundation_model.backends.llama_cpp_backend import LlamaCppBackend

        gguf = LlamaCppBackend()
        gguf_status = gguf.status()
        report["attempts"].append(
            {
                "strategy": "gguf_q4_llamacpp",
                "result": gguf_status,
                "note": "no_auto_download_of_community_gguf",
                "mem": _mem(),
            }
        )
        if gguf.available():
            loaded = gguf.try_load_model()
            report["attempts"].append({"strategy": "gguf_q4_llamacpp_load", "result": loaded, "mem": _mem()})
            if loaded.get("model_loaded"):
                report["model_loaded"] = True
                report["load_strategy"] = "gguf_q4_llamacpp"
                # Minimal real generation via backend then adapter wiring is separate.
                reply = gguf.generate(
                    [{"role": "user", "content": PROMPTS[0]["text"]}],
                    max_new_tokens=32,
                )
                report["generations"].append(
                    {
                        "id": "gguf_fr_simple",
                        "status": reply.status,
                        "text": (reply.text or "")[:500],
                        "models_called": reply.models_called,
                        "reason": reply.reason,
                        "backend": reply.backend,
                    }
                )
                if reply.status == "OK" and reply.models_called:
                    report["real_inference"] = True
                    # Adapter-level connection uses OlmoAdapter.generate; mark backend success only.
                gguf.unload()

    report["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    report["mem_final"] = _mem()
    path = _write(report)
    print(json.dumps({"wrote": str(path), "model_loaded": report["model_loaded"], "real_inference": report["real_inference"], "olmo_connected": report["olmo_connected"]}, ensure_ascii=True), flush=True)
    return 0 if report["real_inference"] else 1


def _write(report: dict) -> Path:
    path = META / "a104_load_infer_report.json"
    path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return path


if __name__ == "__main__":
    raise SystemExit(main())
