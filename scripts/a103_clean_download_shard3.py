"""A10.3 — clean full download of shard 3 into a temp file (no --max-time).

Preserves shards 1–2 and any backup of the old .omni.part.
Does not set olmo_connected=true.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.foundation_model.inventory import (  # noqa: E402
    OFFICIAL_REVISION,
    TARGET_MODEL_ID,
    WEIGHT_SHARD_SHA256,
    WEIGHT_SHARDS,
)

NAME = "model-00003-of-00003.safetensors"
EXPECTED = dict(WEIGHT_SHARDS)[NAME]
EXPECTED_SHA = WEIGHT_SHARD_SHA256[NAME]
MODEL_ROOT = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
META = MODEL_ROOT / "omni_meta"
URL = (
    f"https://huggingface.co/{TARGET_MODEL_ID}/resolve/"
    f"{OFFICIAL_REVISION}/{NAME}"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def curl_owns(path: Path) -> bool:
    try:
        out = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_Process -Filter \"Name='curl.exe'\" "
                "| Select-Object -ExpandProperty CommandLine",
            ],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except Exception:
        return False
    return path.name.lower() in (out or "").lower()


def main() -> int:
    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    META.mkdir(parents=True, exist_ok=True)

    final = MODEL_ROOT / NAME
    # Fresh temp — do not append to the suspect .omni.part
    temp = MODEL_ROOT / f"{NAME}.omni.clean"
    log_path = META / "curl_shard3_clean.log"
    summary_path = META / "shard3_clean_result.json"

    # Never overwrite validated final if already correct.
    if final.is_file() and final.stat().st_size == EXPECTED:
        got = sha256_file(final)
        ok = got == EXPECTED_SHA
        payload = {
            "status": "SKIP_OK" if ok else "SHA_MISMATCH_EXISTING",
            "path": str(final),
            "size": final.stat().st_size,
            "sha256": got,
            "sha256_ok": ok,
            "olmo_connected": False,
        }
        summary_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(json.dumps(payload), flush=True)
        return 0 if ok else 1

    if curl_owns(temp) or curl_owns(MODEL_ROOT / f"{NAME}.omni.part"):
        print("BLOCKED: another curl already targets shard3", flush=True)
        return 2

    # Clean download into temp. Resume only within the clean temp if interrupted.
    # No --max-time. No --retry-all-errors (unsupported on curl 7.55).
    loops = 20
    started_all = time.time()
    last_status = "NOT_STARTED"
    for loop in range(1, loops + 1):
        before = temp.stat().st_size if temp.is_file() else 0
        if before == EXPECTED:
            last_status = "SIZE_OK"
            break
        print(
            f"[A10.3] clean shard3 loop={loop}/{loops} resume_from={before} "
            f"expected={EXPECTED}",
            flush=True,
        )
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
            str(temp),
            URL,
        ]
        with log_path.open("ab") as log:
            log.write(
                f"\n=== loop {loop} {time.strftime('%Y-%m-%dT%H:%M:%S')} "
                f"from={before} ===\n".encode()
            )
            proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
            rc = proc.wait()
        after = temp.stat().st_size if temp.is_file() else 0
        print(
            f"[A10.3] curl_exit={rc} size={after} "
            f"pct={round(100.0 * after / EXPECTED, 2)}",
            flush=True,
        )
        if after == EXPECTED:
            last_status = "SIZE_OK"
            break
        last_status = "INCOMPLETE" if rc == 0 else f"FAILED_EXIT_{rc}"
        time.sleep(3)

    result: dict = {
        "name": NAME,
        "url": URL,
        "revision": OFFICIAL_REVISION,
        "expected_size": EXPECTED,
        "expected_sha256": EXPECTED_SHA,
        "temp_path": str(temp),
        "elapsed_sec": round(time.time() - started_all, 2),
        "download_status": last_status,
        "olmo_connected": False,
    }

    if not temp.is_file() or temp.stat().st_size != EXPECTED:
        result["status"] = "INCOMPLETE"
        result["size"] = temp.stat().st_size if temp.is_file() else 0
        summary_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
        return 1

    print("[A10.3] computing sha256 of clean shard3 …", flush=True)
    got = sha256_file(temp)
    result["size"] = temp.stat().st_size
    result["sha256"] = got
    result["sha256_ok"] = got == EXPECTED_SHA
    if not result["sha256_ok"]:
        result["status"] = "SHA_MISMATCH"
        # Keep temp for inspection; do NOT promote to final.
        summary_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result), flush=True)
        return 1

    # Promote only after size + sha match.
    temp.replace(final)
    result["status"] = "OK"
    result["path"] = str(final)
    result["promoted"] = True
    summary_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)
    print("[A10.3] shard3 clean download VERIFIED and promoted", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
