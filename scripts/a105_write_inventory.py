"""A10.5 — write honest ecosystem inventory JSON (no OLMo load)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from app.foundation_model.ecosystem_inventory import full_inventory

META = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-olmo" / "Olmo-3-7B-Instruct" / "omni_meta"
OUT = META / "a105_ecosystem_inventory.json"
DOCS = Path(__file__).resolve().parents[1] / "docs" / "engines" / "A10_5_ECOSYSTEM_INVENTORY.json"


def main() -> int:
    inv = full_inventory(probe_engines=True)
    META.mkdir(parents=True, exist_ok=True)
    payload = {
        **inv,
        "olmo_connected_cold": False,
        "cycle_integration_validated": False,
        "note": (
            "availability=handler present for local probes; registered_absent engines "
            "remain NOT_CONNECTED. Collaboration proven via A10.5 unittest suite "
            "(injected proposals + real engines/agents/cycle). Real OLMo gated by "
            "OMNI_OLMO_CALL_IN_CYCLE=1."
        ),
    }
    text = json.dumps(payload, indent=2, ensure_ascii=False, default=str)
    OUT.write_text(text, encoding="utf-8")
    DOCS.write_text(text, encoding="utf-8")
    summary = {
        "engines_total": inv["engines_total"],
        "engines_available_handlers": inv["engines_available_handlers"],
        "engines_absent": inv["engines_absent"],
        "agents_total": inv["agents_total"],
        "profiles": inv["profiles"]["count"],
        "all_35_operational": inv["honest_claim"]["all_35_operational"],
        "wrote": [str(OUT), str(DOCS)],
    }
    print(json.dumps(summary, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
