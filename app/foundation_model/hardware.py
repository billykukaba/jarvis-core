"""Local resource probe for OLMo load decisions. No invented GPU specs."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import time
from typing import Any

from app.foundation_model.inventory import weight_bytes_total

# A10.5: collaboration calls status/load gates often — cache probe to avoid
# repeated nvidia-smi / disk walks that stall the cycle under low RAM.
_PROBE_CACHE: dict[str, Any] | None = None
_PROBE_CACHE_AT: float = 0.0
_PROBE_TTL_S = 60.0


def probe_hardware(*, force: bool = False) -> dict[str, Any]:
    global _PROBE_CACHE, _PROBE_CACHE_AT
    now = time.monotonic()
    if (
        not force
        and _PROBE_CACHE is not None
        and (now - _PROBE_CACHE_AT) < _PROBE_TTL_S
    ):
        return dict(_PROBE_CACHE)
    ram_total = _ram_bytes()
    disk = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + os.sep)
    gpu = _nvidia_query()
    body = {
        "os": platform.platform(),
        "python": platform.python_version(),
        "ram_total_bytes": ram_total,
        "ram_total_gib": round(ram_total / (1024**3), 2) if ram_total else None,
        "disk_total_bytes": disk.total,
        "disk_free_bytes": disk.free,
        "disk_free_gib": round(disk.free / (1024**3), 2),
        "gpu": gpu,
        "torch_installed": _module_present("torch"),
        "transformers_installed": _module_present("transformers"),
        "vllm_installed": _module_present("vllm"),
        "llama_cpp_installed": _module_present("llama_cpp"),
    }
    _PROBE_CACHE = body
    _PROBE_CACHE_AT = now
    return dict(body)


def load_decision(*, quant_hint: str = "bf16") -> dict[str, Any]:
    """Decide whether *full model load / inference* is safe on this host."""
    hw = probe_hardware()
    need = weight_bytes_total()
    ram = hw.get("ram_total_bytes") or 0
    vram = 0
    for item in hw.get("gpu") or []:
        if isinstance(item, dict) and item.get("memory_total_mib"):
            vram = max(vram, int(item["memory_total_mib"]) * 1024 * 1024)
    reasons: list[str] = []
    if ram and ram < need + 2 * 1024**3:
        reasons.append("system_ram_below_bf16_weights_plus_omni_headroom")
    if vram and vram < 6 * 1024**3:
        reasons.append("gpu_vram_insufficient_for_7b_local_inference")
    if not hw.get("torch_installed") and not hw.get("llama_cpp_installed"):
        reasons.append("no_inference_runtime_installed")
    if quant_hint.lower() in {"q4", "gguf"} and ram and ram < 6 * 1024**3:
        reasons.append("even_q4_cpu_path_risky_on_8gib_with_omni")
    allowed = not reasons
    return {
        "allowed": allowed,
        "reasons": reasons,
        "quant_hint": quant_hint,
        "weight_bytes_required_bf16": need,
        "hardware": hw,
        "download_authorized": False,
        "auto_download": False,
        "olmo_connected": False,
        "scope": "full_model_load",
    }


def runtime_prepare_decision() -> dict[str, Any]:
    """Decide whether the *runtime stack* (torch/transformers) can be prepared.

    This is intentionally separate from load_decision: A10.2 may install and
    probe the runtime even when full 7B load remains blocked.
    """
    hw = probe_hardware()
    notes: list[str] = []
    if not hw.get("torch_installed"):
        notes.append("torch_missing")
    if not hw.get("transformers_installed"):
        notes.append("transformers_missing")
    ram = hw.get("ram_total_bytes") or 0
    if ram and ram < 4 * 1024**3:
        notes.append("system_ram_very_low_for_imports")
    ready = hw.get("torch_installed") and hw.get("transformers_installed")
    return {
        "runtime_prepare_allowed": bool(ready),
        "notes": notes,
        "hardware": hw,
        "full_load": load_decision(),
        "olmo_connected": False,
        "scope": "runtime_prepare",
    }


def _ram_bytes() -> int:
    try:
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return int(stat.ullTotalPhys)
    except Exception:
        pass
    return 0


def _nvidia_query() -> list[dict[str, Any]]:
    candidates = [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "NVIDIA Corporation", "NVSMI", "nvidia-smi.exe"),
        "nvidia-smi",
    ]
    exe = next((path for path in candidates if path == "nvidia-smi" or os.path.isfile(path)), None)
    if not exe:
        return []
    try:
        completed = subprocess.run(
            [exe, "--query-gpu=name,memory.total,memory.free,driver_version", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    rows = []
    for line in (completed.stdout or "").splitlines():
        parts = [item.strip() for item in line.split(",")]
        if len(parts) < 4:
            continue
        try:
            total = int(float(parts[1]))
            free = int(float(parts[2]))
        except ValueError:
            total, free = 0, 0
        rows.append({
            "name": parts[0],
            "memory_total_mib": total,
            "memory_free_mib": free,
            "driver_version": parts[3],
        })
    return rows


def _module_present(name: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(name) is not None
