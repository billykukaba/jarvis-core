"""Writing, calm, performance, rehearsal, and focus plans.

These services prepare guidance. They do not diagnose, treat, or
change the operating system by themselves.
"""

from __future__ import annotations

from typing import Any

from app.agent_ecosystem.agents import GhostwriterAgent
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.contracts import clamp_confidence


def _distance(left: str, right: str) -> int:
    if left == right:
        return 0
    previous = list(range(len(right) + 1))
    for index, left_char in enumerate(left, start=1):
        current = [index]
        for column, right_char in enumerate(right, start=1):
            current.append(
                min(
                    current[column - 1] + 1,
                    previous[column] + 1,
                    previous[column - 1] + (left_char != right_char),
                )
            )
        previous = current
    return previous[-1]


def _insert_request(text: str) -> bool:
    normalized = text.strip().lower().rstrip(".!? ")
    return normalized in {"écris-le", "ecris-le", "écris le", "ecris le"}


def writing_copilot(request: dict[str, Any]) -> dict[str, Any]:
    text = str(request.get("text") or "")
    mode = str(request.get("mode") or "SUGGEST").upper()
    if _insert_request(text):
        mode = "INSERT"
    lexicon = [str(word).lower() for word in request.get("lexicon") or []]
    suggestions = []
    for token in text.split():
        key = token.strip(".,!?").lower()
        if not key or not lexicon:
            continue
        match = min(lexicon, key=lambda word: _distance(key, word))
        if match != key and _distance(key, match) <= 2:
            suggestions.append({"from": token, "to": match})
    issues = []
    if "  " in text:
        issues.append("double_space")
    draft = text
    if mode == "SUGGEST":
        draft = GhostwriterAgent().handle(
            AgentTask(
                agent_id="omni_ghostwriter",
                objective=text or "Suggestion.",
                context={"mode": "suggestion", "style": request.get("style") or {}},
            )
        )["result"]["draft"]
    authorized = bool(request.get("insert_authorized"))
    applied = False
    client_action = None
    if mode in {"INSERT", "REPLACE"}:
        client_action = mode.lower()
        if not authorized:
            return {
                "mode": mode,
                "status": "BLOCKED",
                "reason": "writing_insert_permission_required",
                "applied": False,
                "suggestions": suggestions,
                "grammar_engine": "not_connected",
            }
    return {
        "mode": mode,
        "status": "PREPARED",
        "text": draft,
        "issues": issues,
        "suggestions": suggestions,
        "applied": applied,
        "client_action": client_action,
        "cursor": "next" if client_action else None,
        "grammar_engine": "not_connected",
        "certain": False,
    }


def calm_plan(request: dict[str, Any]) -> dict[str, Any]:
    situation = str(request.get("situation") or "moment important")
    return {
        "situation": situation,
        "steps": [
            {"phase": "inhale", "seconds": 4},
            {"phase": "hold", "seconds": 4},
            {"phase": "exhale", "seconds": 6},
        ],
        "voice": "calm",
        "music": "available_if_authorized" if request.get("music_authorized") else "not_started",
        "advice": f"Avant {situation}, une respiration courte suffit. Aucun soin n'est proposé.",
        "medical_treatment": False,
        "certain": False,
    }


def performance_plan(request: dict[str, Any]) -> dict[str, Any]:
    points = [str(item) for item in request.get("points") or []]
    return {
        "situation": request.get("situation") or "présentation",
        "prepare": points or ["objectif", "trois idées", "conclusion"],
        "timing_minutes": request.get("timing_minutes"),
        "suggest_slower": bool(request.get("suggest_slower")),
        "breath": calm_plan({"situation": request.get("situation") or "performance"})["steps"],
        "executed": False,
        "medical_diagnosis": False,
    }


def rehearsal(request: dict[str, Any]) -> dict[str, Any]:
    scenario = str(request.get("scenario") or "entretien")
    roles = {
        "entretien": "recruteur",
        "appel": "interlocuteur",
        "réunion": "participant",
        "reunion": "participant",
        "présentation": "auditoire",
        "presentation": "auditoire",
        "live": "public",
        "conversation difficile": "interlocuteur",
    }
    turns = [str(item) for item in request.get("user_turns") or []]
    words = sum(len(turn.split()) for turn in turns)
    clarity = clamp_confidence(0.35 + min(words, 40) / 100)
    return {
        "scenario": scenario,
        "role": roles.get(scenario, "interlocuteur"),
        "prompt": f"Simulons un {scenario}. Je joue le rôle indiqué, sans jugement clinique.",
        "review": {
            "clarity": clarity,
            "pace": "unknown" if not turns else "estimé sur la longueur des réponses",
            "structure": "introduite" if words >= 12 else "courte",
            "improve": [] if words >= 12 else ["Ajouter un exemple concret."],
        },
        "psychological_diagnosis": False,
        "certain": False,
    }


def focus_shield(request: dict[str, Any], *, allowed: bool) -> dict[str, Any]:
    active = bool(request.get("active", True))
    return {
        "active": active and allowed,
        "requested": active,
        "permission": "GRANTED" if allowed else "not_granted",
        "notifications": "summary_only" if active and allowed else "unchanged",
        "silent_mode_requested": active and allowed,
        "os_applied": False,
        "reason": None if allowed else "os_permission_required",
        "summary": list(request.get("pending_events") or []),
    }
