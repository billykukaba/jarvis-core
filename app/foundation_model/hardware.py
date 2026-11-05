"""Local resource probe for OLMo load decisions. No invented GPU specs."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from typing import Any

from app.foundation_model.inventory import weight_bytes_total


def probe_hardware() -> dict[str, Any]:
    ram_total = _ram_bytes()
    disk = shutil.disk_usage(os.environ.get("SystemDrive", "C:") + os.sep)
    gpu = _nvidia_query()
    return {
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


def load_decision(*, quant_hint: str = "bf16") -> dict[str, Any]:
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
