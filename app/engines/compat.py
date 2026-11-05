"""Compatibility markers for Phase A modules A1–A7.

This is an inventory check, not a claim that physical devices were validated.
"""

from __future__ import annotations

from typing import Any


def phase_a_matrix() -> dict[str, Any]:
    rows = [
        {
            "id": "A1",
            "module": "cognitive_super_core",
            "import_path": "app.cognitive_super_core.orchestration",
            "symbol": "CognitiveSuperCore",
            "notes": "cycle cognitif unique",
        },
        {
            "id": "A2",
            "module": "memory",
            "import_path": "app.cognitive_super_core.adapters",
            "symbol": "EngineMemoryPort",
            "notes": "mémoire centrale via port",
        },
        {
            "id": "A3",
            "module": "agent_ecosystem",
            "import_path": "app.agent_ecosystem.orchestrator",
            "symbol": "AgentOrchestrator",
            "notes": "20 agents",
        },
        {
            "id": "A4",
            "module": "personality",
            "import_path": "app.personality.catalog",
            "symbol": "list_profiles",
            "notes": "110 profils",
        },
        {
            "id": "A5",
            "module": "local_senses_and_call",
            "import_path": "app.cognitive_super_core.engines.open_stt",
            "symbol": "engine_status",
            "notes": "adaptateurs voix/vision/appel",
        },
        {
            "id": "A6",
            "module": "social_creative",
            "import_path": "app.social_creative.session",
            "symbol": "assist_turn",
            "notes": "assistance sociale locale",
        },
        {
            "id": "A7",
            "module": "collaboration",
            "import_path": "app.collaboration.session",
            "symbol": "assist_mission",
            "notes": "pont autonomie / HITL",
        },
        {
            "id": "A8",
            "module": "engines",
            "import_path": "app.engines.health",
            "symbol": "health_report",
            "notes": "registre, santé, connecteurs",
        },
    ]
    checked = []
    for row in rows:
        ok = False
        error = ""
        try:
            module = __import__(row["import_path"], fromlist=[row["symbol"]])
            ok = hasattr(module, row["symbol"])
            if not ok:
                error = "symbol_missing"
        except Exception as exc:  # pragma: no cover - defensive
            error = type(exc).__name__
        checked.append({**row, "import_ok": ok, "error": error, "physically_validated": False})
    return {
        "phase": "A",
        "items": checked,
        "all_imports_ok": all(item["import_ok"] for item in checked),
        "physical_device_validation": False,
        "azure_used": False,
    }


def catalog_counts() -> dict[str, Any]:
    from app.agent_ecosystem.orchestrator import AgentOrchestrator
    from app.engines.registry import list_engines
    from app.personality.catalog import list_profiles

    return {
        "agents": len(AgentOrchestrator().catalog()),
        "profiles": len(list_profiles()),
        "logical_engines": len(list_engines()),
        "expected_agents": 20,
        "expected_profiles": 110,
        "expected_logical_engines": 35,
    }
