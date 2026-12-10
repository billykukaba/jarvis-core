"""A10.4 — modular OLMo load strategies. Never invents success or bypasses facts.

Strategies are selected from measured hardware + installed deps.
`load_decision()` (BF16 full) remains the honest full-precision gate.
Experimental / quantized paths use their own checks.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
from dataclasses import asdict, dataclass
from typing import Any

from app.foundation_model.hardware import probe_hardware
from app.foundation_model.inventory import weight_bytes_total


@dataclass(frozen=True)
class StrategyInfo:
    id: str
    title: str
    runtime: str
    precision: str
    needs_cuda: bool
    needs_extra_deps: tuple[str, ...]
    estimated_ram_bytes: int
    notes: str
    license_notes: str


STRATEGIES: tuple[StrategyInfo, ...] = (
    StrategyInfo(
        id="bf16_full_cpu",
        title="Transformers full BF16/FP16 on CPU",
        runtime="transformers_pytorch",
        precision="bf16/fp16",
        needs_cuda=False,
        needs_extra_deps=(),
        estimated_ram_bytes=weight_bytes_total() + 2 * 1024**3,
        notes="Requires ~14.6 GiB weights resident + headroom. Official safetensors path.",
        license_notes="transformers Apache-2.0; torch BSD; weights Apache-2.0",
    ),
    StrategyInfo(
        id="cpu_disk_offload",
        title="Transformers + Accelerate CPU/disk offload",
        runtime="transformers_pytorch",
        precision="fp16_offload",
        needs_cuda=False,
        needs_extra_deps=("accelerate",),
        estimated_ram_bytes=5 * 1024**3,
        notes=(
            "Keeps most weights on disk via accelerate offload_folder. "
            "Slow; may thrash on ≤8 GiB hosts. Uses A10.3 safetensors only."
        ),
        license_notes="accelerate Apache-2.0",
    ),
    StrategyInfo(
        id="bnb_8bit",
        title="bitsandbytes 8-bit (CUDA)",
        runtime="transformers_pytorch",
        precision="int8",
        needs_cuda=True,
        needs_extra_deps=("bitsandbytes",),
        estimated_ram_bytes=8 * 1024**3,
        notes="bitsandbytes targets CUDA GPU. Not usable with torch CPU wheel.",
        license_notes="bitsandbytes MIT",
    ),
    StrategyInfo(
        id="bnb_4bit",
        title="bitsandbytes 4-bit NF4 (CUDA)",
        runtime="transformers_pytorch",
        precision="nf4",
        needs_cuda=True,
        needs_extra_deps=("bitsandbytes",),
        estimated_ram_bytes=5 * 1024**3,
        notes="CUDA-only path. Not compatible with this host's torch+cpu / Kepler stack.",
        license_notes="bitsandbytes MIT",
    ),
    StrategyInfo(
        id="gguf_q4_llamacpp",
        title="llama.cpp GGUF Q4_K_M (community quant)",
        runtime="llama_cpp",
        precision="q4_k_m",
        needs_cuda=False,
        needs_extra_deps=("llama_cpp",),
        estimated_ram_bytes=6 * 1024**3,
        notes=(
            "Uses a separate community GGUF (~4.5 GiB), NOT the A10.3 safetensors. "
            "Requires llama-cpp-python. Architecture support must be probed at runtime. "
            "Does not delete or replace verified safetensors."
        ),
        license_notes=(
            "llama-cpp-python MIT; GGUF derived from allenai Apache-2.0 weights "
            "(third-party quant — verify repo card before production)"
        ),
    ),
)


def _module_ok(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _ram_available() -> int:
    try:
        import psutil

        return int(psutil.virtual_memory().available)
    except Exception:
        hw = probe_hardware()
        # Fall back to total/4 as a pessimistic stand-in when avail unknown.
        total = int(hw.get("ram_total_bytes") or 0)
        return max(0, total // 4)


def evaluate_strategy(strategy: StrategyInfo, *, hw: dict[str, Any] | None = None) -> dict[str, Any]:
    hw = hw or probe_hardware()
    torch_cuda = False
    if _module_ok("torch"):
        try:
            import torch

            torch_cuda = bool(torch.cuda.is_available())
        except Exception:
            torch_cuda = False

    missing = [dep for dep in strategy.needs_extra_deps if not _module_ok(dep)]
    reasons: list[str] = []
    if strategy.needs_cuda and not torch_cuda:
        reasons.append("cuda_required_but_torch_cuda_false")
    if missing:
        reasons.append("missing_deps:" + ",".join(missing))

    ram_total = int(hw.get("ram_total_bytes") or 0)
    ram_avail = _ram_available()
    if strategy.id == "bf16_full_cpu" and ram_total and ram_total < strategy.estimated_ram_bytes:
        reasons.append("system_ram_below_bf16_weights_plus_omni_headroom")
    if strategy.id in {"cpu_disk_offload", "gguf_q4_llamacpp"}:
        # Soft check: warn if available RAM is very low; still allow experimental attempt
        # only when explicitly enabled for thrash-heavy paths.
        if ram_avail and ram_avail < 2 * 1024**3:
            reasons.append("available_ram_very_low_thrash_risk")

    disk_free = int(hw.get("disk_free_bytes") or 0)
    if strategy.id == "cpu_disk_offload" and disk_free and disk_free < 20 * 1024**3:
        reasons.append("insufficient_disk_for_offload_scratch")

    allow_experimental = os.environ.get("OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    hard_block = [r for r in reasons if not r.startswith("available_ram_very_low")]
    experimental_ids = {"cpu_disk_offload", "gguf_q4_llamacpp"}

    if strategy.id in experimental_ids:
        # Never silent: requires explicit env flag. Soft RAM warnings do not hard-block
        # when the flag is set (attempt is logged as experimental).
        if hard_block:
            allowed = False
            experimental = False
        elif not allow_experimental:
            allowed = False
            experimental = False
            if "experimental_flag_required" not in reasons:
                reasons.append("experimental_flag_required")
        else:
            allowed = True
            experimental = True
    else:
        allowed = not reasons
        experimental = False

    return {
        "strategy": asdict(strategy),
        "allowed": allowed,
        "experimental": experimental,
        "reasons": reasons,
        "missing_deps": missing,
        "ram_total_bytes": ram_total,
        "ram_available_bytes": ram_avail,
        "torch_cuda": torch_cuda,
        "allow_experimental_env": allow_experimental,
    }


def audit_all_strategies() -> dict[str, Any]:
    hw = probe_hardware()
    rows = [evaluate_strategy(s, hw=hw) for s in STRATEGIES]
    selected = select_strategy(rows)
    return {
        "hardware": {
            "ram_total_gib": hw.get("ram_total_gib"),
            "disk_free_gib": hw.get("disk_free_gib"),
            "gpu": hw.get("gpu"),
            "torch_installed": hw.get("torch_installed"),
            "transformers_installed": hw.get("transformers_installed"),
            "llama_cpp_installed": hw.get("llama_cpp_installed"),
        },
        "strategies": rows,
        "selected": selected,
        "bf16_weight_bytes": weight_bytes_total(),
        "olmo_connected": False,
        "note": (
            "BF16 full gate unchanged. Experimental strategies require "
            "OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD=1 and never fake success."
        ),
    }


def select_strategy(rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Pick the best currently allowed strategy (preference order)."""
    rows = rows or [evaluate_strategy(s) for s in STRATEGIES]
    preference = (
        "bf16_full_cpu",
        "bnb_4bit",
        "bnb_8bit",
        "cpu_disk_offload",
        "gguf_q4_llamacpp",
    )
    by_id = {r["strategy"]["id"]: r for r in rows}
    for sid in preference:
        item = by_id.get(sid)
        if item and item.get("allowed"):
            return {
                "id": sid,
                "allowed": True,
                "experimental": item.get("experimental"),
                "title": item["strategy"]["title"],
                "reasons": item.get("reasons") or [],
            }
    # Nothing allowed — return top blocked with reasons
    first = by_id.get("bf16_full_cpu") or rows[0]
    return {
        "id": first["strategy"]["id"],
        "allowed": False,
        "experimental": False,
        "title": first["strategy"]["title"],
        "reasons": first.get("reasons") or ["no_strategy_allowed"],
        "all_blocked": True,
    }


def offload_dir() -> str:
    root = os.environ.get("LOCALAPPDATA") or "."
    path = os.path.join(root, "omni-olmo", "offload-cache")
    os.makedirs(path, exist_ok=True)
    return path


def disk_free_bytes(path: str | None = None) -> int:
    try:
        return int(shutil.disk_usage(path or offload_dir()).free)
    except Exception:
        return 0
