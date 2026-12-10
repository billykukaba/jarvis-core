import os
import signal
import subprocess
import time
from pathlib import Path

out = subprocess.check_output(
    ["wmic", "process", "where", "name='python.exe'", "get", "ProcessId,CommandLine", "/FORMAT:LIST"],
    text=True,
    errors="ignore",
)
killed = []
current = {}
for raw in out.splitlines():
    line = raw.strip()
    if not line:
        if current:
            cmd = current.get("CommandLine", "")
            pid = current.get("ProcessId")
            if pid and any(t in cmd for t in ("download_olmo", "hf_hub_download", "download_weights")):
                try:
                    os.kill(int(pid), signal.SIGTERM)
                    killed.append(pid)
                    print("killed", pid)
                except Exception as exc:
                    print("kill_fail", pid, exc)
        current = {}
        continue
    if "=" in line:
        k, v = line.split("=", 1)
        current[k.strip()] = v.strip()

time.sleep(2)
root = Path(os.environ["LOCALAPPDATA"]) / "omni-olmo" / "Olmo-3-7B-Instruct"
for p in root.rglob("*.incomplete"):
    try:
        size = p.stat().st_size
        p.unlink()
        print("removed", size, p.name[:60])
    except FileNotFoundError:
        print("removed_ok", p.name[:60])
    except Exception as exc:
        print("remove_fail", p.name[:40], exc)
print("done_killed", killed)
