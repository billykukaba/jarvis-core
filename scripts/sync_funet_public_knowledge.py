#!/usr/bin/env python3
"""Sync FUNET public knowledge into jarvis_core consumable stores.

Source of truth (product): FUNET repo
  - jarvis/knowledge/public/funet_history.json
  - docs/jarvis_bible/public/tome_2_histoire_funet.md

Targets (jarvis_core):
  - data/knowledge/funet_public/*
  - data/knowledge/public/funet_history.json  (runtime loader path)
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

CORE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FUNET = CORE_ROOT.parent / "funet"

SOURCES = (
    (
        Path("jarvis") / "knowledge" / "public" / "funet_history.json",
        (
            Path("data") / "knowledge" / "funet_public" / "funet_history.json",
            Path("data") / "knowledge" / "public" / "funet_history.json",
        ),
    ),
    (
        Path("docs") / "jarvis_bible" / "public" / "tome_2_histoire_funet.md",
        (Path("data") / "knowledge" / "funet_public" / "tome_2_histoire_funet.md",),
    ),
)


def sync(funet_root: Path) -> int:
    if not funet_root.is_dir():
        print(f"FUNET root not found: {funet_root}", file=sys.stderr)
        return 1

    copied = 0
    for rel_src, targets in SOURCES:
        src = funet_root / rel_src
        if not src.is_file():
            print(f"SKIP missing source: {src}", file=sys.stderr)
            continue
        for rel_dst in targets:
            dst = CORE_ROOT / rel_dst
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"OK {src} -> {dst}")
            copied += 1

    print(f"Synced {copied} file(s).")
    return 0 if copied else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--funet-root",
        type=Path,
        default=DEFAULT_FUNET,
        help="Path to FUNET repository (default: sibling ../funet)",
    )
    args = parser.parse_args()
    return sync(args.funet_root.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
