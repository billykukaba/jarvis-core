"""A10.6 — discover ALL agent-like entities in OMNI (no artificial 20-cap).

Sources of truth: AgentOrchestrator, HTTP *_agent modules, domain action agents,
coordinators. Registration ≠ operational collaboration via run_agent.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any

from app.agent_ecosystem.orchestrator import AgentOrchestrator

_APP_ROOT = Path(__file__).resolve().parents[1]

_HTTP_MODULE_DIRS = frozenset(
    {
        "activity_recognition_agent",
        "browser_agent",
        "camera_analysis_agent",
        "docx_reader_agent",
        "emotion_recognition_agent",
        "face_recognition_agent",
        "file_knowledge_extraction_agent",
        "goal_execution_agent",
        "image_understanding_agent",
        "multi_agent_coordinator",
        "news_monitoring_agent",
        "object_detection_agent",
        "object_tracking_agent",
        "ocr_agent",
        "omni_unified_agent_network",
        "pdf_reader_agent",
        "personal_knowledge_base_agent",
        "pose_estimation_agent",
        "project_manager_agent",
        "research_agent",
        "scene_understanding_agent",
        "screen_analysis_agent",
        "speech_to_text_agent",
        "spreadsheet_reader_agent",
        "text_to_speech_agent",
        "vision_agent",
        "website_automation_agent",
    }
)

_DOMAIN_AGENT_FILES = (
    ("chat_action", "app/chat_action/agents.py", "chat_domain"),
    ("fusion_action", "app/fusion_action/agents.py", "fusion_domain"),
    ("discover_action", "app/discover_action/agents.py", "discover_domain"),
)


def _class_names_ending_agent(path: Path) -> list[str]:
    if not path.is_file():
        return []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name.endswith("Agent"):
            names.append(node.name)
    return names


def inventory_orchestrator_agents() -> list[dict[str, Any]]:
    orch = AgentOrchestrator()
    rows: list[dict[str, Any]] = []
    for item in orch.catalog():
        agent_id = str(item.get("agent_id") or item.get("id") or "")
        kind = "super" if agent_id in orch.super_agents else "specialized"
        # Spot-check submit path exists
        runnable = orch.get(agent_id) is not None
        rows.append(
            {
                "id": agent_id,
                "name": str(item.get("name") or agent_id),
                "category": f"orchestrator_{kind}",
                "source": "app/agent_ecosystem",
                "defined": True,
                "registered": True,
                "instantiable": runnable,
                "available": runnable,
                "collaborable_via_run_agent": runnable,
                "level": "orchestrator_runnable" if runnable else "registered_missing",
                "skills": str(item.get("role") or item.get("description") or ""),
            }
        )
    return rows


def inventory_http_module_agents() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for name in sorted(_HTTP_MODULE_DIRS):
        package = _APP_ROOT / name
        has_engine = any(package.glob("*engine*.py")) if package.is_dir() else False
        has_router = (package / "router.py").is_file() if package.is_dir() else False
        level = "module_crud_engine"
        if not package.is_dir():
            level = "missing"
        elif not has_engine:
            level = "module_defined_no_engine"
        rows.append(
            {
                "id": name,
                "name": name,
                "category": "http_module_agent",
                "source": f"app/{name}",
                "defined": package.is_dir(),
                "registered": has_router,
                "instantiable": has_engine,
                "available": has_engine and has_router,
                "collaborable_via_run_agent": False,
                "level": level,
                "skills": "CRUD/record HTTP agent module (not AgentOrchestrator.submit)",
                "note": "Discoverable; execution via module router/engine, not run_agent tool",
            }
        )
    return rows


def inventory_domain_pipeline_agents() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for domain, _rel, category in _DOMAIN_AGENT_FILES:
        path = _APP_ROOT / domain / "agents.py"
        for class_name in _class_names_ending_agent(path):
            agent_id = re.sub(r"(?<!^)(?=[A-Z])", "_", class_name).lower()
            rows.append(
                {
                    "id": agent_id,
                    "class_name": class_name,
                    "name": class_name,
                    "category": category,
                    "source": f"app/{domain}/agents.py",
                    "defined": True,
                    "registered": True,
                    "instantiable": True,
                    "available": True,
                    "collaborable_via_run_agent": False,
                    "level": "domain_pipeline_agent",
                    "skills": f"{domain} pipeline agent class",
                    "note": "Invoked via domain action pipeline, not AgentOrchestrator",
                }
            )
    return rows


def inventory_avatar_media() -> list[dict[str, Any]]:
    """Avatar media is already in orchestrator super_agents; keep explicit note."""
    return []


_INVENTORY_CACHE: dict[str, Any] | None = None


def full_agent_ecosystem_inventory(
    *,
    probe_orchestrator: bool = True,
    force: bool = False,
) -> dict[str, Any]:
    global _INVENTORY_CACHE
    if not force and probe_orchestrator and _INVENTORY_CACHE is not None:
        return dict(_INVENTORY_CACHE)
    orch = inventory_orchestrator_agents() if probe_orchestrator else []
    http = inventory_http_module_agents()
    domain = inventory_domain_pipeline_agents()
    all_rows = orch + http + domain
    by_level: dict[str, int] = {}
    for row in all_rows:
        by_level[row["level"]] = by_level.get(row["level"], 0) + 1
    collaborable = [r for r in all_rows if r.get("collaborable_via_run_agent")]
    body = {
        "total_discovered": len(all_rows),
        "orchestrator_count": len(orch),
        "http_module_count": len(http),
        "domain_pipeline_count": len(domain),
        "collaborable_via_run_agent_count": len(collaborable),
        "by_level": by_level,
        "agents": all_rows,
        "honest_claim": {
            "not_limited_to_20": True,
            "orchestrator_subset_is_20": len(orch) == 20,
            "all_discovered_are_run_agent_collaborable": False,
            "reason": (
                "Only AgentOrchestrator agents accept run_agent/submit. "
                "HTTP modules and domain pipeline agents are real code but use other entry points."
            ),
        },
        "profiles_note": "Personality profiles are not agent processes; see personality.catalog",
    }
    if probe_orchestrator:
        _INVENTORY_CACHE = body
    return dict(body)


def discoverable_for_olmo(*, include_non_run_agent: bool = True) -> list[dict[str, Any]]:
    """Compact catalog for controlled context / list_agents enrichment."""
    inv = full_agent_ecosystem_inventory(probe_orchestrator=True)
    rows = []
    for item in inv["agents"]:
        if not include_non_run_agent and not item.get("collaborable_via_run_agent"):
            continue
        rows.append(
            {
                "id": item["id"],
                "category": item["category"],
                "level": item["level"],
                "collaborable_via_run_agent": bool(item.get("collaborable_via_run_agent")),
                "skills": item.get("skills") or "",
            }
        )
    return rows
