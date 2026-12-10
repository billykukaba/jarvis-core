"""Optional llama.cpp GGUF backend for constrained hosts (A10.4).

Uses a community GGUF derived from allenai/Olmo-3-7B-Instruct — separate from
A10.3 safetensors. Never deletes safetensors. Never claims success without
real llama_cpp generation.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from app.foundation_model.contracts import FoundationReply
from app.foundation_model.inventory import TARGET_MODEL_ID
from app.foundation_model.load_strategy import evaluate_strategy
from app.foundation_model.load_strategy import STRATEGIES
from app.foundation_model.runtime import INFERENCE_DEFAULTS


def default_gguf_path() -> Path:
    override = os.environ.get("OMNI_OLMO_GGUF_PATH", "").strip()
    if override:
        return Path(override)
    root = Path(os.environ.get("LOCALAPPDATA") or ".") / "omni-olmo" / "gguf"
    return root / "Olmo-3-7B-Instruct-Q4_K_M.gguf"


class LlamaCppBackend:
    name = "llama_cpp_gguf"

    def __init__(self) -> None:
        self._llm = None
        self._load_error = ""
        self._last_inference_ok = False
        self._load_meta: dict[str, Any] = {}
        self._resource_notes: list[str] = []

    def available(self) -> bool:
        return _has_module("llama_cpp") and default_gguf_path().is_file()

    def status(self) -> dict[str, Any]:
        strat = next(s for s in STRATEGIES if s.id == "gguf_q4_llamacpp")
        decision = evaluate_strategy(strat)
        path = default_gguf_path()
        return {
            "backend": self.name,
            "available": self.available(),
            "gguf_path": str(path),
            "gguf_present": path.is_file(),
            "gguf_size": path.stat().st_size if path.is_file() else 0,
            "load_allowed": bool(decision.get("allowed")),
            "load_reasons": list(decision.get("reasons") or []),
            "model_loaded": self._llm is not None,
            "tokenizer_loaded": self._llm is not None,
            "load_error": self._load_error,
            "model_id": TARGET_MODEL_ID,
            "quant_source": "community_gguf_not_official_ai2_package",
            "olmo_connected": False,
            "models_called": bool(self._last_inference_ok),
            "real_inference": bool(self._last_inference_ok),
            "azure_used": False,
            "load_meta": dict(self._load_meta),
            "resource_notes": list(self._resource_notes),
        }

    def unload(self) -> dict[str, Any]:
        self._llm = None
        self._last_inference_ok = False
        self._load_error = ""
        self._resource_notes.append("unloaded")
        try:
            import gc

            gc.collect()
        except Exception as exc:
            self._resource_notes.append(f"unload_gc_error:{exc}")
        return {"unloaded": True, "model_loaded": False, "olmo_connected": False}

    def ensure_tokenizer(self) -> dict[str, Any]:
        # llama.cpp bundles tokenizer with the GGUF; no separate tokenizer object.
        if self._llm is not None:
            return {"status": "READY", "tokenizer_loaded": True, "source": "gguf_embedded"}
        return {
            "status": "NOT_READY",
            "reason": "gguf_model_not_loaded",
            "tokenizer_loaded": False,
        }

    def try_load_model(self) -> dict[str, Any]:
        strat = next(s for s in STRATEGIES if s.id == "gguf_q4_llamacpp")
        decision = evaluate_strategy(strat)
        if not decision.get("allowed"):
            return {
                "status": "BLOCKED",
                "reason": ";".join(decision.get("reasons") or []) or "strategy_blocked",
                "model_loaded": False,
                "strategy": "gguf_q4_llamacpp",
                "simulated": False,
                "olmo_connected": False,
            }
        if not _has_module("llama_cpp"):
            return {
                "status": "FAILED",
                "reason": "llama_cpp_missing",
                "model_loaded": False,
                "simulated": False,
            }
        path = default_gguf_path()
        if not path.is_file():
            return {
                "status": "NOT_READY",
                "reason": "gguf_file_missing",
                "path": str(path),
                "model_loaded": False,
                "simulated": False,
                "hint": "Place Q4_K_M GGUF at OMNI_OLMO_GGUF_PATH or default omni-olmo/gguf/",
            }
        if self._llm is not None:
            return {
                "status": "READY",
                "model_loaded": True,
                "strategy": "gguf_q4_llamacpp",
                "simulated": False,
                "load_meta": dict(self._load_meta),
            }

        started = time.time()
        mem_before = _rss_bytes()
        try:
            from llama_cpp import Llama

            n_ctx = int(os.environ.get("OMNI_OLMO_GGUF_N_CTX", "1024"))
            n_threads = int(os.environ.get("OMNI_OLMO_GGUF_N_THREADS", "4"))
            self._llm = Llama(
                model_path=str(path),
                n_ctx=n_ctx,
                n_threads=n_threads,
                verbose=False,
            )
            elapsed = round(time.time() - started, 2)
            mem_after = _rss_bytes()
            self._load_meta = {
                "strategy": "gguf_q4_llamacpp",
                "path": str(path),
                "size_bytes": path.stat().st_size,
                "elapsed_sec": elapsed,
                "rss_before": mem_before,
                "rss_after": mem_after,
                "n_ctx": n_ctx,
                "n_threads": n_threads,
                "experimental": True,
            }
            self._resource_notes.append(f"loaded_gguf_in_{elapsed}s")
            return {
                "status": "READY",
                "model_loaded": True,
                "strategy": "gguf_q4_llamacpp",
                "simulated": False,
                "experimental": True,
                "elapsed_sec": elapsed,
                "load_meta": dict(self._load_meta),
                "olmo_connected": False,
            }
        except Exception as exc:
            self._llm = None
            self._load_error = str(exc)
            self._resource_notes.append(f"load_failed:{exc}")
            return {
                "status": "FAILED",
                "reason": str(exc),
                "model_loaded": False,
                "strategy": "gguf_q4_llamacpp",
                "simulated": False,
                "elapsed_sec": round(time.time() - started, 2),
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
        loaded = self.try_load_model()
        if not loaded.get("model_loaded"):
            return FoundationReply(
                status="NOT_CONNECTED" if loaded.get("status") != "BLOCKED" else "BLOCKED",
                reason=str(loaded.get("reason") or "model_not_loaded"),
                model_id=TARGET_MODEL_ID,
                backend=self.name,
                models_called=False,
                olmo_connected=False,
            )
        cap = int(INFERENCE_DEFAULTS["max_new_tokens_cap"])
        tokens = max(1, min(int(max_new_tokens), cap))
        started = time.time()
        try:
            assert self._llm is not None
            # Prefer chat completion API when available.
            if hasattr(self._llm, "create_chat_completion"):
                out = self._llm.create_chat_completion(
                    messages=messages,
                    max_tokens=tokens,
                    temperature=float(INFERENCE_DEFAULTS["temperature"]),
                    top_p=float(INFERENCE_DEFAULTS["top_p"]),
                )
                text = (
                    ((out.get("choices") or [{}])[0].get("message") or {}).get("content")
                    or ""
                )
            else:
                prompt = _messages_to_prompt(messages)
                out = self._llm(
                    prompt,
                    max_tokens=tokens,
                    temperature=float(INFERENCE_DEFAULTS["temperature"]),
                    top_p=float(INFERENCE_DEFAULTS["top_p"]),
                )
                text = ((out.get("choices") or [{}])[0].get("text") or "")
            self._last_inference_ok = True
            elapsed = round(time.time() - started, 2)
            self._resource_notes.append(
                f"infer_ok tokens<={tokens} elapsed_sec={elapsed} strategy=gguf_q4_llamacpp"
            )
            return FoundationReply(
                status="OK",
                reason=f"real_inference_gguf_q4_k_m_elapsed_sec={elapsed}",
                text=str(text).strip(),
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


def _messages_to_prompt(messages: list[dict[str, str]]) -> str:
    parts = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        parts.append(f"{role}: {content}")
    parts.append("assistant:")
    return "\n".join(parts)


def _rss_bytes() -> int | None:
    try:
        import os

        import psutil

        return int(psutil.Process(os.getpid()).memory_info().rss)
    except Exception:
        return None


def _has_module(name: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(name) is not None
