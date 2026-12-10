"""A10.4 — minimal isolated real inference after cpu_disk_offload load.

Writes progress continuously so a native crash still leaves a partial report.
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
os.environ["OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD"] = "1"
os.environ.setdefault("OMNI_OLMO_MAX_CPU_MEM", "2500MiB")

META = Path(os.environ["OMNI_OLMO_LOCAL_PATH"]) / "omni_meta"
REPORT = META / "a104_minimal_infer_report.json"


def save(payload: dict) -> None:
    META.mkdir(parents=True, exist_ok=True)
    payload["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    REPORT.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    print(json.dumps({"checkpoint": payload.get("phase"), "path": str(REPORT)}, ensure_ascii=True), flush=True)


def main() -> int:
    report: dict = {
        "phase": "start",
        "olmo_connected": False,
        "model_loaded": False,
        "real_inference": False,
        "events": [],
    }
    save(report)

    try:
        import torch

        torch.set_num_threads(max(1, min(2, os.cpu_count() or 2)))
        report["torch"] = {"version": torch.__version__, "cuda": torch.cuda.is_available(), "threads": torch.get_num_threads()}
        report["phase"] = "imports_ok"
        save(report)

        from app.foundation_model.backends.transformers_backend import TransformersBackend

        backend = TransformersBackend()
        report["phase"] = "loading"
        save(report)
        t0 = time.time()
        loaded = backend.try_load_model(strategy_id="cpu_disk_offload")
        report["load"] = loaded
        report["load_elapsed_sec"] = round(time.time() - t0, 2)
        report["model_loaded"] = bool(loaded.get("model_loaded"))
        report["phase"] = "loaded" if report["model_loaded"] else "load_failed"
        save(report)
        if not report["model_loaded"]:
            return 1

        # Tiny greedy generation — prefer stability over length.
        assert backend._tokenizer is not None and backend._model is not None
        messages = [{"role": "user", "content": "Dis seulement: OK"}]
        prompt = backend._tokenizer.apply_chat_template(
            messages,
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
        )
        try:
            target = getattr(backend._model, "device", None)
            if target is None:
                target = next(backend._model.parameters()).device
            prompt = {k: (v.to(target) if hasattr(v, "to") else v) for k, v in prompt.items()}
            report["input_device"] = str(target)
        except Exception as exc:
            report["input_device_error"] = str(exc)

        if backend._tokenizer.pad_token_id is None:
            backend._tokenizer.pad_token = backend._tokenizer.eos_token

        report["phase"] = "generating"
        report["events"].append("generate_begin")
        save(report)
        t1 = time.time()
        with torch.inference_mode():
            out = backend._model.generate(
                **prompt,
                max_new_tokens=4,
                do_sample=False,
                pad_token_id=backend._tokenizer.eos_token_id,
            )
        text = backend._tokenizer.decode(
            out[0][prompt["input_ids"].shape[1] :],
            skip_special_tokens=True,
        )
        report["generation"] = {
            "text": text,
            "elapsed_sec": round(time.time() - t1, 2),
            "max_new_tokens": 4,
            "do_sample": False,
            "model_id": "allenai/Olmo-3-7B-Instruct",
            "strategy": "cpu_disk_offload",
            "arch": type(backend._model).__name__,
        }
        report["real_inference"] = True
        report["phase"] = "infer_ok"
        report["events"].append("generate_ok")
        save(report)

        # Second tiny EN prompt
        report["phase"] = "generating_en"
        save(report)
        t2 = time.time()
        messages2 = [{"role": "user", "content": "Reply with one word: hello"}]
        prompt2 = backend._tokenizer.apply_chat_template(
            messages2, add_generation_prompt=True, return_tensors="pt", return_dict=True
        )
        try:
            target = getattr(backend._model, "device", None) or next(backend._model.parameters()).device
            prompt2 = {k: (v.to(target) if hasattr(v, "to") else v) for k, v in prompt2.items()}
        except Exception:
            pass
        with torch.inference_mode():
            out2 = backend._model.generate(
                **prompt2,
                max_new_tokens=4,
                do_sample=False,
                pad_token_id=backend._tokenizer.eos_token_id,
            )
        text2 = backend._tokenizer.decode(
            out2[0][prompt2["input_ids"].shape[1] :],
            skip_special_tokens=True,
        )
        report["generation_en"] = {
            "text": text2,
            "elapsed_sec": round(time.time() - t2, 2),
        }
        report["phase"] = "infer_en_ok"
        save(report)

        backend.unload()
        report["unloaded"] = True
        report["phase"] = "done"
        save(report)
        return 0
    except Exception as exc:
        report["phase"] = "exception"
        report["error"] = str(exc)
        report["traceback"] = traceback.format_exc()
        save(report)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
