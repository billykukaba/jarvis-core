"""Launch controlled real cycle in an isolated child process."""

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
    env = os.environ.copy()
    env["OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD"] = "1"
    env["OMNI_OLMO_CALL_IN_CYCLE"] = "1"
    env["OMNI_OLMO_COMPACT_CONTEXT"] = "1"
    env["OMNI_OLMO_GREEDY"] = "1"
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    child = ROOT / "scripts" / "a107_controlled_real_cycle.py"
    t0 = time.time()
    print("LAUNCH_CHILD", child, flush=True)
    proc = subprocess.run(
        [sys.executable, "-u", str(child)],
        cwd=str(ROOT),
        env=env,
        # Stream inherit so progress is visible; still capture return code.
    )
    wrapper = {
        "phase": "A10.7_CONTROLLED_LAUNCHER",
        "elapsed_sec": round(time.time() - t0, 2),
        "returncode": proc.returncode,
        "native_access_violation": proc.returncode in {-1073741819, 3221225477},
        "child_report_path": str(META / "a107_controlled_real_cycle.json"),
    }
    path = META / "a107_controlled_launch.json"
    path.write_text(json.dumps(wrapper, indent=2), encoding="utf-8")
    print(json.dumps(wrapper, indent=2), flush=True)
    print("WROTE", path, flush=True)
    return int(proc.returncode or 0)


if __name__ == "__main__":
    raise SystemExit(main())
