"""Launch a107_minimal_real_infer in a child process; capture native crash codes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
META = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct" / "omni_meta"


def main() -> int:
    META.mkdir(parents=True, exist_ok=True)
    child = ROOT / "scripts" / "a107_minimal_real_infer.py"
    env = os.environ.copy()
    env["OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD"] = "1"
    env["OMNI_OLMO_COMPACT_CONTEXT"] = "1"
    env["OMNI_OLMO_GREEDY"] = "1"
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    t0 = time.time()
    proc = subprocess.run(
        [sys.executable, str(child)],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    elapsed = round(time.time() - t0, 2)
    out_path = META / "a107_minimal_real_infer.json"
    child_report = {}
    if out_path.is_file():
        try:
            child_report = json.loads(out_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            child_report = {"parse_error": True}
    wrapper = {
        "phase": "A10.7_MINIMAL_LAUNCHER",
        "elapsed_sec": elapsed,
        "returncode": proc.returncode,
        "native_access_violation": proc.returncode in {-1073741819, 3221225477},
        "stdout_tail": (proc.stdout or "")[-4000:],
        "stderr_tail": (proc.stderr or "")[-4000:],
        "child_report": child_report,
    }
    launch_path = META / "a107_minimal_launch.json"
    launch_path.write_text(json.dumps(wrapper, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: wrapper[k] for k in ("returncode", "native_access_violation", "elapsed_sec")}, indent=2))
    print("WROTE", launch_path)
    if child_report.get("adapter_generate_ok"):
        return 0
    return 2 if proc.returncode == 0 else proc.returncode or 2


if __name__ == "__main__":
    raise SystemExit(main())
