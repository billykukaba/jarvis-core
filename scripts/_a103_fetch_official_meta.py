"""One-shot: fetch official HF tree metadata for A10.3 (sizes + LFS SHA256)."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

REV = "6e5971d9eba42665f5bd5a0fcf047f299ce1dccc"
MODEL = "allenai/Olmo-3-7B-Instruct"


def main() -> None:
    url = f"https://huggingface.co/api/models/{MODEL}/tree/{REV}"
    with urllib.request.urlopen(url, timeout=90) as resp:
        data = json.load(resp)
    interesting = (
        "safetensors",
        "LICENSE",
        "README",
        "tokenizer",
        "config",
        "merges",
        "vocab",
        "special",
        "chat",
        "generation",
    )
    rows = []
    for item in data:
        path = item.get("path") or ""
        if not any(tok in path for tok in interesting):
            continue
        lfs = item.get("lfs") or {}
        rows.append(
            {
                "path": path,
                "size": item.get("size"),
                "oid": item.get("oid"),
                "lfs_sha256": lfs.get("sha256"),
                "lfs_size": lfs.get("size"),
            }
        )
        print(
            f"{path}\tsize={item.get('size')}\toid={item.get('oid')}"
            f"\tlfs_sha256={lfs.get('sha256')}\tlfs_size={lfs.get('size')}"
        )

    # Also probe X-Linked-ETag via HEAD (Range) for weight shards.
    etags = {}
    for name in (
        "model-00001-of-00003.safetensors",
        "model-00002-of-00003.safetensors",
        "model-00003-of-00003.safetensors",
    ):
        resolve = f"https://huggingface.co/{MODEL}/resolve/{REV}/{name}"
        req = urllib.request.Request(resolve, method="HEAD")
        with urllib.request.urlopen(req, timeout=60) as resp:
            linked = resp.headers.get("X-Linked-ETag") or resp.headers.get("ETag")
            linked_size = resp.headers.get("X-Linked-Size")
            etags[name] = {
                "x_linked_etag": (linked or "").strip('"'),
                "x_linked_size": int(linked_size) if linked_size else None,
                "accept_ranges": resp.headers.get("Accept-Ranges"),
            }
            print(f"HEAD {name} size={linked_size} etag={linked}")

    out = {
        "model_id": MODEL,
        "revision": REV,
        "tree": rows,
        "weight_head": etags,
        "license_card": "apache-2.0",
        "sources": {
            "tree_api": url,
            "model_card": f"https://huggingface.co/{MODEL}",
            "project": "https://allenai.org/olmo",
        },
    }
    root = Path(__file__).resolve().parents[1] / "docs" / "engines"
    target = root / "A10_3_OFFICIAL_ARTIFACTS.json"
    target.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"WROTE {target}")


if __name__ == "__main__":
    main()
