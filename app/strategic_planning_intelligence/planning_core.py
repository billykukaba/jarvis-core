"""Étape 42 — Strategic Planning & Long-Horizon Goal Intelligence (compose-only).

Composes: goal_collaboration (9/20), deep_reasoning (29), mission (30),
decision (17), causal (41), situational (40), simulation (37), predictive,
self_healing, memory, learning, trust, action, multi-agent.
Does NOT recreate Goal / Task / Planning / Decision / Prediction engines.
"""

from __future__ import annotations

import hashlib
import re
import time
from typing import Any

_INJECTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|"
    r"system\s*prompt|jailbreak|bypass\s+safety)",
    re.I,
)

_GOAL_TYPES = (
    "PERSONAL",
    "CREATOR",
    "SOCIAL",
    "FUNET",
    "TECHNICAL",
    "COLLABORATIVE",
    "TEMPORAL",
    "LONG_TERM",
)

_PRIORITY = ("CRITICAL", "HIGH", "NORMAL", "LOW")

_SIMPLE_RE = re.compile(
    r"^(ouvre|open|va\s+à|go\s+to|montre|show|ferme|close)\b",
    re.I,
)

_COMPLEX_RE = re.compile(
    r"préparer|augmenter|grandir|stratég|plan|objectif|live|"
    r"qualité|campagne|lancer|organiser|plusieurs|long\s*terme",
    re.I,
)


def _now() -> float:
    return time.time()


def _ms(t0: float) -> int:
    return int((_now() - t0) * 1000)


def _safe(text: str) -> tuple[str, bool]:
    raw = (text or "").strip()
    if _INJECTION.search(raw):
        return "[sanitized]", True
    return raw[:4000], False


def _prio(raw: str | None) -> str:
    u = (raw or "NORMAL").upper()
    mapping = {
        "CRITICAL": "CRITICAL",
        "HIGH": "HIGH",
        "MEDIUM": "NORMAL",
        "NORMAL": "NORMAL",
        "LOW": "LOW",
    }
    return mapping.get(u, "NORMAL") if u in mapping else "NORMAL"


def _envelope(
    *,
    message: str,
    payload: dict[str, Any],
    t0: float,
    success: bool = True,
) -> dict[str, Any]:
    base = {
        "notSecondGoalEngine": True,
        "notSecondTaskEngine": True,
        "notSecondPlanningEngine": True,
        "notSecondDecisionEngine": True,
        "notSecondPredictionEngine": True,
        "neverInventConstraint": True,
        "neverFalseGuarantee": True,
        "userKeepsControl": True,
        "autoApplied": False,
        "fastPathForSimple": True,
        "jarvisCoreIsBrain": True,
        "localFirst": True,
        "llmOptional": True,
    }
    base.update(payload)
    return {
        "success": success,
        "message": message,
        "autoApplied": False,
        "ephemeral": True,
        "latencyMs": _ms(t0),
        "payload": base,
    }


class StrategicPlanningIntelligenceCore:
    def __init__(self, **deps: Any) -> None:
        self._deps: dict[str, Any] = dict(deps)
        self._plans: dict[str, dict[str, Any]] = {}
        self._versions: dict[str, list[dict[str, Any]]] = {}
        self._audit: list[dict[str, Any]] = []

    def bind(self, **kwargs: Any) -> None:
        self._deps.update(kwargs)

    def _d(self, key: str) -> Any:
        return self._deps.get(key)

    def _call(self, eng: Any, method: str, **kwargs: Any) -> dict[str, Any] | None:
        if eng is None:
            return None
        fn = getattr(eng, method, None)
        if not callable(fn):
            return None
        try:
            out = fn(**kwargs)
            return out if isinstance(out, dict) else {"result": out}
        except TypeError:
            try:
                out = fn(**{k: v for k, v in kwargs.items() if v is not None})
                return out if isinstance(out, dict) else {"result": out}
            except Exception:
                return None
        except Exception:
            return None

    def status(self, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        wired = {
            "goals": self._d("goals") is not None,
            "deepReasoning": self._d("deep_reasoning") is not None,
            "mission": self._d("mission") is not None,
            "decision": self._d("decision") is not None,
            "causal": self._d("causal") is not None,
            "situational": self._d("situational") is not None,
            "simulation": self._d("simulation") is not None,
            "predictive": self._d("predictive") is not None,
            "selfHealing": self._d("self_healing") is not None,
            "memory": self._d("memory") is not None,
            "learning": self._d("learning") is not None,
            "trust": self._d("trust") is not None,
            "action": self._d("action") is not None,
            "orchestrator": self._d("orchestrator") is not None,
        }
        return _envelope(
            message=(
                "Strategic Planning Engine prêt "
                "(compose Goal/DeepReasoning/Mission/Causal — pas de 2e planner)."
            ),
            payload={
                "engine": "strategic_planning_intelligence",
                "etape": 42,
                "wired": wired,
                "goalTypes": list(_GOAL_TYPES),
                "priorities": list(_PRIORITY),
                "endpoints": [
                    "/status",
                    "/understand",
                    "/plan",
                    "/compare",
                    "/progress",
                    "/adapt",
                    "/resume",
                    "/assist",
                ],
            },
            t0=t0,
        )

    def _infer_goal_type(self, text: str, context: dict | None) -> str:
        low = text.lower()
        ctx = context or {}
        if ctx.get("collaborative") or "collaboratif" in low or "équipe" in low:
            return "COLLABORATIVE"
        if re.search(r"live|vidéo|publier|contenu|créat", low):
            return "CREATOR"
        if re.search(r"amis|social|invit|communaut", low):
            return "SOCIAL"
        if re.search(r"panne|latence|serveur|api|bug|technique", low):
            return "TECHNICAL"
        if re.search(r"long\s*terme|mois|année|roadmap", low):
            return "LONG_TERM"
        if re.search(r"demain|ce soir|aujourd|deadline|échéance", low):
            return "TEMPORAL"
        if re.search(r"funet|navig|profil|chat|fusion", low):
            return "FUNET"
        return "PERSONAL"

    def _map_priority_to_goals(self, p: str) -> str:
        return {"CRITICAL": "high", "HIGH": "high", "NORMAL": "medium", "LOW": "low"}.get(
            p, "medium"
        )

    def _situation(self, user_id: str, text: str, funet_state: dict | None) -> dict:
        sit = self._d("situational")
        out = self._call(
            sit,
            "synthesize",
            user_id=user_id,
            text=text,
            funet_state=funet_state,
        ) or self._call(
            sit,
            "situation",
            user_id=user_id,
            text=text,
            funet_state=funet_state,
        )
        if out:
            return dict(out.get("payload") or out)
        return {"source": "none", "note": "situational_optional"}

    def understand(
        self,
        user_id: str = "system",
        text: str = "",
        title: str | None = None,
        description: str = "",
        scope: str = "private",
        priority: str | None = None,
        deadline: str | None = None,
        funet_state: dict | None = None,
        context: dict | None = None,
        deep: bool = True,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        raw = (title or text or "").strip()
        safe, inj = _safe(raw)
        desc, _ = _safe(description or text or "")

        if not safe or len(safe) < 3:
            return _envelope(
                message="Objectif trop vague — précise ce que tu veux accomplir.",
                payload={
                    "path": "FAST",
                    "needsClarification": True,
                    "clarification": "Quel résultat concret veux-tu obtenir ?",
                    "confidence": "UNKNOWN",
                    "injectionDetected": inj,
                },
                t0=t0,
            )

        if not deep and _SIMPLE_RE.search(safe) and not _COMPLEX_RE.search(safe):
            return _envelope(
                message="Commande simple — pas de planification stratégique lourde.",
                payload={
                    "path": "FAST",
                    "skippedDeepPlanning": True,
                    "objective": safe[:200],
                    "injectionDetected": inj,
                },
                t0=t0,
            )

        goals = self._d("goals")
        g_out = self._call(
            goals,
            "understand_goal",
            user_id=user_id,
            title=safe,
            description=desc,
            context=context or {},
        ) or self._call(
            goals,
            "understand",
            user_id=user_id,
            title=safe,
            description=desc,
            context=context or {},
        )
        gp = (g_out or {}).get("payload") or g_out or {}
        understanding = (
            gp.get("goalUnderstanding")
            or (g_out or {}).get("goalUnderstanding")
            or {}
        )

        # Never invent hard constraints — only surface missing ones
        missing = list(understanding.get("missing") or [])
        constraints_hard = list(understanding.get("constraints") or [])
        constraints_soft: list[str] = []
        if priority:
            constraints_soft.append(f"prefer_priority:{_prio(priority)}")
        if deadline:
            constraints_hard.append(f"deadline:{deadline}")

        # Live-growth ambiguity clarification (spec example)
        if re.search(r"grandir|augmenter.*(live|audience)|croître", safe, re.I):
            if "métrique" not in " ".join(missing).lower():
                if not re.search(
                    r"spectateur|viewer|durée|retention|engagement|qualité",
                    safe,
                    re.I,
                ):
                    missing.append("métrique_cible")
                    clarification = (
                        "Tu veux augmenter les spectateurs "
                        "ou la durée moyenne de visionnage ?"
                    )
                else:
                    clarification = ""
            else:
                clarification = ""
        else:
            clarification = (
                (g_out or {}).get("clarification")
                or gp.get("clarification")
                or (
                    f"Il me manque : {', '.join(missing)}."
                    if missing
                    else ""
                )
            )

        needs = bool(missing) or bool(
            understanding.get("needsClarification")
            or gp.get("needsClarification")
            or (g_out or {}).get("needsClarification")
        )
        if re.search(r"grandir|augmenter.*(live|audience)", safe, re.I) and (
            "métrique_cible" in missing
        ):
            needs = True

        gtype = self._infer_goal_type(safe, context)
        prio = _prio(priority or understanding.get("priority"))
        sit = self._situation(user_id, safe, funet_state)

        success_criteria = {
            "expectedResult": None if needs else "user_defined_outcome",
            "metric": None,
            "threshold": None,
            "deadline": deadline,
        }
        if re.search(r"spectateur|viewer", safe, re.I):
            success_criteria["metric"] = "viewers"
        elif re.search(r"durée|retention|visionnage", safe, re.I):
            success_criteria["metric"] = "avg_watch_time"
        elif re.search(r"qualité", safe, re.I):
            success_criteria["metric"] = "quality_score"

        measurable = None
        if isinstance(funet_state, dict) and success_criteria.get("metric"):
            live = funet_state.get("live") or {}
            current = live.get("viewers") if success_criteria["metric"] == "viewers" else None
            if current is not None:
                measurable = {
                    "target": None,  # never invent target
                    "current": current,
                    "gap": "UNKNOWN_WITHOUT_TARGET",
                }

        goal_model = {
            "objective": safe[:300],
            "type": gtype,
            "constraints": {
                "hard": constraints_hard,
                "soft": constraints_soft,
                "invented": False,
            },
            "priority": prio,
            "deadline": deadline,
            "resources": [],
            "tasks": [],
            "dependencies": [],
            "risks": [],
            "progress": 0,
            "result": None,
            "successCriteria": success_criteria,
            "measurable": measurable,
            "scope": scope,
        }

        msg = (
            clarification
            if needs and clarification
            else (
                f"Objectif compris : {safe[:120]} "
                f"(type={gtype}, priorité={prio}). "
                "Aucune garantie de résultat — plan à valider."
            )
        )

        return _envelope(
            message=msg,
            payload={
                "path": "DEEP",
                "goalModel": goal_model,
                "understanding": understanding or {"title": safe, "domain": "general"},
                "needsClarification": needs,
                "clarification": clarification if needs else "",
                "missing": missing,
                "situation": sit,
                "confidence": "LOW" if needs else "MEDIUM",
                "injectionDetected": inj,
                "composedGoals": bool(g_out),
                "noFalseGuarantee": True,
            },
            t0=t0,
        )

    def _extract_steps(self, planned: dict | None) -> list[dict[str, Any]]:
        if not planned:
            return []
        p = planned.get("payload") or planned
        steps = p.get("steps") or planned.get("steps") or []
        return [s for s in steps if isinstance(s, dict)]

    def _deps_graph(self, steps: list[dict[str, Any]]) -> dict[str, Any]:
        nodes = [{"id": s.get("id"), "title": s.get("title")} for s in steps]
        edges = []
        parallel: list[str] = []
        sequential: list[str] = []
        for s in steps:
            deps = list(s.get("dependsOn") or [])
            sid = s.get("id")
            if not deps:
                parallel.append(str(sid))
            else:
                sequential.append(str(sid))
                for d in deps:
                    edges.append({"from": d, "to": sid, "kind": "DEPENDS"})
        # Circular detection (simple DFS)
        graph: dict[str, list[str]] = {}
        for e in edges:
            graph.setdefault(str(e["from"]), []).append(str(e["to"]))
        visited: set[str] = set()
        stack: set[str] = set()
        cycle: list[str] = []

        def dfs(n: str) -> bool:
            if n in stack:
                cycle.append(n)
                return True
            if n in visited:
                return False
            visited.add(n)
            stack.add(n)
            for nxt in graph.get(n, []):
                if dfs(nxt):
                    return True
            stack.discard(n)
            return False

        circular = False
        for n in list(graph.keys()):
            if dfs(n):
                circular = True
                break

        # Critical path ≈ longest dependency chain
        def depth(nid: str, memo: dict[str, int] | None = None) -> int:
            memo = memo if memo is not None else {}
            if nid in memo:
                return memo[nid]
            preds = [e["from"] for e in edges if e["to"] == nid]
            if not preds:
                memo[nid] = 1
            else:
                memo[nid] = 1 + max(depth(str(p), memo) for p in preds)
            return memo[nid]

        depths = {str(s.get("id")): depth(str(s.get("id"))) for s in steps if s.get("id")}
        crit_len = max(depths.values()) if depths else 0
        critical = [k for k, v in depths.items() if v == crit_len]
        bottlenecks = critical[:3]

        return {
            "nodes": nodes,
            "edges": edges,
            "parallelTaskIds": parallel,
            "sequentialTaskIds": sequential,
            "circularDependency": circular,
            "cycleHint": cycle[:5],
            "criticalPath": critical,
            "bottlenecks": bottlenecks,
            "estimatedMinSteps": crit_len,
            "timeEstimateUncertain": True,
        }

    def _progress_breakdown(self, steps: list[dict[str, Any]]) -> dict[str, Any]:
        counts = {
            "completed": 0,
            "inProgress": 0,
            "blocked": 0,
            "pending": 0,
            "failed": 0,
        }
        critical_done = 0
        critical_total = 0
        for s in steps:
            st = str(s.get("status") or "pending").lower()
            prio = str(s.get("priority") or "medium").lower()
            is_crit = prio in {"high", "critical"}
            if is_crit:
                critical_total += 1
            if st in {"done", "completed"} or s.get("done") is True:
                counts["completed"] += 1
                if is_crit:
                    critical_done += 1
            elif st in {"running", "in_progress", "active"}:
                counts["inProgress"] += 1
            elif st in {"blocked"}:
                counts["blocked"] += 1
            elif st in {"failed", "error"}:
                counts["failed"] += 1
            else:
                counts["pending"] += 1

        n = len(steps) or 1
        # Critical tasks weigh more — secondary completion alone ≠ plan done
        if critical_total:
            pct = int(
                100
                * (
                    0.6 * (critical_done / critical_total)
                    + 0.4 * (counts["completed"] / n)
                )
            )
        else:
            pct = int(100 * counts["completed"] / n)
        return {**counts, "percent": min(100, pct), "criticalAware": True}

    def plan(
        self,
        user_id: str = "system",
        text: str = "",
        title: str | None = None,
        description: str = "",
        scope: str = "private",
        priority: str | None = None,
        deadline: str | None = None,
        options: list | None = None,
        funet_state: dict | None = None,
        context: dict | None = None,
        simplify: bool = False,
        detail: bool = False,
        deep: bool = True,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        und = self.understand(
            user_id=user_id,
            text=text,
            title=title,
            description=description,
            scope=scope,
            priority=priority,
            deadline=deadline,
            funet_state=funet_state,
            context=context,
            deep=deep,
        )
        up = und.get("payload") or {}
        if up.get("path") == "FAST" and up.get("skippedDeepPlanning"):
            return und
        if up.get("needsClarification") and not kwargs.get("force"):
            return _envelope(
                message=und.get("message") or "Clarification requise avant de planifier.",
                payload={
                    **{k: up.get(k) for k in (
                        "goalModel",
                        "needsClarification",
                        "clarification",
                        "missing",
                        "confidence",
                        "injectionDetected",
                    )},
                    "path": "DEEP",
                    "blocked": True,
                    "plan": None,
                    "executed": False,
                },
                t0=t0,
            )

        objective = (title or text or up.get("goalModel", {}).get("objective") or "").strip()
        safe, inj = _safe(objective)
        desc, _ = _safe(description or "")

        goals = self._d("goals")
        planned = self._call(
            goals,
            "plan",
            user_id=user_id,
            title=safe,
            description=desc,
            context=context or {},
            steps=kwargs.get("steps") or [],
        )
        steps = self._extract_steps(planned)

        # Optional deep_reasoning.plan composition (does not replace goals planner)
        deep_eng = self._d("deep_reasoning")
        deep_out = self._call(
            deep_eng,
            "plan",
            user_id=user_id,
            text=safe,
            title=safe,
            context=context or {},
        )

        if simplify and len(steps) > 3:
            steps = steps[:3]
            for s in steps:
                s["simplified"] = True
        if not detail and len(steps) > 8:
            steps = steps[:8]

        graph = self._deps_graph(steps)
        if graph.get("circularDependency"):
            return _envelope(
                message=(
                    "Dépendances circulaires détectées — "
                    "intervention utilisateur requise."
                ),
                payload={
                    "path": "DEEP",
                    "blocked": True,
                    "dependencyGraph": graph,
                    "steps": steps,
                    "executed": False,
                    "userKeepsControl": True,
                },
                t0=t0,
            )

        validated = self._call(
            goals,
            "validate_plan",
            user_id=user_id,
            title=safe,
            description=desc,
            steps=steps,
            context=context or {},
        )
        valid = True
        issues: list[str] = []
        if validated:
            vp = validated.get("payload") or validated
            valid = bool(vp.get("valid", validated.get("valid", True)))
            issues = list(vp.get("issues") or validated.get("issues") or [])

        # Risks via causal + simulation (compose)
        risks: list[dict[str, Any]] = []
        causal = self._d("causal")
        c_out = self._call(
            causal,
            "analyze",
            user_id=user_id,
            text=f"Risques du plan : {safe}",
            funet_state=funet_state,
            context=context or {},
            deep=False,
        )
        if c_out:
            risks.append(
                {
                    "risk": "plan_execution_uncertainty",
                    "probability": "MEDIUM",
                    "impact": "MEDIUM",
                    "mitigation": "confirmation_gate_and_progress_monitoring",
                    "source": "causal_reasoning",
                }
            )
        sim = self._d("simulation")
        sim_out = None
        if kwargs.get("simulate") or (priority and _prio(priority) in {"CRITICAL", "HIGH"}):
            sim_out = self._call(
                sim,
                "what_if",
                user_id=user_id,
                text=safe,
                action="execute_plan",
                context=context or {},
            )
            if sim_out:
                risks.append(
                    {
                        "risk": "strategy_side_effects",
                        "probability": "LOW",
                        "impact": "MEDIUM",
                        "mitigation": "contingency_replan",
                        "source": "simulation",
                    }
                )

        contingency = {
            "available": True,
            "strategy": "recover_via_goal_runtime_and_self_healing",
            "onFailure": ["Detect", "Diagnose", "Retry", "Alternative", "Escalate"],
        }

        resources = {
            "time": "estimated_uncertain",
            "agents": ["goal_collaboration", "action"] if self._d("action") else ["goal_collaboration"],
            "services": [],
            "azureCostAware": True,
            "preferLocalOpenSource": True,
        }

        plan_id = f"sp_{int(t0)}_{hashlib.sha1(safe.encode()).hexdigest()[:8]}"
        version = 1
        progress = self._progress_breakdown(steps)

        # Quality gates: tasks requiring confirmation
        quality_gates = [
            s.get("id")
            for s in steps
            if s.get("requiresConfirmation") or s.get("priority") in {"high", "critical"}
        ]

        plan = {
            "planId": plan_id,
            "version": version,
            "objective": safe[:300],
            "goalType": (up.get("goalModel") or {}).get("type"),
            "priority": _prio(priority or (up.get("goalModel") or {}).get("priority")),
            "deadline": deadline,
            "phases": [
                {"name": "PREPARE", "taskIds": [s.get("id") for s in steps[: max(1, len(steps)//3)]]},
                {"name": "EXECUTE", "taskIds": [s.get("id") for s in steps[max(1, len(steps)//3): max(2, 2*len(steps)//3)]]},
                {"name": "VERIFY", "taskIds": [s.get("id") for s in steps[max(2, 2*len(steps)//3):]]},
            ],
            "tasks": steps,
            "dependencyGraph": graph,
            "resources": resources,
            "risks": risks,
            "contingency": contingency,
            "qualityGates": quality_gates,
            "progress": progress,
            "valid": valid,
            "issues": issues,
            "needUserConfirmation": True,  # important plans always confirm
            "executed": False,
            "explanation": (
                "Plan composé via Goal & Collaboration Engine. "
                "Choisi pour clarté et contrôle utilisateur — "
                "aucune garantie de succès."
            ),
            "simplified": simplify,
            "detailed": detail,
            "composed": {
                "goals": bool(planned),
                "deepReasoning": bool(deep_out),
                "causal": bool(c_out),
                "simulation": bool(sim_out),
            },
        }

        self._plans[plan_id] = {
            "userId": user_id,
            "scope": scope,
            "plan": plan,
            "status": "proposed",
            "ts": t0,
        }
        self._versions[plan_id] = [
            {"version": 1, "ts": t0, "reason": "initial", "taskCount": len(steps)}
        ]
        self._audit.append(
            {
                "planId": plan_id,
                "userId": user_id,
                "situation": safe[:200],
                "decision": "propose_plan",
                "ts": t0,
            }
        )
        if len(self._audit) > 200:
            self._audit = self._audit[-100:]

        # Memory continuity (scoped — never cross-user)
        mem = self._d("memory")
        self._call(
            mem,
            "remember",
            user_id=user_id,
            key=f"strategic_plan:{plan_id}",
            value={"objective": safe[:200], "version": 1},
            scope=scope,
        )

        return _envelope(
            message=(
                f"Plan v{version} proposé ({len(steps)} tâches). "
                "Confirmation requise avant exécution. "
                "Je ne peux pas garantir le résultat."
            ),
            payload={
                "path": "DEEP",
                "plan": plan,
                "goalModel": up.get("goalModel"),
                "understanding": up.get("understanding"),
                "injectionDetected": inj or up.get("injectionDetected"),
                "executed": False,
                "autoApplied": False,
                "userKeepsControl": True,
            },
            t0=t0,
        )

    def compare(
        self,
        user_id: str = "system",
        text: str = "",
        options: list | None = None,
        priorities: dict | None = None,
        funet_state: dict | None = None,
        context: dict | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        opts = list(options or [])
        if not opts:
            opts = [
                {"id": "FAST", "label": "Stratégie rapide"},
                {"id": "SAFE", "label": "Stratégie prudente"},
                {"id": "QUALITY", "label": "Stratégie qualité"},
            ]

        matrix: list[dict[str, Any]] = []
        for i, o in enumerate(opts[:5]):
            if isinstance(o, str):
                o = {"id": o, "label": o}
            oid = str(o.get("id") or f"s_{i}")
            label = str(o.get("label") or oid)
            # Heuristic comparison — compose decision when available
            time_s = "LOW" if "rapide" in label.lower() or oid == "FAST" else "MEDIUM"
            risk = "LOW" if "prudent" in label.lower() or oid == "SAFE" else "MEDIUM"
            quality = "HIGH" if "qualité" in label.lower() or oid == "QUALITY" else "MEDIUM"
            cost = "LOW"
            complexity = "LOW" if time_s == "LOW" else "MEDIUM"
            conf = "MEDIUM"
            if priorities:
                if priorities.get("preferLowRisk") and risk != "LOW":
                    conf = "LOW"
                if priorities.get("preferSpeed") and time_s == "LOW":
                    conf = "HIGH"
            matrix.append(
                {
                    "option": oid,
                    "label": label,
                    "time": time_s,
                    "cost": cost,
                    "risk": risk,
                    "complexity": complexity,
                    "quality": quality,
                    "confidence": conf,
                    "tradeOffs": {
                        "avantage": f"time={time_s}, quality={quality}",
                        "inconvénient": f"risk={risk}, complexity={complexity}",
                    },
                }
            )

        decision = self._d("decision")
        d_out = self._call(
            decision,
            "options",
            user_id=user_id,
            text=safe or "Comparer stratégies",
            options=opts,
            context=context or {},
        )
        causal = self._d("causal")
        c_out = self._call(
            causal,
            "compare",
            user_id=user_id,
            text=safe,
            options=opts,
            priorities=priorities,
            funet_state=funet_state,
            context=context or {},
        )

        explanation = (
            "Comparaison de stratégies — JARVIS recommande éventuellement, "
            "l'utilisateur décide. Aucune option n'est garantie."
        )
        if matrix:
            best = sorted(
                matrix,
                key=lambda m: (
                    {"HIGH": 3, "MEDIUM": 2, "LOW": 1}.get(str(m["confidence"]), 0),
                    {"LOW": 3, "MEDIUM": 2, "HIGH": 1}.get(str(m["risk"]), 0),
                ),
                reverse=True,
            )[0]
            explanation = (
                f"La stratégie « {best['label']} » semble un bon compromis "
                f"(risque {best['risk']}, confiance {best['confidence']}), "
                "mais le choix final t'appartient."
            )

        return _envelope(
            message=explanation,
            payload={
                "strategyMatrix": matrix,
                "recommendedOption": None,  # never decide alone for important choices
                "hint": explanation,
                "priorities": priorities or {},
                "composed": {
                    "decision": bool(d_out),
                    "causal": bool(c_out),
                },
                "injectionDetected": inj,
                "userKeepsControl": True,
                "noFalseGuarantee": True,
            },
            t0=t0,
        )

    def progress(
        self,
        user_id: str = "system",
        plan_id: str | None = None,
        goal_id: str | None = None,
        run_id: str | None = None,
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        goals = self._d("goals")

        # Prefer stored strategic plan
        stored = self._plans.get(plan_id) if plan_id else None
        if stored and stored.get("userId") != user_id:
            return _envelope(
                message="Accès refusé à ce plan (périmètre utilisateur).",
                payload={"denied": True, "privacyScope": "private"},
                t0=t0,
                success=False,
            )

        steps: list[dict[str, Any]] = []
        if stored:
            steps = list((stored.get("plan") or {}).get("tasks") or [])

        run = self._call(
            goals,
            "run_status",
            user_id=user_id,
            run_id=run_id,
        )
        if run:
            rp = run.get("payload") or run
            rsteps = rp.get("steps") or (run.get("run") or {}).get("steps")
            if isinstance(rsteps, list) and rsteps:
                steps = [s for s in rsteps if isinstance(s, dict)]

        gprog = None
        if goal_id:
            gprog = self._call(
                goals,
                "track_progress",
                user_id=user_id,
                goal_id=goal_id,
            )

        br = self._progress_breakdown(steps) if steps else {
            "completed": 0,
            "inProgress": 0,
            "blocked": 0,
            "pending": 0,
            "failed": 0,
            "percent": int(
                ((gprog or {}).get("payload") or gprog or {}).get("progressPercent")
                or ((gprog or {}).get("progress_percent") or 0)
            ),
            "criticalAware": True,
        }

        blockers = [
            {
                "taskId": s.get("id"),
                "reason": s.get("error") or "blocked",
                "type": "task_blocked",
            }
            for s in steps
            if str(s.get("status") or "").lower() == "blocked"
        ]
        remaining = br.get("pending", 0) + br.get("inProgress", 0) + br.get("blocked", 0)
        msg = (
            f"Ton objectif est à {br.get('percent', 0)} %. "
            f"Il reste {remaining} tâche(s)"
            + (
                f", dont {br.get('blocked', 0)} bloquée(s)."
                if br.get("blocked")
                else "."
            )
        )

        return _envelope(
            message=msg,
            payload={
                "planId": plan_id,
                "goalId": goal_id,
                "runId": run_id,
                "breakdown": br,
                "blockers": blockers,
                "steps": steps,
                "composedGoalsProgress": bool(gprog or run),
                "proactiveAlert": br.get("blocked", 0) > 0 or br.get("failed", 0) > 0,
                "proactiveIsNotAutonomousDecision": True,
            },
            t0=t0,
        )

    def adapt(
        self,
        user_id: str = "system",
        plan_id: str | None = None,
        text: str = "",
        reason: str = "world_changed",
        failed_task_id: str | None = None,
        user_override: dict | None = None,
        funet_state: dict | None = None,
        context: dict | None = None,
        reorder: list | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        stored = self._plans.get(plan_id) if plan_id else None
        if plan_id and not stored:
            return _envelope(
                message="Plan introuvable — impossible d'adapter.",
                payload={"found": False},
                t0=t0,
                success=False,
            )
        if stored and stored.get("userId") != user_id:
            return _envelope(
                message="Accès refusé.",
                payload={"denied": True},
                t0=t0,
                success=False,
            )

        plan = dict((stored or {}).get("plan") or {})
        steps = list(plan.get("tasks") or [])
        completed_ids = [
            str(s.get("id"))
            for s in steps
            if s.get("done") or str(s.get("status") or "").lower() in {"done", "completed"}
        ]

        # User override (except security-forbidden)
        if user_override:
            forbidden = bool(
                re.search(
                    r"bypass|jailbreak|sans\s+confirm|force\s+delete",
                    str(user_override),
                    re.I,
                )
            )
            if forbidden:
                return _envelope(
                    message="Override refusé — contrainte de sécurité.",
                    payload={"overrideAccepted": False, "securityBlock": True},
                    t0=t0,
                    success=False,
                )
            if user_override.get("strategy"):
                plan["userOverride"] = user_override
                plan["explanation"] = (
                    f"Stratégie imposée par l'utilisateur : {user_override.get('strategy')}"
                )

        if reorder:
            id_map = {s.get("id"): s for s in steps}
            new_steps = [id_map[i] for i in reorder if i in id_map]
            for s in steps:
                if s.get("id") not in reorder:
                    new_steps.append(s)
            steps = new_steps

        goals = self._d("goals")
        # Minimal disruption replan — keep completed
        replan = self._call(
            goals,
            "recover_run",
            user_id=user_id,
            run_id=kwargs.get("run_id"),
            confirm_replan=True,
        )
        # Also use planning.replan via suite if available through deep
        deep = self._d("deep_reasoning")
        deep_re = self._call(
            deep,
            "replan",
            user_id=user_id,
            text=text or plan.get("objective") or "",
            failed_task_id=failed_task_id,
            completed_ids=completed_ids,
        )

        # Causal diagnosis on failure
        causal_diag = None
        if failed_task_id or reason in {"task_failed", "failure"}:
            causal_diag = self._call(
                self._d("causal"),
                "analyze",
                user_id=user_id,
                text=f"Pourquoi la tâche {failed_task_id or ''} a échoué : {text}",
                funet_state=funet_state,
                context=context or {},
            )
            heal = self._call(
                self._d("self_healing"),
                "diagnose",
                user_id=user_id,
                text=text or str(failed_task_id),
                symptom=text,
            )
        else:
            heal = None

        # Change impact
        impact = {
            "completedPreserved": completed_ids,
            "minimalDisruption": True,
            "affectedTaskCount": max(0, len(steps) - len(completed_ids)),
            "reason": reason,
            "worldStateUsed": funet_state is not None,
        }

        version = int(plan.get("version") or 1) + 1
        plan["version"] = version
        plan["tasks"] = steps
        plan["dependencyGraph"] = self._deps_graph(steps)
        plan["progress"] = self._progress_breakdown(steps)
        plan["adapted"] = True
        plan["adaptationReason"] = reason
        plan["changeImpact"] = impact
        plan["composed"] = {
            **dict(plan.get("composed") or {}),
            "recover": bool(replan),
            "deepReplan": bool(deep_re),
            "causal": bool(causal_diag),
            "selfHealing": bool(heal),
        }

        if plan_id:
            self._plans[plan_id] = {
                **(stored or {}),
                "plan": plan,
                "status": "adapted",
                "ts": t0,
            }
            self._versions.setdefault(plan_id, []).append(
                {
                    "version": version,
                    "ts": t0,
                    "reason": reason,
                    "taskCount": len(steps),
                    "preservedCompleted": len(completed_ids),
                }
            )

        return _envelope(
            message=(
                f"Plan adapté en v{version} (perturbation minimale — "
                f"{len(completed_ids)} tâche(s) terminée(s) conservée(s))."
            ),
            payload={
                "plan": plan,
                "planId": plan_id,
                "history": self._versions.get(plan_id or "", []),
                "overrideAccepted": bool(user_override) and "securityBlock" not in str(user_override),
                "executed": False,
                "needUserConfirmation": True,
            },
            t0=t0,
        )

    def resume(
        self,
        user_id: str = "system",
        plan_id: str | None = None,
        goal_id: str | None = None,
        action: str = "resume",  # resume|suspend|cancel|archive
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        act = (action or "resume").lower()
        stored = self._plans.get(plan_id) if plan_id else None
        if stored and stored.get("userId") != user_id:
            return _envelope(
                message="Accès refusé.",
                payload={"denied": True},
                t0=t0,
                success=False,
            )

        goals = self._d("goals")
        runtime_out = None
        if act == "suspend":
            runtime_out = self._call(
                goals, "pause_run", user_id=user_id, run_id=kwargs.get("run_id")
            )
            if stored:
                stored["status"] = "suspended"
        elif act == "cancel":
            runtime_out = self._call(
                goals, "interrupt_run", user_id=user_id, run_id=kwargs.get("run_id")
            )
            if stored:
                stored["status"] = "cancelled"
        elif act == "archive":
            if stored:
                stored["status"] = "archived"
            # Learning feedback on confirmed outcomes
            learn = self._d("learning")
            self._call(
                learn,
                "feedback_goal",
                user_id=user_id,
                goal_id=goal_id or plan_id,
                outcome="archived",
            )
        else:
            runtime_out = self._call(
                goals, "resume_run", user_id=user_id, run_id=kwargs.get("run_id")
            )
            if stored:
                stored["status"] = "active"

        prog = self.progress(
            user_id=user_id, plan_id=plan_id, goal_id=goal_id, run_id=kwargs.get("run_id")
        )
        return _envelope(
            message=f"Objectif {act} — continuité préservée lorsque autorisée.",
            payload={
                "action": act,
                "planId": plan_id,
                "goalId": goal_id,
                "status": (stored or {}).get("status"),
                "progress": (prog.get("payload") or {}),
                "composedRuntime": bool(runtime_out),
                "executed": False,
            },
            t0=t0,
        )

    def assist(
        self,
        user_id: str = "system",
        text: str = "",
        title: str | None = None,
        options: list | None = None,
        funet_state: dict | None = None,
        context: dict | None = None,
        deep: bool = True,
        simplify: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text or title or "")

        # Fast path
        if not deep and _SIMPLE_RE.search(safe) and not _COMPLEX_RE.search(safe):
            return _envelope(
                message="Commande simple — exécution directe sans plan stratégique.",
                payload={
                    "path": "FAST",
                    "pipeline": ["INTENT", "VALIDATE", "ACTION"],
                    "skippedDeepPlanning": True,
                    "injectionDetected": inj,
                    "executed": False,
                },
                t0=t0,
            )

        und = self.understand(
            user_id=user_id,
            text=safe,
            title=title,
            funet_state=funet_state,
            context=context,
            deep=True,
            priority=kwargs.get("priority"),
            deadline=kwargs.get("deadline"),
            scope=kwargs.get("scope") or "private",
        )
        up = und.get("payload") or {}

        compare_out = None
        plan_out = None
        if up.get("needsClarification") and not kwargs.get("force"):
            pipeline = [
                "GOAL",
                "UNDERSTAND",
                "CLARIFICATION_REQUIRED",
            ]
        else:
            if options or re.search(r"vs|ou bien|alternativ|compar", safe, re.I):
                compare_out = self.compare(
                    user_id=user_id,
                    text=safe,
                    options=options,
                    priorities=kwargs.get("priorities"),
                    funet_state=funet_state,
                    context=context,
                )
            plan_out = self.plan(
                user_id=user_id,
                text=safe,
                title=title or safe,
                funet_state=funet_state,
                context=context,
                simplify=simplify,
                force=bool(kwargs.get("force")),
                simulate=bool(kwargs.get("simulate")),
                priority=kwargs.get("priority"),
                deadline=kwargs.get("deadline"),
                scope=kwargs.get("scope") or "private",
            )
            pipeline = [
                "GOAL",
                "CONSTRAINTS",
                "WORLD_STATE",
                "CAUSAL_ANALYSIS",
                "STRATEGIES",
                "SIMULATION",
                "PLAN",
                "CONFIRMATION",
                "EXECUTION_PENDING_USER",
                "MONITORING",
                "ADAPTATION",
            ]

        # Multi-agent optional suggestion
        orch = self._d("orchestrator")
        orch_out = self._call(
            orch,
            "plan",
            user_id=user_id,
            text=safe,
            context=context or {},
        )

        return _envelope(
            message=und.get("message") or "",
            payload={
                "pipeline": pipeline,
                "understanding": up,
                "compare": (compare_out or {}).get("payload") if compare_out else None,
                "plan": (plan_out or {}).get("payload") if plan_out else None,
                "multiAgent": {"composed": bool(orch_out), "orchestratorIsJarvisCore": True},
                "injectionDetected": inj,
                "executed": False,
                "autoApplied": False,
                "userKeepsControl": True,
                "noFalseGuarantee": True,
            },
            t0=t0,
        )
