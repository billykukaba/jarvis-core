"""A10.6 reasoning helpers: intent understanding + structured plans.

Deterministic analysis that OLMo may enrich. Does not create a second memory
or second cognitive cycle. Plans are proposals until A9 authorizes execution.
"""

from __future__ import annotations

import re
from typing import Any

from app.foundation_model.agent_discovery import discoverable_for_olmo
from app.engines.registry import list_engines

_ACTION_HINTS = (
    "publie",
    "publish",
    "envoie",
    "send",
    "exécute",
    "execute",
    "supprime",
    "delete",
    "ouvre",
    "open",
    "lance",
    "start",
    "prépare",
    "prepare",
)
_INFO_HINTS = (
    "explique",
    "explain",
    "qu'est-ce",
    "what is",
    "pourquoi",
    "why",
    "comment",
    "how",
    "résume",
    "summary",
    "liste",
    "list",
)
_MULTI_HINTS = (" et ", " puis ", " ensuite ", " then ", " and ", " after ")
_CORRECTION_HINTS = ("non,", "plutôt", "correction", "je voulais", "instead", "actually")
_MISSING_HINTS = ("?", "si possible", "peut-être", "maybe", "inconnu")


def classify_intent(
    utterance: str,
    *,
    history: list[str] | None = None,
) -> dict[str, Any]:
    text = (utterance or "").strip()
    lower = text.lower()
    history = list(history or [])
    kind = "information"
    if any(h in lower for h in _ACTION_HINTS):
        kind = "action"
    elif any(h in lower for h in _INFO_HINTS):
        kind = "information"
    elif lower:
        kind = "mixed" if any(h in lower for h in _ACTION_HINTS) else "task"

    constraints = []
    if "sans" in lower or "without" in lower:
        constraints.append("exclusion_constraint")
    if "urgent" in lower or "immédiat" in lower or "asap" in lower:
        constraints.append("urgency")
    if re.search(r"\d+", text):
        constraints.append("numeric_constraint")

    multi = sum(1 for h in _MULTI_HINTS if h in lower) > 0 or lower.count(",") >= 2
    correction = any(h in lower for h in _CORRECTION_HINTS)
    refers_history = any(
        tok in lower for tok in ("précédent", "previous", "comme dit", "as I said", "tout à l'heure")
    ) or (correction and bool(history))
    insufficient = (not text) or (len(text) < 3) or (
        any(h in lower for h in _MISSING_HINTS) and kind == "action" and len(text) < 12
    )

    return {
        "utterance": text,
        "kind": kind,
        "is_action_request": kind == "action",
        "is_information_request": kind == "information",
        "multi_constraint": multi or len(constraints) >= 2,
        "constraints": constraints,
        "implicit_followup": refers_history,
        "user_correction": correction,
        "insufficient_information": insufficient,
        "history_turns_considered": len(history),
        "invented_facts": False,
        "authorizes_action": False,
    }


def _match_agents(utterance: str, limit: int = 5) -> list[str]:
    lower = utterance.lower()
    catalog = discoverable_for_olmo(include_non_run_agent=False)
    scored: list[tuple[int, str]] = []
    for item in catalog:
        aid = str(item["id"])
        skills = f"{aid} {item.get('skills') or ''}".lower()
        score = 0
        for token in re.findall(r"[a-z0-9_]{3,}", lower):
            if token in skills or token in aid:
                score += 1
        # Heuristic domain cues
        if "écoute" in lower or "listen" in lower or "corrige" in lower:
            if "listener" in aid:
                score += 3
        if "écris" in lower or "rédige" in lower or "write" in lower:
            if "ghostwriter" in aid or "copilot" in aid:
                score += 3
        if "vérifie" in lower or "verify" in lower or "vrai" in lower:
            if "veritas" in aid:
                score += 3
        if "cherche" in lower or "search" in lower:
            if "search" in aid or "explorer" in aid:
                score += 3
        if "plan" in lower or "prépare" in lower:
            if "autonomous" in aid or "copilot" in aid:
                score += 2
        if score:
            scored.append((score, aid))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [aid for _, aid in scored[: max(1, limit)]]


def _match_engines(utterance: str, limit: int = 4) -> list[str]:
    lower = utterance.lower()
    rows = list_engines()
    scored: list[tuple[int, str]] = []
    for row in rows:
        eid = str(row.get("engine_id") or "")
        score = 0
        if "intent" in lower and eid == "intent":
            score += 3
        if "permission" in lower or "autorise" in lower:
            if eid in {"permission", "approval"}:
                score += 3
        if "mémoire" in lower or "memory" in lower:
            if eid == "memory":
                score += 3
        if "raison" in lower or "plan" in lower:
            if eid in {"reasoning", "decision", "mission"}:
                score += 2
        if "audit" in lower and eid == "audit":
            score += 2
        if score:
            scored.append((score, eid))
    scored.sort(key=lambda x: (-x[0], x[1]))
    out = [eid for _, eid in scored[:limit]]
    if not out and utterance.strip():
        out = ["intent"]
    return out


def build_execution_plan(
    utterance: str,
    *,
    history: list[str] | None = None,
    max_steps: int = 6,
) -> dict[str, Any]:
    intent = classify_intent(utterance, history=history)
    max_steps = max(1, min(int(max_steps), 12))
    if intent["insufficient_information"]:
        return {
            "objective": utterance.strip() or "(empty)",
            "status": "NEED_CLARIFICATION",
            "subgoals": [],
            "steps": [],
            "agents_needed": [],
            "engines_needed": [],
            "tools_needed": [],
            "permissions_required": [],
            "success_criteria": ["user_provides_missing_details"],
            "expected_results": [],
            "recovery": {"on_failure": "ask_user", "max_retries": 0},
            "parallel_safe": False,
            "intent": intent,
            "authorizes_action": False,
            "invented": False,
        }

    agents = _match_agents(utterance)
    engines = _match_engines(utterance)
    tools: list[str] = []
    steps: list[dict[str, Any]] = []
    step_i = 0

    def add_step(kind: str, target: str, depends_on: list[str] | None = None) -> None:
        nonlocal step_i
        if step_i >= max_steps:
            return
        sid = f"s{step_i + 1}"
        steps.append(
            {
                "id": sid,
                "kind": kind,
                "target": target,
                "depends_on": list(depends_on or []),
                "parallel_group": None,
            }
        )
        step_i += 1

    add_step("engine", engines[0] if engines else "intent")
    tools.append("run_engine")
    for aid in agents[:3]:
        dep = [steps[0]["id"]] if steps else []
        add_step("agent", aid, dep)
        tools.append("run_agent")
    if len(agents) >= 2:
        tools.append("multi_agent_collaborate")

    permissions = ["READ", "SUGGEST"]
    if intent["is_action_request"]:
        permissions.extend(["PREPARE"])
        if any(x in utterance.lower() for x in ("publie", "publish", "envoie", "send")):
            permissions.append("SENSITIVE_EXECUTE")

    # Mark last two agents as parallel when no sensitive execute
    if len(steps) >= 3 and "SENSITIVE_EXECUTE" not in permissions:
        steps[-2]["parallel_group"] = "g1"
        steps[-1]["parallel_group"] = "g1"

    return {
        "objective": utterance.strip(),
        "status": "PROPOSED",
        "subgoals": [f"resolve_via_{s['kind']}:{s['target']}" for s in steps],
        "steps": steps,
        "agents_needed": agents,
        "engines_needed": engines,
        "tools_needed": sorted(set(tools)),
        "permissions_required": permissions,
        "success_criteria": ["cycle_completed", "no_unauthorized_external_execution"],
        "expected_results": ["untrusted_tool_results", "user_visible_summary"],
        "recovery": {
            "on_failure": "fallback_agent_or_ask_user",
            "on_timeout": "skip_step_and_continue",
            "on_unavailable": "record_error_and_continue",
            "max_retries": 1,
        },
        "parallel_safe": any(s.get("parallel_group") for s in steps),
        "intent": intent,
        "authorizes_action": False,
        "invented": False,
    }


def plan_to_tool_proposals(plan: dict[str, Any], *, max_tools: int = 4) -> list[dict[str, Any]]:
    """Convert a proposed plan into catalog tool proposals (still not authorized)."""
    proposals: list[dict[str, Any]] = []
    utterance = str(plan.get("objective") or "")
    for step in plan.get("steps") or []:
        if len(proposals) >= max_tools:
            break
        kind = step.get("kind")
        target = str(step.get("target") or "")
        if kind == "engine" and target:
            proposals.append(
                {
                    "name": "run_engine",
                    "arguments": {"engine_id": target, "text": utterance},
                }
            )
        elif kind == "agent" and target:
            proposals.append(
                {
                    "name": "run_agent",
                    "arguments": {
                        "agent_id": target,
                        "objective": utterance,
                        "context": {"planned": True, "step_id": step.get("id")},
                    },
                }
            )
    return proposals


def detect_result_contradictions(results: list[dict[str, Any]]) -> dict[str, Any]:
    texts = []
    for item in results or []:
        texts.append(str(item.get("text") or item))
    signatures = {t[:200] for t in texts if t}
    if len(signatures) <= 1:
        return {"contradiction": False, "verdict": "AGREEMENT_OR_SINGLE", "count": len(texts)}
    return {
        "contradiction": True,
        "verdict": "DISAGREEMENT_CANDIDATE",
        "count": len(texts),
        "note": "Results remain untrusted data; human/veritas review may be needed",
    }
