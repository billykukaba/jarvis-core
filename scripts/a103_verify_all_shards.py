"""A10.3 — verify all three weight shards (size + SHA-256) + index presence."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.foundation_model.artifacts import (  # noqa: E402
    OFFICIAL_REVISION,
    sha256_file,
    verify_local_artifacts,
    verify_weight_sha256,
)
from app.foundation_model.inventory import (  # noqa: E402
    WEIGHT_SHARD_SHA256,
    WEIGHT_SHARDS,
    weight_bytes_total,
)

MODEL_ROOT = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct"
META = MODEL_ROOT / "omni_meta"


def main() -> int:
    META.mkdir(parents=True, exist_ok=True)
    verify = verify_local_artifacts(MODEL_ROOT)
    print("weights_complete=", verify["weights_complete"], flush=True)

    index_path = MODEL_ROOT / "model.safetensors.index.json"
    index_info = {
        "present": index_path.is_file(),
        "size": index_path.stat().st_size if index_path.is_file() else 0,
        "expected_size": 29630,
    }
    index_ok = index_info["present"] and index_info["size"] == 29630
    weight_map_keys = []
    if index_ok:
        data = json.loads(index_path.read_text(encoding="utf-8"))
        weight_map = data.get("weight_map") or {}
        shards_in_index = sorted(set(weight_map.values()))
        index_info["shards_in_index"] = shards_in_index
        index_info["weight_map_entries"] = len(weight_map)
        expected_names = [n for n, _ in WEIGHT_SHARDS]
        index_info["shards_match_inventory"] = shards_in_index == expected_names
        index_ok = index_ok and index_info["shards_match_inventory"]

    print("[A10.3] computing SHA-256 for all complete shards …", flush=True)
    sha_report = verify_weight_sha256(MODEL_ROOT, only_complete=True)

    # Also report size table explicitly
    rows = []
    for name, expected in WEIGHT_SHARDS:
        path = MODEL_ROOT / name
        size = path.stat().st_size if path.is_file() else 0
        shard_sha = (sha_report.get("shards") or {}).get(name) or {}
        rows.append(
            {
                "name": name,
                "size_actual": size,
                "size_expected": expected,
                "size_ok": size == expected,
                "sha256_actual": shard_sha.get("sha256"),
                "sha256_expected": WEIGHT_SHARD_SHA256.get(name),
                "sha256_ok": shard_sha.get("sha256_ok"),
                "status": shard_sha.get("status"),
            }
        )
        print(
            f"{name} size_ok={size == expected} sha_ok={shard_sha.get('sha256_ok')} "
            f"status={shard_sha.get('status')}",
            flush=True,
        )

    payload = {
        "revision": OFFICIAL_REVISION,
        "root": str(MODEL_ROOT),
        "weights_complete": verify["weights_complete"],
        "weight_bytes_on_disk": verify["weight_bytes_on_disk"],
        "weight_bytes_expected": weight_bytes_total(),
        "all_sha256_ok": sha_report.get("all_sha256_ok"),
        "shards": rows,
        "index": index_info,
        "index_ok": index_ok,
        "config_present": verify.get("config_present"),
        "tokenizer_complete": verify.get("tokenizer_complete"),
        "olmo_connected": False,
        "model_loaded": False,
        "inference_done": False,
    }
    out = META / "weights_verify_all.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"wrote": str(out), "all_sha256_ok": payload["all_sha256_ok"], "index_ok": index_ok}), flush=True)
    return 0 if payload["weights_complete"] and payload["all_sha256_ok"] and index_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
