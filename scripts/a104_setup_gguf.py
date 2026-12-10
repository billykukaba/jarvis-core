"""A10.4 — optional community GGUF Q4_K_M setup (does not touch safetensors).

Downloads bartowski/allenai_Olmo-3-7B-Instruct-GGUF Q4_K_M only when
OMNI_OLMO_ALLOW_GGUF_DOWNLOAD=1. Installs llama-cpp-python when missing if
OMNI_OLMO_ALLOW_LLAMA_CPP_INSTALL=1.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GGUF_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "gguf"
# Community quant of Apache-2.0 Ai2 weights (third-party packaging).
GGUF_NAME = "Olmo-3-7B-Instruct-Q4_K_M.gguf"
# HF resolve URL for bartowski quant (single-file Q4_K_M).
GGUF_URL = (
    "https://huggingface.co/bartowski/allenai_Olmo-3-7B-Instruct-GGUF/"
    f"resolve/main/{GGUF_NAME}"
)
EXPECTED_MIN = 4_000_000_000  # ~4.47 GiB; exact size verified after HEAD


def main() -> int:
    allow_dl = os.environ.get("OMNI_OLMO_ALLOW_GGUF_DOWNLOAD", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    allow_install = os.environ.get("OMNI_OLMO_ALLOW_LLAMA_CPP_INSTALL", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    GGUF_DIR.mkdir(parents=True, exist_ok=True)
    target = GGUF_DIR / GGUF_NAME
    meta = {
        "gguf_name": GGUF_NAME,
        "url": GGUF_URL,
        "source_repo": "bartowski/allenai_Olmo-3-7B-Instruct-GGUF",
        "base_model": "allenai/Olmo-3-7B-Instruct",
        "base_license": "Apache-2.0",
        "quant": "Q4_K_M",
        "third_party_quant": True,
        "touches_safetensors": False,
        "olmo_connected": False,
    }

    if allow_install:
        print("[A10.4] ensuring llama-cpp-python …", flush=True)
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "llama-cpp-python>=0.3.0,<0.4"],
            capture_output=True,
            text=True,
        )
        meta["llama_cpp_install_exit"] = proc.returncode
        meta["llama_cpp_install_tail"] = (proc.stdout or proc.stderr or "")[-500:]
        print("pip exit", proc.returncode, flush=True)
    else:
        meta["llama_cpp_install"] = "skipped_no_flag"

    if target.is_file() and target.stat().st_size >= EXPECTED_MIN:
        meta["status"] = "GGUF_PRESENT"
        meta["path"] = str(target)
        meta["size"] = target.stat().st_size
        print(json.dumps(meta, indent=2), flush=True)
        return 0

    if not allow_dl:
        meta["status"] = "BLOCKED"
        meta["reason"] = "OMNI_OLMO_ALLOW_GGUF_DOWNLOAD not set"
        print(json.dumps(meta, indent=2), flush=True)
        return 2

    part = GGUF_DIR / f"{GGUF_NAME}.omni.part"
    print(f"[A10.4] curl resume {GGUF_URL} -> {part}", flush=True)
    cmd = [
        "curl.exe",
        "-L",
        "--fail",
        "--retry",
        "40",
        "--retry-delay",
        "5",
        "--connect-timeout",
        "60",
        "--speed-limit",
        "1000",
        "--speed-time",
        "180",
        "-C",
        "-",
        "-o",
        str(part),
        GGUF_URL,
    ]
    log = GGUF_DIR / "download_gguf.log"
    with log.open("ab") as fh:
        rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT)
    size = part.stat().st_size if part.is_file() else 0
    meta["curl_exit"] = rc
    meta["size"] = size
    if rc == 0 and size >= EXPECTED_MIN:
        part.replace(target)
        meta["status"] = "OK"
        meta["path"] = str(target)
        meta["size"] = target.stat().st_size
    else:
        meta["status"] = "INCOMPLETE"
        meta["path"] = str(part)
    (GGUF_DIR / "setup_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2), flush=True)
    return 0 if meta.get("status") in {"OK", "GGUF_PRESENT"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
