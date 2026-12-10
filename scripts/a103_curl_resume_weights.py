"""A10.3 — sequential resumable curl download of OLMo weight shards.

Rules:
- one shard at a time (no concurrent downloads of the same/next file)
- preserve .omni.part partials; never restart from zero if part exists
- rename to final name only when size matches official expected bytes
- optional SHA-256 check after size match
- does not flip olmo_connected
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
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

PART_SUFFIX = ".omni.part"
MODEL_ROOT = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
LOG_DIR = MODEL_ROOT / "omni_meta"


def resolve_url(name: str, revision: str = OFFICIAL_REVISION) -> str:
    return f"https://huggingface.co/{TARGET_MODEL_ID}/resolve/{revision}/{name}"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(8 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def curl_running_for(part: Path) -> bool:
    """Best-effort: detect an existing curl writing this part (Windows)."""
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='curl.exe'\" | Select-Object -ExpandProperty CommandLine"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except Exception:
        return False
    needle = str(part)
    return needle.lower() in (out or "").lower() or part.name.lower() in (out or "").lower()


def download_one(
    name: str,
    expected: int,
    *,
    verify_sha: bool,
    stall_seconds: int,
) -> dict:
    MODEL_ROOT.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    dest = MODEL_ROOT / name
    part = MODEL_ROOT / f"{name}{PART_SUFFIX}"
    url = resolve_url(name)
    expected_sha = WEIGHT_SHARD_SHA256.get(name)

    if dest.is_file() and dest.stat().st_size == expected:
        result = {
            "name": name,
            "status": "SKIP_OK",
            "size": dest.stat().st_size,
            "path": str(dest),
        }
        if verify_sha and expected_sha:
            got = sha256_file(dest)
            result["sha256"] = got
            result["sha256_ok"] = got == expected_sha
            if not result["sha256_ok"]:
                result["status"] = "SHA_MISMATCH"
        return result

    if curl_running_for(part):
        return {
            "name": name,
            "status": "ALREADY_RUNNING",
            "path": str(part),
            "size": part.stat().st_size if part.is_file() else 0,
        }

    before = part.stat().st_size if part.is_file() else 0
    log_path = LOG_DIR / f"curl_{name}.log"
    # curl 7.55 (Windows Server) does not support --retry-all-errors.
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
        str(max(60, stall_seconds)),
        "-C",
        "-",
        "-o",
        str(part),
        url,
    ]
    started = time.time()
    print(f"[A10.3] curl resume {name} from byte {before}", flush=True)
    with log_path.open("ab") as log:
        log.write(f"\n=== start {time.strftime('%Y-%m-%dT%H:%M:%S')} size={before} ===\n".encode())
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
        rc = proc.wait()
    after = part.stat().st_size if part.is_file() else 0
    elapsed = round(time.time() - started, 2)
    if after == expected:
        part.replace(dest)
        result = {
            "name": name,
            "status": "OK",
            "size": dest.stat().st_size,
            "bytes_added": after - before,
            "elapsed_sec": elapsed,
            "curl_exit": rc,
            "path": str(dest),
            "url": url,
        }
        if verify_sha and expected_sha:
            print(f"[A10.3] sha256 {name} …", flush=True)
            got = sha256_file(dest)
            result["sha256"] = got
            result["sha256_ok"] = got == expected_sha
            if not result["sha256_ok"]:
                result["status"] = "SHA_MISMATCH"
        return result

    return {
        "name": name,
        "status": "INCOMPLETE" if rc == 0 else "FAILED",
        "size": after,
        "expected_size": expected,
        "bytes_added": max(0, after - before),
        "elapsed_sec": elapsed,
        "curl_exit": rc,
        "path": str(part),
        "url": url,
        "remaining": expected - after,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-sha", action="store_true", help="SHA-256 after size match")
    parser.add_argument("--stall-seconds", type=int, default=120)
    parser.add_argument("--loops", type=int, default=1, help="retry incomplete shards N times")
    parser.add_argument("--only", choices=["1", "2", "3", "all"], default="all")
    args = parser.parse_args()

    free = shutil.disk_usage(str(MODEL_ROOT if MODEL_ROOT.exists() else Path(os.environ.get("LOCALAPPDATA", ".")))).free
    print(f"[A10.3] root={MODEL_ROOT} free_gb={round(free/1024**3,2)}", flush=True)

    selected = list(WEIGHT_SHARDS)
    if args.only != "all":
        idx = int(args.only) - 1
        selected = [WEIGHT_SHARDS[idx]]

    summary: list[dict] = []
    for loop in range(1, args.loops + 1):
        print(f"[A10.3] loop {loop}/{args.loops}", flush=True)
        for name, expected in selected:
            result = download_one(
                name,
                expected,
                verify_sha=args.verify_sha,
                stall_seconds=args.stall_seconds,
            )
            summary.append(result)
            print(json.dumps(result, ensure_ascii=True), flush=True)
            if result["status"] == "ALREADY_RUNNING":
                print("[A10.3] another curl owns this part — waiting without starting a second download", flush=True)
                return 2
            if result["status"] not in {"OK", "SKIP_OK"}:
                # stop this loop on failure; outer loops may retry
                break
        if all(
            (MODEL_ROOT / n).is_file() and (MODEL_ROOT / n).stat().st_size == e
            for n, e in selected
        ):
            break

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    (LOG_DIR / "curl_resume_summary.json").write_text(
        json.dumps(
            {
                "revision": OFFICIAL_REVISION,
                "model_id": TARGET_MODEL_ID,
                "summary": summary,
                "olmo_connected": False,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    complete = all(
        (MODEL_ROOT / n).is_file() and (MODEL_ROOT / n).stat().st_size == e for n, e in WEIGHT_SHARDS
    )
    print(f"[A10.3] weights_complete={complete} olmo_connected=false", flush=True)
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
