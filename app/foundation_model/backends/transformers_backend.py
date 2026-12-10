"""Hugging Face Transformers backend for OLMo 3.

Stages (honest flags):
- runtime deps present
- local tokenizer/config/weights present
- model loaded in memory
- real inference called

Never auto-downloads full weights. Tokenizer download only if
OMNI_OLMO_ALLOW_TOKENIZER_DOWNLOAD=1. Weight download only if
OMNI_OLMO_ALLOW_WEIGHT_DOWNLOAD=1 (A10.3 territory — not default).
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from app.foundation_model.contracts import FoundationReply
from app.foundation_model.hardware import load_decision
from app.foundation_model.inventory import TARGET_MODEL_ID
from app.foundation_model.load_strategy import (
    audit_all_strategies,
    evaluate_strategy,
    offload_dir,
    select_strategy,
)
from app.foundation_model.load_strategy import STRATEGIES
from app.foundation_model.runtime import (
    INFERENCE_DEFAULTS,
    path_inventory,
    resolve_local_path,
    runtime_status,
)


class TransformersBackend:
    name = "transformers"

    def __init__(self) -> None:
        self._model = None
        self._tokenizer = None
        self._load_error = ""
        self._last_inference_ok = False
        self._resource_notes: list[str] = []
        self._load_meta: dict[str, Any] = {}
        self._strategy_id: str = ""

    def available(self) -> bool:
        path = self.local_path()
        return bool(path and path.is_dir() and _has_module("transformers") and _has_module("torch"))

    def local_path(self) -> Path | None:
        return resolve_local_path()

    def status(self) -> dict[str, Any]:
        decision = load_decision()
        path = self.local_path()
        inv = path_inventory(path)
        rs = runtime_status(
            model_loaded=self._model is not None,
            real_inference=self._last_inference_ok,
        )
        return {
            "backend": self.name,
            "available": self.available(),
            "local_path": str(path) if path else "",
            "weights_present": bool(inv.get("weights_complete")),
            "tokenizer_complete": bool(inv.get("tokenizer_complete")),
            "config_present": bool(inv.get("config_present")),
            "load_allowed": bool(decision["allowed"]),
            "load_reasons": list(decision["reasons"]),
            "model_loaded": self._model is not None,
            "tokenizer_loaded": self._tokenizer is not None,
            "load_error": self._load_error,
            "model_id": TARGET_MODEL_ID,
            "olmo_connected": False,
            "models_called": bool(self._last_inference_ok),
            "real_inference": bool(self._last_inference_ok),
            "azure_used": False,
            "auto_download": False,
            "inference_defaults": dict(INFERENCE_DEFAULTS),
            "resource_notes": list(self._resource_notes),
            "runtime": rs,
            "strategy_id": self._strategy_id,
            "load_meta": dict(self._load_meta),
            "strategy_audit": audit_all_strategies(),
        }

    def unload(self) -> dict[str, Any]:
        self._model = None
        self._tokenizer = None
        self._last_inference_ok = False
        self._load_error = ""
        self._resource_notes.append("unloaded")
        try:
            import gc

            gc.collect()
            if _has_module("torch"):
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
        except Exception as exc:
            self._resource_notes.append(f"unload_gc_error:{exc}")
        return {"unloaded": True, "model_loaded": False, "olmo_connected": False}

    def ensure_tokenizer(self) -> dict[str, Any]:
        """Load tokenizer from local path only (or explicit opt-in download)."""
        allow_dl = os.environ.get("OMNI_OLMO_ALLOW_TOKENIZER_DOWNLOAD", "").strip().lower() in {
            "1",
            "true",
            "yes",
        }
        path = self.local_path()
        inv = path_inventory(path)
        if self._tokenizer is not None:
            return {
                "status": "READY",
                "tokenizer_loaded": True,
                "source": "memory",
                "downloaded": False,
            }
        if not _has_module("transformers"):
            return {"status": "FAILED", "reason": "transformers_missing", "tokenizer_loaded": False}
        try:
            from transformers import AutoTokenizer
        except Exception as exc:
            self._load_error = str(exc)
            return {"status": "FAILED", "reason": f"transformers_import:{exc}", "tokenizer_loaded": False}

        source = ""
        try:
            if path and inv.get("tokenizer_complete"):
                self._tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True)
                source = "local_path"
            elif allow_dl:
                # Tokenizer-only download (~few MB), never full weights here.
                self._tokenizer = AutoTokenizer.from_pretrained(TARGET_MODEL_ID)
                source = "hub_tokenizer_only"
            else:
                return {
                    "status": "NOT_READY",
                    "reason": "tokenizer_not_local_and_download_not_authorized",
                    "tokenizer_loaded": False,
                    "hint": "Set OMNI_OLMO_LOCAL_PATH or OMNI_OLMO_ALLOW_TOKENIZER_DOWNLOAD=1",
                }
        except Exception as exc:
            self._load_error = str(exc)
            return {"status": "FAILED", "reason": str(exc), "tokenizer_loaded": False}

        return {
            "status": "READY",
            "tokenizer_loaded": True,
            "source": source,
            "downloaded": source == "hub_tokenizer_only",
            "simulated": False,
        }

    def try_load_model(self, *, strategy_id: str | None = None) -> dict[str, Any]:
        """Attempt local weight load via a selected strategy. Never invents success."""
        if not _has_module("torch") or not _has_module("transformers"):
            return {
                "status": "FAILED",
                "reason": "runtime_deps_missing",
                "model_loaded": False,
                "simulated": False,
            }
        path = self.local_path()
        inv = path_inventory(path)
        if not path or not inv.get("weights_complete"):
            return {
                "status": "NOT_READY",
                "reason": "local_weights_missing",
                "model_loaded": False,
                "simulated": False,
                "path": str(path) if path else "",
            }
        selected = select_strategy()
        sid = strategy_id or selected.get("id") or "bf16_full_cpu"
        if self._model is not None:
            # Do not claim a different strategy succeeded just because something is loaded.
            if self._strategy_id and self._strategy_id != sid:
                return {
                    "status": "READY",
                    "model_loaded": True,
                    "simulated": False,
                    "strategy": self._strategy_id,
                    "requested_strategy": sid,
                    "note": "already_loaded_with_different_strategy",
                    "load_meta": dict(self._load_meta),
                }
            return {
                "status": "READY",
                "model_loaded": True,
                "simulated": False,
                "strategy": self._strategy_id or sid,
                "load_meta": dict(self._load_meta),
            }
        strat = next((s for s in STRATEGIES if s.id == sid), None)
        if strat is None:
            return {
                "status": "FAILED",
                "reason": f"unknown_strategy:{sid}",
                "model_loaded": False,
                "simulated": False,
            }
        decision = evaluate_strategy(strat)

        # Full-precision path still respects the classic BF16 hardware gate.
        if sid == "bf16_full_cpu":
            classic = load_decision()
            if not classic["allowed"]:
                return {
                    "status": "BLOCKED",
                    "reason": ";".join(classic["reasons"]) or "hardware_blocked",
                    "model_loaded": False,
                    "strategy": sid,
                    "simulated": False,
                    "olmo_connected": False,
                    "strategy_decision": decision,
                }

        if not decision.get("allowed"):
            return {
                "status": "BLOCKED",
                "reason": ";".join(decision.get("reasons") or []) or "strategy_blocked",
                "model_loaded": False,
                "strategy": sid,
                "simulated": False,
                "olmo_connected": False,
                "strategy_decision": decision,
            }

        if sid in {"bnb_4bit", "bnb_8bit"}:
            return {
                "status": "BLOCKED",
                "reason": "bitsandbytes_cuda_path_not_available_on_this_host",
                "model_loaded": False,
                "strategy": sid,
                "simulated": False,
                "strategy_decision": decision,
            }
        if sid == "gguf_q4_llamacpp":
            return {
                "status": "FAILED",
                "reason": "gguf_strategy_belongs_to_llama_cpp_backend",
                "model_loaded": False,
                "strategy": sid,
                "simulated": False,
            }

        tok = self.ensure_tokenizer()
        if not tok.get("tokenizer_loaded"):
            return {
                "status": "FAILED",
                "reason": f"tokenizer:{tok.get('reason')}",
                "model_loaded": False,
                "simulated": False,
            }

        started = time.time()
        mem_before = _rss_bytes()
        try:
            import torch
            from transformers import AutoModelForCausalLM

            dtype = torch.float16 if hasattr(torch, "float16") else torch.float32
            kwargs: dict[str, Any] = {
                "local_files_only": True,
                "low_cpu_mem_usage": True,
            }
            # transformers>=4.57 prefers `dtype`; keep torch_dtype as fallback key removed.
            kwargs["dtype"] = dtype
            if sid == "cpu_disk_offload":
                if not _has_module("accelerate"):
                    return {
                        "status": "FAILED",
                        "reason": "accelerate_missing",
                        "model_loaded": False,
                        "strategy": sid,
                        "simulated": False,
                    }
                kwargs.update(
                    {
                        "device_map": "auto",
                        "max_memory": {"cpu": os.environ.get("OMNI_OLMO_MAX_CPU_MEM", "4GiB")},
                        "offload_folder": offload_dir(),
                    }
                )
            self._model = AutoModelForCausalLM.from_pretrained(str(path), **kwargs)
            self._model.eval()
            elapsed = round(time.time() - started, 2)
            mem_after = _rss_bytes()
            self._strategy_id = sid
            param_count = None
            try:
                if hasattr(self._model, "num_parameters"):
                    param_count = int(self._model.num_parameters())
            except Exception:
                param_count = None
            self._load_meta = {
                "strategy": sid,
                "dtype": str(dtype),
                "elapsed_sec": elapsed,
                "rss_before": mem_before,
                "rss_after": mem_after,
                "experimental": bool(decision.get("experimental")),
                "arch": type(self._model).__name__,
                "param_count": param_count,
            }
            self._resource_notes.append(f"loaded_strategy={sid}_dtype={dtype}_sec={elapsed}")
            return {
                "status": "READY",
                "model_loaded": True,
                "simulated": False,
                "strategy": sid,
                "dtype": str(dtype),
                "elapsed_sec": elapsed,
                "experimental": bool(decision.get("experimental")),
                "load_meta": dict(self._load_meta),
                "olmo_connected": False,
            }
        except Exception as exc:
            self._model = None
            self._load_error = str(exc)
            self._resource_notes.append(f"load_failed:{exc}")
            return {
                "status": "FAILED",
                "reason": str(exc),
                "model_loaded": False,
                "strategy": sid,
                "simulated": False,
                "elapsed_sec": round(time.time() - started, 2),
                "rss_before": mem_before,
                "rss_after": _rss_bytes(),
                "olmo_connected": False,
            }

    def generate(
        self,
        messages: list[dict[str, str]],
        *,
        max_new_tokens: int = 128,
        tools: list[dict[str, Any]] | None = None,
    ) -> FoundationReply:
        del tools
        if not _has_module("torch") or not _has_module("transformers"):
            return FoundationReply(
                status="NOT_CONNECTED",
                reason="runtime_deps_missing",
                model_id=TARGET_MODEL_ID,
                backend=self.name,
            )
        if not self.available():
            return FoundationReply(
                status="NOT_CONNECTED",
                reason="local_weights_or_runtime_missing",
                model_id=TARGET_MODEL_ID,
                backend=self.name,
            )
        loaded = self.try_load_model()
        if not loaded.get("model_loaded"):
            status = "BLOCKED" if loaded.get("status") == "BLOCKED" else "NOT_CONNECTED"
            return FoundationReply(
                status=status,
                reason=str(loaded.get("reason") or "model_not_loaded"),
                model_id=TARGET_MODEL_ID,
                backend=self.name,
                models_called=False,
                olmo_connected=False,
            )

        cap = int(INFERENCE_DEFAULTS["max_new_tokens_cap"])
        tokens = max(1, min(int(max_new_tokens), cap))
        # A10.4: sampling on cpu_disk_offload crashed (0xC0000005). Default greedy; opt-in sample.
        force_sample = os.environ.get("OMNI_OLMO_DO_SAMPLE", "").strip().lower() in {
            "1",
            "true",
            "yes",
        }
        use_greedy = not force_sample
        started = time.time()
        try:
            import torch

            assert self._tokenizer is not None and self._model is not None
            prompt = self._tokenizer.apply_chat_template(
                messages,
                add_generation_prompt=True,
                return_tensors="pt",
                return_dict=True,
            )
            # Offloaded models may place tensors on meta/cpu; leave device mapping to accelerate.
            # Neutralize model generation_config sample knobs that trigger warnings/crashes with greedy.
            try:
                from transformers import GenerationConfig

                if use_greedy:
                    gen_cfg = GenerationConfig(
                        do_sample=False,
                        max_new_tokens=tokens,
                        pad_token_id=getattr(self._tokenizer, "pad_token_id", None)
                        or getattr(self._tokenizer, "eos_token_id", None),
                        eos_token_id=getattr(self._tokenizer, "eos_token_id", None),
                    )
                else:
                    gen_cfg = GenerationConfig(
                        do_sample=True,
                        temperature=float(INFERENCE_DEFAULTS["temperature"]),
                        top_p=float(INFERENCE_DEFAULTS["top_p"]),
                        max_new_tokens=tokens,
                        pad_token_id=getattr(self._tokenizer, "pad_token_id", None)
                        or getattr(self._tokenizer, "eos_token_id", None),
                        eos_token_id=getattr(self._tokenizer, "eos_token_id", None),
                    )
            except Exception:
                gen_cfg = None
            gen_kwargs: dict[str, Any] = {"max_new_tokens": tokens, "do_sample": not use_greedy}
            if gen_cfg is not None:
                gen_kwargs["generation_config"] = gen_cfg
            elif not use_greedy:
                gen_kwargs["temperature"] = float(INFERENCE_DEFAULTS["temperature"])
                gen_kwargs["top_p"] = float(INFERENCE_DEFAULTS["top_p"])
            with torch.inference_mode():
                out = self._model.generate(**prompt, **gen_kwargs)
            start = prompt["input_ids"].shape[1]
            text = self._tokenizer.decode(out[0][start:], skip_special_tokens=True)
            self._last_inference_ok = True
            elapsed = round(time.time() - started, 2)
            mode = "greedy" if use_greedy else "sample"
            self._resource_notes.append(
                f"infer_ok strategy={self._strategy_id} mode={mode} elapsed_sec={elapsed} tokens<={tokens}"
            )
            return FoundationReply(
                status="OK",
                reason=(
                    f"real_inference_strategy={self._strategy_id or 'unknown'}"
                    f"_mode={mode}_elapsed_sec={elapsed}"
                ),
                text=text,
                model_id=TARGET_MODEL_ID,
                backend=self.name,
                models_called=True,
                olmo_connected=False,
            )
        except Exception as exc:
            self._last_inference_ok = False
            self._load_error = str(exc)
            return FoundationReply(
                status="FAILED",
                reason=f"inference_error:{exc}",
                model_id=TARGET_MODEL_ID,
                backend=self.name,
                models_called=False,
                olmo_connected=False,
            )


def _rss_bytes() -> int | None:
    try:
        import os as _os

        import psutil

        return int(psutil.Process(_os.getpid()).memory_info().rss)
    except Exception:
        return None


def _has_module(name: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(name) is not None

