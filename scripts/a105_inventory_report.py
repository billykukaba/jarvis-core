"""A10.5 — write honest engine/agent inventory JSON (probes real handlers)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.foundation_model.ecosystem_inventory import full_inventory  # noqa: E402

OUT = (
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "omni-olmo"
    / "Olmo-3-7B-Instruct"
    / "omni_meta"
    / "a105_ecosystem_inventory.json"
)


def main() -> int:
    inv = full_inventory(probe_engines=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(inv, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    summary = {
        "engines_total": inv["engines_total"],
        "engines_available_handlers": inv["engines_available_handlers"],
        "engines_absent": inv["engines_absent"],
        "agents_total": inv["agents_total"],
        "profiles": inv["profiles"]["count"],
        "all_35_operational": inv["honest_claim"]["all_35_operational"],
        "wrote": str(OUT),
    }
    print(json.dumps(summary, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
