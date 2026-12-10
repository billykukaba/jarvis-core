"""A10.3 helper: resume-friendly download of OLMo 3 7B Instruct weight shards."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
REPO = "allenai/Olmo-3-7B-Instruct"
REV = "6e5971d9eba42665f5bd5a0fcf047f299ce1dccc"
SHARDS = (
    ("model-00001-of-00003.safetensors", 4_969_984_976),
    ("model-00002-of-00003.safetensors", 4_981_161_496),
    ("model-00003-of-00003.safetensors", 4_644_917_240),
)


def main() -> int:
    from huggingface_hub import hf_hub_download

    ROOT.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("OMNI_OLMO_LOCAL_PATH", str(ROOT))
    print(f"root={ROOT}", flush=True)
    for name, expected in SHARDS:
        target = ROOT / name
        if target.is_file() and target.stat().st_size == expected:
            print(f"SKIP complete {name}", flush=True)
            continue
        print(f"START {name} expected={expected}", flush=True)
        t0 = time.time()
        path = hf_hub_download(
            repo_id=REPO,
            filename=name,
            revision=REV,
            local_dir=str(ROOT),
        )
        size = Path(path).stat().st_size
        print(f"DONE {name} bytes={size} sec={round(time.time() - t0, 1)}", flush=True)
        if size != expected:
            print(f"SIZE_MISMATCH {name} got={size} expected={expected}", flush=True)
            return 2
    print("ALL_SHARDS_DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
