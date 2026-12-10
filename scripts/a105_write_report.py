"""Write A10.5 inventory + collaboration smoke report under model omni_meta (no weight download)."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.orchestration import CognitiveSuperCore
from app.foundation_model.collaboration import assist_collaborative, collaborate
from app.foundation_model.ecosystem_inventory import full_inventory
from app.foundation_model.runtime import default_model_root
from app.memory.memory_engine import MemoryEngine


def main() -> int:
    started = time.perf_counter()
    root = Path(default_model_root())
    meta = root / "omni_meta"
    meta.mkdir(parents=True, exist_ok=True)

    inv = full_inventory(probe_engines=True)
    (meta / "a105_ecosystem_inventory.json").write_text(
        json.dumps(inv, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    smoke = collaborate(
        "a105_report",
        "collaboration smoke",
        proposed_tools=[
            {"name": "run_engine", "arguments": {"engine_id": "intent", "text": "bonjour"}},
            {
                "name": "run_agent",
                "arguments": {
                    "agent_id": "omni_listener",
                    "objective": "corrige bonjourr",
                    "context": {"transcript": "bonjourr", "lexicon": ["bonjour"]},
                },
            },
            {
                "name": "funet_action_propose",
                "arguments": {"action": "publie le message"},
            },
            {"name": "run_engine", "arguments": {"engine_id": "search", "text": "olmo"}},
        ],
        call_olmo=False,
        grants=[],
        confirm=False,
    )

    import tempfile

    mem_root = Path(tempfile.mkdtemp())
    core = CognitiveSuperCore(memory=EngineMemoryPort(MemoryEngine(mem_root / "m.json")))
    cycle = assist_collaborative(
        core,
        "a105_report",
        "demande collaborative olmo",
        proposed_tools=[
            {"name": "run_engine", "arguments": {"engine_id": "permission", "text": "prépare"}},
        ],
        call_olmo=False,
    )

    report = {
        "phase": "A10.5",
        "elapsed_ms": int((time.perf_counter() - started) * 1000),
        "olmo_connected": False,
        "models_called": False,
        "cycle_integration_validated": bool(cycle.get("cycle_integration_validated")),
        "collaboration_mode": "injected_proposals_real_execution",
        "real_olmo_in_report": False,
        "omni_olmo_call_in_cycle": os.environ.get("OMNI_OLMO_CALL_IN_CYCLE", ""),
        "engines_total": inv["engines_total"],
        "engines_available_handlers": inv["engines_available_handlers"],
        "engines_absent": inv["engines_absent"],
        "agents_total": inv["agents_total"],
        "profiles": inv["profiles"],
        "honest_claim": inv["honest_claim"],
        "smoke_metrics": smoke.get("collaboration", {}).get("metrics"),
        "cycle_metrics": (cycle.get("collaboration") or {}).get("metrics"),
        "smoke_cycle_integration_validated": bool(smoke.get("cycle_integration_validated")),
        "files": {
            "inventory": str(meta / "a105_ecosystem_inventory.json"),
            "report": str(meta / "a105_final_report.json"),
        },
        "remaining_for_a10_6": [
            "Production hardening of collaborative reinterpret loop with real OLMo under RAM budget",
            "Wire FUNET HITL bridge for funet_action_propose (FUNET side — out of omni-core scope)",
            "Optional GGUF / faster load path if validated",
            "Do not start A10.6 without human validation of this report",
        ],
    }
    (meta / "a105_final_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
