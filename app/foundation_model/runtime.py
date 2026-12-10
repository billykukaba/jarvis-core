"""A10.2 runtime probe and path helpers. No silent downloads of full weights."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
from typing import Any

from app.foundation_model.inventory import TARGET_MODEL_ID, TOKENIZER_FILES, WEIGHT_SHARDS

# Chosen runtime for OLMo 3 7B Instruct on Windows (documented in A10_STATUS).
CHOSEN_RUNTIME = "transformers_pytorch"
CHOSEN_RUNTIME_REASON = (
    "Hugging Face Transformers >=4.57 officially supports architecture olmo3 / Olmo3ForCausalLM; "
    "Apache-2.0; Windows-compatible; interchangeable behind OlmoAdapter. "
    "llama.cpp GGUF for olmo3 not verified here; vLLM unsuitable for Kepler 2GiB GPU."
)

REQUIRED_MODULES = ("transformers", "torch", "safetensors", "huggingface_hub", "tokenizers")

# Recommended generation defaults from Ai2 model card (not applied until real inference).
INFERENCE_DEFAULTS = {
    "temperature": 0.6,
    "top_p": 0.95,
    "max_new_tokens_default": 128,
    "max_new_tokens_cap": 512,
    "torch_dtype_preference": "float16_or_bfloat16_if_capable_else_float32",
    "device_preference": "cpu_on_this_machine",
}


def default_model_root() -> Path:
    override = os.environ.get("OMNI_OLMO_ROOT", "").strip()
    if override:
        return Path(override)
    local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local_app) / "omni-olmo" / "Olmo-3-7B-Instruct"


def resolve_local_path() -> Path | None:
    raw = os.environ.get("OMNI_OLMO_LOCAL_PATH", "").strip()
    if raw:
        path = Path(raw)
        return path if path.is_dir() else None
    root = default_model_root()
    return root if root.is_dir() else None


def module_version(name: str) -> str | None:
    if importlib.util.find_spec(name) is None:
        return None
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


def dependency_report() -> dict[str, Any]:
    versions = {name: module_version(name) for name in REQUIRED_MODULES}
    missing = [name for name, ver in versions.items() if ver is None]
    transformers_ok = versions.get("transformers") is not None
    torch_ok = versions.get("torch") is not None
    olmo3_support = _probe_olmo3_class() if transformers_ok else {
        "checked": False,
        "supported": False,
        "detail": "transformers_not_installed",
    }
    torch_info = _probe_torch() if torch_ok else {"checked": False, "cuda": False}
    return {
        "chosen_runtime": CHOSEN_RUNTIME,
        "reason": CHOSEN_RUNTIME_REASON,
        "versions": versions,
        "missing": missing,
        "runtime_deps_complete": not missing,
        "transformers_installed": transformers_ok,
        "torch_installed": torch_ok,
        "torch": torch_info,
        "olmo3_architecture_support": olmo3_support,
        "licenses_declared": {
            "transformers": "Apache-2.0",
            "huggingface_hub": "Apache-2.0",
            "safetensors": "Apache-2.0",
            "tokenizers": "Apache-2.0",
            "torch": "BSD-style (PyTorch)",
            "olmo_weights": "Apache-2.0 (HF card)",
        },
        "inference_defaults": dict(INFERENCE_DEFAULTS),
        "azure_used": False,
    }


def _probe_torch() -> dict[str, Any]:
    try:
        import torch

        return {
            "checked": True,
            "version": getattr(torch, "__version__", "unknown"),
            "cuda": bool(torch.cuda.is_available()),
            "device_count": int(torch.cuda.device_count()) if torch.cuda.is_available() else 0,
        }
    except Exception as exc:
        return {"checked": True, "error": str(exc), "cuda": False}


def _probe_olmo3_class() -> dict[str, Any]:
    """Prefer metadata / lightweight checks; full import may thrash low-RAM hosts."""
    ver = module_version("transformers") or ""
    # Official: OLMo 3 requires transformers >= 4.57.0
    version_ok = False
    try:
        parts = [int(p) for p in ver.split(".")[:3] if p.isdigit()]
        while len(parts) < 3:
            parts.append(0)
        version_ok = tuple(parts) >= (4, 57, 0)
    except Exception:
        version_ok = False

    # Avoid importing the full transformers package on critically low RAM during probes
    # unless explicitly requested.
    deep = os.environ.get("OMNI_OLMO_DEEP_TRANSFORMERS_PROBE", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    if not deep:
        return {
            "checked": True,
            "supported": version_ok,
            "detail": f"transformers={ver}; deep_probe=false; require>=4.57.0",
            "class_export": None,
            "config_mapping": None,
            "version_gate": version_ok,
        }
    try:
        import transformers

        has_cls = hasattr(transformers, "Olmo3ForCausalLM") or hasattr(
            transformers, "OlmoForCausalLM"
        )
        mapping_hit = False
        try:
            from transformers.models.auto import configuration_auto as _ca

            cfg_map = getattr(_ca, "CONFIG_MAPPING_NAMES", {}) or {}
            mapping_hit = "olmo3" in {str(k).lower() for k in cfg_map.keys()} or "olmo" in {
                str(k).lower() for k in cfg_map.keys()
            }
        except Exception:
            mapping_hit = False
        detail = f"transformers={getattr(transformers, '__version__', '?')}"
        return {
            "checked": True,
            "supported": bool(has_cls or mapping_hit or version_ok),
            "detail": detail,
            "class_export": has_cls,
            "config_mapping": mapping_hit,
            "version_gate": version_ok,
        }
    except Exception as exc:
        return {"checked": True, "supported": version_ok, "detail": str(exc), "version_gate": version_ok}


def path_inventory(path: Path | None = None) -> dict[str, Any]:
    root = path or resolve_local_path()
    if root is None:
        return {
            "root": str(default_model_root()),
            "exists": False,
            "tokenizer_files_present": [],
            "tokenizer_complete": False,
            "weight_shards_present": [],
            "weights_complete": False,
            "config_present": False,
            "bytes_on_disk": 0,
        }
    tokenizer_present = [name for name in TOKENIZER_FILES if (root / name).is_file()]
    weights_present = [name for name, _ in WEIGHT_SHARDS if (root / name).is_file()]
    config_present = (root / "config.json").is_file()
    total = 0
    if root.is_dir():
        for item in root.rglob("*"):
            if item.is_file():
                try:
                    total += item.stat().st_size
                except OSError:
                    pass
    tok_ok = (root / "tokenizer.json").is_file() and (root / "tokenizer_config.json").is_file()
    weights_ok = len(weights_present) == len(WEIGHT_SHARDS)
    return {
        "root": str(root),
        "exists": root.is_dir(),
        "tokenizer_files_present": tokenizer_present,
        "tokenizer_complete": tok_ok,
        "weight_shards_present": weights_present,
        "weights_complete": weights_ok,
        "config_present": config_present,
        "bytes_on_disk": total,
        "model_id": TARGET_MODEL_ID,
    }


def runtime_status(*, model_loaded: bool = False, real_inference: bool = False) -> dict[str, Any]:
    deps = dependency_report()
    paths = path_inventory()
    allow_tok = os.environ.get("OMNI_OLMO_ALLOW_TOKENIZER_DOWNLOAD", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    allow_weights = os.environ.get("OMNI_OLMO_ALLOW_WEIGHT_DOWNLOAD", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    return {
        "phase": "A10.2",
        "chosen_runtime": CHOSEN_RUNTIME,
        "dependencies": deps,
        "paths": paths,
        "flags": {
            "allow_tokenizer_download": allow_tok,
            "allow_weight_download": allow_weights,
            "auto_download_default": False,
        },
        "stages": {
            "runtime_installed": bool(deps["runtime_deps_complete"]),
            "tokenizer_available": bool(paths["tokenizer_complete"]),
            "model_downloaded": bool(paths["weights_complete"]),
            "model_loaded": bool(model_loaded),
            "real_inference": bool(real_inference),
            "omni_cycle_connected": False,
        },
        "olmo_connected": False,
        "azure_used": False,
    }


def ensure_model_root() -> Path:
    root = default_model_root()
    root.mkdir(parents=True, exist_ok=True)
    marker = root / "OMNI_RUNTIME.json"
    payload = {
        "model_id": TARGET_MODEL_ID,
        "runtime": CHOSEN_RUNTIME,
        "note": "Weights are not auto-downloaded. Set OMNI_OLMO_LOCAL_PATH when ready.",
        "inference_defaults": INFERENCE_DEFAULTS,
    }
    marker.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return root


def try_import_runtime() -> dict[str, Any]:
    """Measure whether torch/transformers import succeeds without loading weights."""
    result: dict[str, Any] = {
        "torch_import_ok": False,
        "transformers_import_ok": False,
        "errors": [],
        "simulated": False,
    }
    try:
        import torch  # noqa: F401

        result["torch_import_ok"] = True
        result["torch_version"] = getattr(torch, "__version__", "unknown")
    except Exception as exc:
        result["errors"].append(f"torch:{exc}")
    # Optional deep transformers import (can be heavy on 8GiB hosts)
    if os.environ.get("OMNI_OLMO_IMPORT_TRANSFORMERS", "").strip().lower() in {"1", "true", "yes"}:
        try:
            import transformers  # noqa: F401

            result["transformers_import_ok"] = True
            result["transformers_version"] = getattr(transformers, "__version__", "unknown")
        except Exception as exc:
            result["errors"].append(f"transformers:{exc}")
    else:
        result["transformers_import_ok"] = module_version("transformers") is not None
        result["transformers_import_deferred"] = True
        result["transformers_version"] = module_version("transformers")
    return result
