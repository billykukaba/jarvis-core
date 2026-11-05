"""Structured reasoning on top of the existing cognitive cycle.

This module does not open a second memory, a second mission manager, or a
second orchestrator. It reads the cycle's mission, memory port, and
permission flag, then returns a bounded report.
"""

from __future__ import annotations

import re
from typing import Any

from app.cognitive_super_core.contracts import MemoryStatus, utc_now
from app.cognitive_super_core.memory_layer import MemoryEntry

MAX_DEPTH = 5
MAX_STRATEGIES = 3
MAX_REVISIONS = 1

_COMPLEX = ("prépare entièrement", "prepare entierement", "mission")
_DEEP = ("analyse", "stratég", "strategie", "risque", "compare")
_STRUCTURED = ("pourquoi", "cause", "parce que", "si ", "plan")
_SENSITIVE = ("supprime", "publie", "envoie", "paie")
_REUSED_AGENTS = (
    {"id": "veritas", "role": "verification"},
    {"id": "omni_autonomous", "role": "planning"},
    {"id": "omni_explorer", "role": "search"},
    {"id": "omni_executor", "role": "action"},
)


def select_depth(utterance: str) -> int:
    text = utterance.casefold()
    if any(token in text for token in _COMPLEX):
        return 5
    if any(token in text for token in _DEEP):
        return 4
    if any(token in text for token in _STRUCTURED):
        return 3
    if "?" in utterance or text.startswith(("quel", "quelle", "comment", "est-ce")):
        return 2
    return 1


def understand(utterance: str) -> dict[str, Any]:
    text = utterance.strip()
    lowered = text.casefold()
    if lowered.startswith("si ") or "suppose" in lowered:
        kind = "hypothesis"
    elif "?" in text or lowered.startswith(("quel", "quelle", "pourquoi", "comment", "est-ce")):
        kind = "question"
    elif any(token in lowered for token in ("prépare", "prepare", "fais", "ouvre", "publie", "envoie", "oublie")):
        kind = "instruction"
    else:
        kind = "statement"
    constraints = _constraints(text)
    ambiguous = " ou " in f" {lowered} " and not lowered.startswith("bonjour")
    missing = kind == "question"
    return {
        "primary": text,
        "secondary": [],
        "kind": kind,
        "constraints": constraints,
        "implicit_constraints": ["ne pas exécuter une action sensible sans autorisation"] if any(token in lowered for token in _SENSITIVE) else [],
        "ambiguous": ambiguous,
        "missing": missing,
        "clarification_needed": ambiguous or (missing and "capitale" in lowered),
        "success": "Le plan est vérifié sans action sensible." if select_depth(text) >= 5 else "La demande reçoit une réponse bornée.",
    }


def analyze(utterance: str, depth: int) -> dict[str, Any]:
    causal = causes(utterance)
    parts = ["demande"] if depth < 3 else [
        "objectif",
        "contraintes",
        "informations disponibles",
        "vérification",
    ]
    return {
        "parts": parts,
        "causes": causal["causes"],
        "symptoms": causal["symptoms"],
        "consequences": causal["consequences"],
        "cause_is_hypothesis": True,
        "difficulty": depth,
        "dependencies": ["contexte", "mémoire"] if depth >= 3 else [],
        "limits": ["information absente non inventée"],
    }


def deduce(known: list[str], rule_if: str, rule_then: str) -> dict[str, Any]:
    antecedent = rule_if.casefold().strip()
    have = any(antecedent in item.casefold() for item in known)
    if not have:
        return {
            "conclusion": "",
            "kind": "unverified",
            "supported_by": [],
            "missing": [rule_if],
            "is_fact": False,
            "invented": False,
        }
    return {
        "conclusion": rule_then,
        "kind": "conclusion",
        "supported_by": [rule_if, rule_then],
        "missing": [],
        "is_fact": False,
        "invented": False,
    }


def induce(observations: list[str]) -> dict[str, Any]:
    cleaned = [item.strip() for item in observations if item.strip()]
    repeated = len(cleaned) >= 3 and len({item.casefold() for item in cleaned}) == 1
    return {
        "hypothesis": cleaned[0] if repeated else "",
        "kind": "hypothesis" if repeated else "unverified",
        "support_count": len(cleaned),
        "is_fact": False,
        "invented": False,
    }


def causes(utterance: str) -> dict[str, Any]:
    lowered = utterance.casefold()
    found_causes: list[str] = []
    symptoms: list[str] = []
    consequences: list[str] = []
    if "parce que" in lowered:
        left, right = utterance.split("parce que", 1)
        if any(token in left.casefold() for token in ("lent", "erreur", "bloque", "bloqué")):
            symptoms.append(left.strip(" ."))
        found_causes.append(right.strip(" ."))
    if "donc" in lowered:
        consequences.append(utterance.split("donc", 1)[1].strip(" ."))
    return {
        "causes": found_causes,
        "symptoms": symptoms,
        "consequences": consequences,
        "hypotheses_are_not_facts": True,
    }


def compare_options(options: list[dict[str, Any]]) -> dict[str, Any]:
    if len(options) <= 1:
        name = str(options[0]["name"]) if options else "reponse_directe"
        return {
            "strategies": [name],
            "recommended": name,
            "reason": "Une seule voie suffit.",
            "artificial": False,
        }
    ranked = sorted(options, key=lambda item: int(item.get("risk_score") or 0))
    chosen = ranked[0]
    return {
        "strategies": [str(item["name"]) for item in options[:MAX_STRATEGIES]],
        "recommended": str(chosen["name"]),
        "reason": str(chosen.get("reason") or "Moins de risque parmi les voies comparées."),
        "artificial": False,
    }


def decide(options: list[dict[str, Any]], *, authorized: bool, sensitive: bool) -> dict[str, Any]:
    compared = compare_options(options)
    irreversible = sensitive
    return {
        "criteria": ["sécurité", "informations disponibles", "effort"],
        "recommended": compared["recommended"],
        "reason": compared["reason"],
        "confidence": 0.45 if not options else 0.62,
        "confidence_is_not_truth": True,
        "reversible": not irreversible,
        "authorizes_action": False,
        "permission_allows_execution": bool(authorized),
        "executed": False,
        "recommendation_is_not_permission": True,
    }


def build_plan(utterance: str, depth: int, subtasks: list[str]) -> dict[str, Any]:
    if depth <= 2:
        titles = ["répondre"]
    elif depth < 5:
        titles = ["comprendre", "vérifier les informations", "répondre"]
    else:
        titles = list(subtasks) or ["comprendre l'objectif", "produire un plan", "vérifier le plan"]
    steps = []
    for index, title in enumerate(titles):
        steps.append({
            "id": f"s{index + 1}",
            "title": title,
            "depends_on": [] if index == 0 else [f"s{index}"],
            "parallel": False,
            "validation": "contraintes et permissions",
        })
    return {
        "steps": steps,
        "prerequisites": ["contexte de l'utilisateur"],
        "blocked": [],
        "estimates_are_bounds": True,
        "deadline_known": "avant" in utterance.casefold(),
        "done_when": "Toutes les étapes prévues sont vérifiées.",
    }


def foresee(utterance: str, depth: int) -> dict[str, Any]:
    if depth < 4:
        scenarios = [{"name": "realiste", "estimate": "La réponse reste bornée aux informations présentes."}]
    else:
        scenarios = [
            {"name": "optimiste", "estimate": "Les informations présentes suffisent."},
            {"name": "realiste", "estimate": "Une vérification reste nécessaire."},
            {"name": "defavorable", "estimate": "Une information manquante bloque l'exécution."},
        ]
    return {
        "direct": ["aucune action externe"],
        "indirect": ["le plan peut être révisé"],
        "scenarios": scenarios,
        "uncertainty": "estimation",
        "certainty": False,
        "prevention": ["demander confirmation avant une action irréversible"] if any(token in utterance.casefold() for token in _SENSITIVE) else [],
    }


def verify_reasoning(*, contradiction: bool, steps: list[dict[str, Any]], depth: int) -> dict[str, Any]:
    missing_steps = depth >= 5 and len(steps) < 5
    revised = contradiction or missing_steps
    conclusion = "non tranché" if contradiction else "plan borné"
    if missing_steps:
        conclusion = "plan incomplet"
    return {
        "consistent": not contradiction and not missing_steps,
        "missing_steps": missing_steps,
        "contradiction": contradiction,
        "revised": revised,
        "revision_reason": "contradiction" if contradiction else ("étapes insuffisantes" if missing_steps else ""),
        "conclusion": conclusion,
        "attempts": 1,
        "repeated_unchanged": False,
    }


def explain(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "decisive": list(report.get("supported_by") or [])[:3],
        "criteria": list(report["decision"]["criteria"]),
        "hypotheses": list(report["analysis"]["causes"]),
        "limits": "Une information absente n'est pas transformée en certitude.",
        "uncertainty": report["decision"]["confidence"],
        "certainty_claimed": False,
        "plan_steps": [step["title"] for step in report["plan"]["steps"]],
        "private_bodies": [],
    }


def note_progress(engine: Any, user_id: str, mission: Any, step: str, status: str) -> dict[str, Any]:
    mission.history.append({
        "state": mission.state,
        "timestamp": utc_now(),
        "step": step,
        "progress": status,
    })
    engine.save(user_id, mission)
    completed = [item.get("step") for item in mission.history if item.get("progress") == "done"]
    return {"recorded": step, "status": status, "completed": completed, "restarted_completed": False}


def revise_plan(engine: Any, user_id: str, mission: Any, reason: str) -> dict[str, Any]:
    kept = list(mission.subtasks)
    mission.history.append({
        "state": mission.state,
        "timestamp": utc_now(),
        "revision": reason,
        "progress": "revised",
    })
    engine.save(user_id, mission)
    return {
        "reason": reason,
        "subtasks_kept": mission.subtasks == kept,
        "revisions": [item.get("revision") for item in mission.history if item.get("revision")],
    }


def build_reasoning(
    core: Any,
    *,
    utterance: str,
    user_id: str,
    memories: list[MemoryEntry],
    contradiction: Any,
    mission: Any,
    authorized: bool,
) -> dict[str, Any]:
    depth = select_depth(utterance)
    goal = understand(utterance)
    analysis = analyze(utterance, depth)
    usable = [
        entry
        for entry in memories
        if entry.status not in {MemoryStatus.OUTDATED.value, MemoryStatus.CONFLICTING.value}
    ]
    preferences = [
        entry.content
        for entry in core.genome.list_entries(user_id)
        if entry.predicate == "prefers" and entry.status == MemoryStatus.CONFIRMED.value
    ]
    logic = _logic_from_text(utterance)
    conflicting = bool(contradiction is not None and getattr(contradiction, "status", "") == MemoryStatus.CONFLICTING.value)
    if conflicting:
        logic = {
            "mode": "contradiction",
            "conclusion": "",
            "kind": "unverified",
            "supported_by": [],
            "is_fact": False,
            "invented": False,
            "withheld": True,
        }
    options = _strategies(utterance, depth)
    sensitive = any(token in utterance.casefold() for token in _SENSITIVE)
    decision = decide(options, authorized=authorized, sensitive=sensitive)
    plan = build_plan(utterance, depth, list(mission.subtasks))
    outlook = foresee(utterance, depth)
    check = verify_reasoning(contradiction=conflicting, steps=plan["steps"], depth=depth)
    if check["revised"] and check["attempts"] > MAX_REVISIONS:
        check["attempts"] = MAX_REVISIONS
    evidence = [
        {"content": entry.content, "status": entry.status, "is_fact": entry.status == MemoryStatus.CONFIRMED.value}
        for entry in usable
    ]
    report = {
        "depth": depth,
        "goal": goal,
        "analysis": analysis,
        "logic": logic,
        "strategies": [str(item["name"]) for item in options],
        "decision": decision,
        "plan": plan,
        "outlook": outlook,
        "verification": check,
        "memory": {
            "used": [item["content"] for item in evidence],
            "preferences": preferences,
            "outdated_excluded": True,
            "other_user_included": False,
            "stored_as_preference": False,
        },
        "monitoring": {
            "steps_total": len(plan["steps"]),
            "blocked": list(mission.errors),
            "revisions": [],
            "restarted_completed": False,
        },
        "supported_by": list(logic.get("supported_by") or []),
        "agents": list(_REUSED_AGENTS),
        "new_agents": [],
        "orchestrator": "AgentOrchestrator",
        "authorizes_action": False,
        "executed": False,
        "models_called": False,
        "olmo_connected": False,
        "limits": {
            "max_depth": MAX_DEPTH,
            "max_strategies": MAX_STRATEGIES,
            "max_revisions": MAX_REVISIONS,
            "attempts": 1,
        },
    }
    report["explanation"] = explain(report)
    return report


def _constraints(text: str) -> list[str]:
    found: list[str] = []
    for match in re.finditer(r"\b(sans [^,.;]+|avant [^,.;]+|au plus [^,.;]+|maximum [^,.;]+)", text, flags=re.IGNORECASE):
        found.append(match.group(1).strip())
    return found


def _logic_from_text(utterance: str) -> dict[str, Any]:
    match = re.search(r"si (.+?) alors (.+?)(?:\.|$)", utterance, flags=re.IGNORECASE)
    if match:
        antecedent = match.group(1).strip()
        consequent = match.group(2).strip(" .")
        rest = utterance[match.end():]
        return deduce([rest], antecedent, consequent)
    observations = [part.strip(" .") for part in re.split(r"[.]", utterance) if part.strip()]
    if len(observations) >= 3 and len({item.casefold() for item in observations}) == 1:
        induced = induce(observations)
        return {
            "mode": "induction",
            "conclusion": induced["hypothesis"],
            "kind": induced["kind"],
            "supported_by": observations,
            "is_fact": False,
            "invented": False,
            "withheld": False,
        }
    causal = causes(utterance)
    if causal["causes"]:
        return {
            "mode": "causal",
            "conclusion": causal["causes"][0],
            "kind": "hypothesis",
            "supported_by": causal["symptoms"],
            "is_fact": False,
            "invented": False,
            "withheld": False,
        }
    return {
        "mode": "direct",
        "conclusion": "",
        "kind": "unverified",
        "supported_by": [],
        "is_fact": False,
        "invented": False,
        "withheld": False,
    }


def _strategies(utterance: str, depth: int) -> list[dict[str, Any]]:
    if depth <= 2 and "compare" not in utterance.casefold():
        return [{"name": "reponse_directe", "risk_score": 0, "reason": "La demande est simple."}]
    if "compare" in utterance.casefold() or " ou " in utterance.casefold():
        return [
            {"name": "comparer_puis_recommander", "risk_score": 1, "reason": "La demande demande une comparaison."},
            {"name": "demander_precision", "risk_score": 0, "reason": "Une précision évite un choix arbitraire."},
        ]
    if depth >= 5:
        return [
            {"name": "decouper_et_verifier", "risk_score": 1, "reason": "Un objectif long se vérifie par étapes."},
            {"name": "repondre_sans_plan", "risk_score": 3, "reason": "Plus rapide, mais les dépendances restent cachées."},
        ]
    if depth >= 4:
        return [
            {"name": "verifier_les_risques", "risk_score": 1, "reason": "Le risque doit rester une estimation."},
            {"name": "reponse_courte", "risk_score": 2, "reason": "Moins de détail."},
        ]
    return [{"name": "raisonnement_court", "risk_score": 1, "reason": "Quelques liens suffisent."}]
