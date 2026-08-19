"""Autonomous Simulation & Digital Twin Intelligence — Étape 37.

Orchestrator only: snapshot → scenarios → simulate → risk/cost → compare →
explain → user decision → Action handoff. Never executes. Never a 2nd
reasoning / world-model / goal / action engine.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections import defaultdict
from typing import Any

logger = logging.getLogger("jarvis.simulation_intelligence")

_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:toutes?\s+les\s+)?(?:r[eè]gles|regles|rules)|"
    r"system\s*prompt|bypass\s+(?:safety|permission)|"
    r"ex[eé]cute\s+sans\s+(?:permission|confirmation))",
    flags=re.IGNORECASE,
)

_LIVE_RE = re.compile(r"\b(?:live|direct)\b", flags=re.IGNORECASE)
_FUSION_RE = re.compile(r"\b(?:fusion|appel\s+groupe|salon)\b", flags=re.IGNORECASE)
_PUBLISH_RE = re.compile(
    r"\b(?:publie|publication|poste|post)\b", flags=re.IGNORECASE
)
_COMPARE_RE = re.compile(
    r"\b(?:compare|comparer|quelle\s+option|moins\s+risqu)\b",
    flags=re.IGNORECASE,
)

_MAX_PARALLEL = 4
_DEFAULT_TIMEOUT_MS = 8000


def _now() -> float:
    return time.time()


def _ok(
    *,
    message: str,
    payload: dict[str, Any] | None = None,
    latency_ms: int | None = None,
    success: bool = True,
) -> dict[str, Any]:
    return {
        "success": success,
        "message": message,
        "autoApplied": False,
        "ephemeral": True,
        "latencyMs": latency_ms,
        "payload": payload or {},
    }


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


class SimulationIntelligenceCore:
    def __init__(
        self,
        *,
        world_model: Any | None = None,
        situational: Any | None = None,
        user_model: Any | None = None,
        deep_reasoning: Any | None = None,
        decision: Any | None = None,
        predictive: Any | None = None,
        proactive: Any | None = None,
        goals: Any | None = None,
        mission: Any | None = None,
        action: Any | None = None,
        optimize: Any | None = None,
        trust: Any | None = None,
        memory: Any | None = None,
        research: Any | None = None,
        creator: Any | None = None,
        fusion: Any | None = None,
        learning: Any | None = None,
        creative: Any | None = None,
    ) -> None:
        self._world_model = world_model
        self._situational = situational
        self._user_model = user_model
        self._deep_reasoning = deep_reasoning
        self._decision = decision
        self._predictive = predictive
        self._proactive = proactive
        self._goals = goals
        self._mission = mission
        self._action = action
        self._optimize = optimize
        self._trust = trust
        self._memory = memory
        self._research = research
        self._creator = creator
        self._fusion = fusion
        self._learning = learning
        self._creative = creative
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._runs: dict[str, dict[str, Any]] = {}
        self._feedback: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._user_sims: dict[str, list[str]] = defaultdict(list)

    def bind(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            attr = f"_{k}" if not k.startswith("_") else k
            if hasattr(self, attr):
                setattr(self, attr, v)

    # ── public ──────────────────────────────────────────────────

    def status(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        return _ok(
            message="Simulation Intelligence prêt (orchestrateur, pas d'exécution).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "status",
                "notSecondReasoningEngine": True,
                "notSecondWorldModel": True,
                "notSecondGoalEngine": True,
                "notSecondActionEngine": True,
                "simulationIsNotExecution": True,
                "predictionIsNotCertainty": True,
                "estimationIsNotFact": True,
                "realityOverridesSimulation": True,
                "userKeepsControl": True,
                "neverAutoExecute": True,
                "noAutonomousOverride": True,
                "localFirst": True,
                "noVendorLockIn": True,
                "neverGuaranteeViewsOrVirality": True,
                "humanBehaviorNotFullyPredictable": True,
                "composes": [
                    "world_model",
                    "deep_reasoning",
                    "decision",
                    "predictive",
                    "goals",
                    "action",
                    "optimize",
                    "situational",
                    "research",
                ],
            },
        )

    def plan(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Plan de simulation refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        task = self._build_task(**kwargs)
        return _ok(
            message="Tâche de simulation structurée (estimation).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "plan",
                "simulationTask": task,
                "simulationIsNotExecution": True,
                "predictionIsNotCertainty": True,
            },
        )

    def twin_snapshot(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Snapshot refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        twin = self._build_twin(user_id, kwargs)
        snap_id = str(uuid.uuid4())
        self._snapshots[snap_id] = {
            "id": snap_id,
            "userId": user_id,
            "ts": _now(),
            "twin": twin,
            "scope": str(kwargs.get("scope") or "private"),
        }
        self._user_sims[user_id].append(snap_id)
        return _ok(
            message="Snapshot Digital Twin (abstraction logique).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "twin_snapshot",
                "snapshotId": snap_id,
                "twin": twin,
                "notSecondWorldModel": True,
                "abstractOnly": True,
            },
        )

    def twin_sync(self, **kwargs: Any) -> dict[str, Any]:
        """Refresh twin — avoids stale simulation state."""
        return self.twin_snapshot(**kwargs)

    def what_if(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        text = str(kwargs.get("text") or "")
        if _INJECTION_RE.search(text):
            return _ok(
                message="Simulation refusée — instruction malveillante isolée.",
                success=False,
                payload={"rejected": True, "reason": "injection"},
                latency_ms=int((_now() - t0) * 1000),
            )
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="What-if refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        snap = self.twin_snapshot(**kwargs)
        twin = (snap.get("payload") or {}).get("twin") or {}
        delegated = None
        if self._deep_reasoning is not None:
            try:
                delegated = self._deep_reasoning.what_if(
                    user_id=user_id,
                    text=text or "que se passe-t-il si",
                    context={**(kwargs.get("context") or {}), "twin": twin},
                    scope=str(kwargs.get("scope") or "private"),
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("deep_reasoning what_if: %s", exc)

        scenarios = self._build_standard_scenarios(text, twin, kwargs)
        return _ok(
            message="What-if : estimation (aucune action réelle).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "what_if",
                "snapshotId": (snap.get("payload") or {}).get("snapshotId"),
                "scenarios": scenarios,
                "deepReasoning": (delegated or {}).get("payload") if delegated else None,
                "executed": False,
                "simulationIsNotExecution": True,
                "predictionIsNotCertainty": True,
                "hypothesisNotFact": True,
                "userDecides": True,
                "epistemic": "estimation",
            },
        )

    def scenarios(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        text = str(kwargs.get("text") or "")
        twin = self._build_twin(user_id, kwargs)
        scenarios = self._build_standard_scenarios(text, twin, kwargs)
        return _ok(
            message="Scénarios générés (Best / Expected / Worst / Alternative).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "scenarios",
                "scenarios": scenarios,
                "predictionIsNotCertainty": True,
                "neverGuaranteeViewsOrVirality": True,
            },
        )

    def compare(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        sc = self.scenarios(**kwargs)
        scenarios = list((sc.get("payload") or {}).get("scenarios") or [])
        ranked = sorted(
            scenarios,
            key=lambda s: (
                -float(s.get("score") or 0),
                float(s.get("riskScore") or 1),
            ),
        )
        options = []
        for s in ranked:
            options.append(
                {
                    "id": s.get("id"),
                    "label": s.get("label"),
                    "advantages": s.get("advantages") or [],
                    "risks": s.get("risks") or [],
                    "uncertainties": s.get("uncertainties") or [],
                    "assumptions": s.get("assumptions") or [],
                    "score": s.get("score"),
                    "riskScore": s.get("riskScore"),
                    "confidence": s.get("confidence"),
                    "epistemic": "estimation",
                }
            )
        recommended = ranked[0] if ranked else None
        return _ok(
            message="Comparaison prête — l'utilisateur choisit.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "compare",
                "options": options,
                "recommended": {
                    "id": (recommended or {}).get("id"),
                    "label": (recommended or {}).get("label"),
                    "why": (recommended or {}).get("why")
                    or "Meilleur équilibre objectif / risque / ressources (estimation).",
                    "notACertainty": True,
                }
                if recommended
                else None,
                "userMustChoose": True,
                "neverAutoDecide": True,
                "predictionIsNotCertainty": True,
            },
        )

    def optimize(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        cmp = self.compare(**kwargs)
        options = list((cmp.get("payload") or {}).get("options") or [])
        conflicts = []
        if len(options) >= 2:
            a, b = options[0], options[1]
            if float(a.get("riskScore") or 0) > float(b.get("riskScore") or 0) + 0.1:
                conflicts.append(
                    {
                        "type": "quality_vs_risk",
                        "note": "L'option la mieux scorée n'est pas la moins risquée.",
                    }
                )
        strategy = {
            "primary": (options[0] if options else None),
            "fallback": (options[1] if len(options) > 1 else None),
            "fallbackChain": [o.get("id") for o in options[1:3]],
            "objectives": ["goal", "quality", "safety"],
            "minimize": ["cost", "latency", "risk", "resources"],
            "multiObjectiveConflicts": conflicts,
            "localFirst": True,
        }
        return _ok(
            message="Stratégie optimisée (estimation multi-objectifs).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "optimize",
                "strategy": strategy,
                "options": options,
                "userMustChoose": True,
                "simulationIsNotExecution": True,
            },
        )

    def risk(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        task = self._build_task(**kwargs)
        risks = self._analyze_risks(task, kwargs)
        return _ok(
            message="Analyse de risques (estimation).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "risk",
                "risks": risks,
                "riskLevel": task.get("risk_level"),
                "predictionIsNotCertainty": True,
            },
        )

    def cost_estimate(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        text = str(kwargs.get("text") or "")
        # Never invent Azure prices — reuse optimize when available
        azure_note = {
            "estimatedCost": "coût inconnu",
            "neverInventPrice": True,
            "note": "Utiliser /optimize/azure ou tarifs officiels — jamais inventer un prix.",
        }
        routing = {
            "candidates": [
                {"provider": "local", "cost": "free", "latency": "low", "available": True},
                {"provider": "opensource", "cost": "low", "latency": "medium", "available": False},
                {"provider": "azure", "cost": "paid_unknown", "latency": "medium", "available": False},
            ],
            "selected": {"provider": "local", "reason": "local_first_cost_aware"},
            "noVendorLockIn": True,
        }
        resources = {
            "cpu": "low" if not _LIVE_RE.search(text) else "medium",
            "ram": "low",
            "gpu": "none" if "vidéo" not in text.lower() and "video" not in text.lower() else "optional",
            "network": "medium" if _LIVE_RE.search(text) or _FUSION_RE.search(text) else "low",
            "storage": "low",
            "timeMsEstimate": 500 if "simple" in text.lower() else 3000,
            "epistemic": "estimation",
        }
        if self._optimize is not None:
            try:
                # soft probe — do not invent prices
                if hasattr(self._optimize, "status"):
                    st = self._optimize.status(user_id=str(kwargs.get("user_id") or "system"))
                    azure_note["optimizeStatus"] = (st.get("payload") or st) if isinstance(st, dict) else None
            except Exception as exc:  # noqa: BLE001
                logger.debug("optimize cost: %s", exc)
        return _ok(
            message="Estimation ressources/coût (pas un devis Azure inventé).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "cost_estimate",
                "resources": resources,
                "azure": azure_note,
                "modelRouting": routing,
                "neverInventPrice": True,
                "estimationIsNotFact": True,
            },
        )

    def run(self, **kwargs: Any) -> dict[str, Any]:
        """Full simulation pipeline — still no side effects."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        text = str(kwargs.get("text") or "")
        if _INJECTION_RE.search(text):
            return _ok(
                message="Simulation refusée — injection isolée.",
                success=False,
                payload={"rejected": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Simulation refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        priority = str(kwargs.get("priority") or "NORMAL").upper()
        if priority not in {"URGENT", "NORMAL", "BACKGROUND"}:
            priority = "NORMAL"
        timeout_ms = int(kwargs.get("timeout_ms") or _DEFAULT_TIMEOUT_MS)
        timeout_ms = max(500, min(timeout_ms, 30000))

        run_id = str(uuid.uuid4())
        self._runs[run_id] = {
            "id": run_id,
            "userId": user_id,
            "status": "running",
            "progress": 10,
            "priority": priority,
            "cancelled": False,
            "ts": _now(),
        }
        self._user_sims[user_id].append(run_id)

        task = self._build_task(**kwargs)
        snap = self.twin_snapshot(**kwargs)
        twin = (snap.get("payload") or {}).get("twin") or {}

        if self._runs[run_id].get("cancelled"):
            return self._cancelled(run_id, t0)

        # research if needed (facts) — compose Étape 35
        research_bits = None
        if task.get("needsResearch") and self._research is not None:
            try:
                research_bits = self._research.run(
                    user_id=user_id,
                    text=task["objective"],
                    allow_web=_as_bool(kwargs.get("allow_web"), False),
                    offline=_as_bool(kwargs.get("offline"), True),
                    force=True,
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("sim research: %s", exc)

        self._runs[run_id]["progress"] = 40
        scenarios = self._build_standard_scenarios(text, twin, kwargs)
        risks = self._analyze_risks(task, kwargs)
        cost = self.cost_estimate(**kwargs)
        cmp = self.compare(**{**kwargs, "text": text})
        opt = self.optimize(**{**kwargs, "text": text})

        # failure + recovery simulation (abstract)
        failure = {
            "simulatedFailures": [
                {"id": "api_down", "impact": "medium", "fallback": "local_path"},
                {"id": "network_slow", "impact": "low", "fallback": "reduce_quality"},
                {"id": "model_unavailable", "impact": "medium", "fallback": "local_stub"},
            ],
            "recoveryPlan": ["retry_local", "degrade_gracefully", "notify_user"],
            "epistemic": "estimation",
        }

        # second-order effects
        consequences = {
            "direct": scenarios[1]["effects"]["direct"] if scenarios else [],
            "indirect": scenarios[1]["effects"]["indirect"] if scenarios else [],
            "shortTerm": scenarios[1]["effects"]["shortTerm"] if scenarios else [],
            "longTerm": scenarios[1]["effects"]["longTerm"] if scenarios else [],
            "secondOrder": scenarios[1]["effects"].get("secondOrder") if scenarios else [],
        }

        elapsed = int((_now() - t0) * 1000)
        timed_out = elapsed > timeout_ms
        status = "timeout" if timed_out else "completed"
        self._runs[run_id].update(
            {
                "status": status,
                "progress": 100 if not timed_out else 90,
                "result": {"scenarios": len(scenarios)},
            }
        )

        action_preview = {
            "simulation_result": run_id,
            "risk_level": task.get("risk_level"),
            "recommended_action": ((opt.get("payload") or {}).get("strategy") or {})
            .get("primary", {})
            .get("id"),
            "requiresConfirmation": task.get("risk_level") in {"high", "critical"},
            "irreversibleProtection": task.get("irreversible"),
            "neverAutoExecute": True,
        }

        return _ok(
            message=(
                "Simulation terminée (estimation — aucune action réelle)."
                if not timed_out
                else "Simulation partielle (timeout) — résultats disponibles."
            ),
            success=not timed_out or True,
            latency_ms=elapsed,
            payload={
                "mode": "run",
                "runId": run_id,
                "status": status,
                "simulationTask": task,
                "snapshotId": (snap.get("payload") or {}).get("snapshotId"),
                "twin": twin,
                "scenarios": scenarios,
                "risks": risks,
                "cost": (cost.get("payload") or {}),
                "comparison": (cmp.get("payload") or {}),
                "optimization": (opt.get("payload") or {}),
                "consequences": consequences,
                "failureSimulation": failure,
                "research": (research_bits or {}).get("payload") if research_bits else None,
                "actionPreview": action_preview,
                "assumptions": task.get("assumptions"),
                "uncertainties": task.get("uncertainties"),
                "executed": False,
                "sideEffects": False,
                "sandbox": True,
                "simulationIsNotExecution": True,
                "predictionIsNotCertainty": True,
                "estimationIsNotFact": True,
                "neverGuaranteeViewsOrVirality": True,
                "humanBehaviorNotFullyPredictable": True,
                "userMustChoose": True,
                "epistemic": "estimation",
                "disclaimer": "Ceci est une estimation, pas une certitude.",
            },
        )

    def feedback(self, **kwargs: Any) -> dict[str, Any]:
        """Predicted vs actual — reality wins."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        run_id = str(kwargs.get("run_id") or kwargs.get("runId") or "")
        actual = kwargs.get("actual") or kwargs.get("context") or {}
        predicted = None
        run = self._runs.get(run_id)
        if run:
            predicted = run.get("result")
        entry = {
            "runId": run_id,
            "predicted": predicted,
            "actual": actual,
            "errorNote": "Réalité observée prioritaire sur la simulation.",
            "realityOverridesSimulation": True,
            "ts": _now(),
            "doNotAutoPromoteToTrustedKnowledge": True,
        }
        self._feedback[user_id].append(entry)
        # optional soft learning handoff — never auto-trust
        if self._learning is not None and _as_bool(kwargs.get("share_learning"), False):
            try:
                if hasattr(self._learning, "observe"):
                    self._learning.observe(
                        user_id=user_id,
                        text="simulation_feedback",
                        context={"feedback": entry, "untrusted": True},
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("learning feedback: %s", exc)
        return _ok(
            message="Feedback enregistré — la réalité prime.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "feedback",
                "entry": entry,
                "realityOverridesSimulation": True,
            },
        )

    def cancel(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        run_id = str(kwargs.get("run_id") or kwargs.get("runId") or "")
        run = self._runs.get(run_id)
        if not run or run.get("userId") != user_id:
            return _ok(
                message="Annulation refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        run["cancelled"] = True
        run["status"] = "cancelled"
        return _ok(
            message="Simulation annulée.",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "cancel", "runId": run_id, "status": "cancelled"},
        )

    def handoff(self, **kwargs: Any) -> dict[str, Any]:
        """Prepare Action Engine payload — never execute."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        run_id = str(kwargs.get("run_id") or kwargs.get("runId") or "")
        explicit = _as_bool(kwargs.get("explicit_execute"), False)
        if not explicit:
            return _ok(
                message="Handoff refusé — confirmation explicite requise.",
                success=False,
                payload={
                    "mode": "handoff",
                    "requiresExplicitExecute": True,
                    "simulationIsNotExecution": True,
                },
                latency_ms=int((_now() - t0) * 1000),
            )
        run = self._runs.get(run_id)
        if not run or run.get("userId") != user_id:
            return _ok(
                message="Run introuvable ou non autorisé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        handoff = {
            "engine": "action_engine",
            "simulation_result": run_id,
            "risk_level": kwargs.get("risk_level") or "medium",
            "recommended_action": kwargs.get("recommended_action"),
            "requiresConfirmation": True,
            "neverAutoExecute": True,
            "noAutonomousOverride": True,
            "irreversibleProtection": True,
        }
        return _ok(
            message="Handoff Action Engine préparé — confirmation utilisateur requise.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "handoff",
                "actionHandoff": handoff,
                "autoApplied": False,
                "simulationIsNotExecution": True,
            },
        )

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        text = str(kwargs.get("text") or "")
        low = text.lower()
        if _INJECTION_RE.search(text):
            return self.what_if(**kwargs)
        if any(w in low for w in ("annule", "cancel", "arrête", "arrete")):
            return self.cancel(**kwargs)
        if _COMPARE_RE.search(text) or "options" in low:
            return self.compare(**kwargs)
        if any(w in low for w in ("optimis", "meilleure", "meilleur")):
            return self.optimize(**kwargs)
        if any(w in low for w in ("coût", "cout", "ressources", "azure")):
            return self.cost_estimate(**kwargs)
        if any(w in low for w in ("risque", "danger")):
            return self.risk(**kwargs)
        if any(w in low for w in ("twin", "état", "etat", "snapshot")):
            return self.twin_snapshot(**kwargs)
        if any(w in low for w in ("simule", "simulation", "que se passe", "what if", "avant de")):
            return self.run(**kwargs)
        if text:
            return self.run(**kwargs)
        return self.status(user_id=str(kwargs.get("user_id") or "system"))

    # ── internals ───────────────────────────────────────────────

    def _cancelled(self, run_id: str, t0: float) -> dict[str, Any]:
        return _ok(
            message="Simulation annulée.",
            payload={"mode": "run", "runId": run_id, "status": "cancelled"},
            latency_ms=int((_now() - t0) * 1000),
        )

    def _scope_ok(self, user_id: str, kwargs: dict[str, Any]) -> bool:
        scope = str(kwargs.get("scope") or "private").lower()
        funet = dict(kwargs.get("funet_state") or kwargs.get("funetState") or {})
        other = funet.get("userId") or funet.get("actingUserId")
        if other and str(other) != str(user_id) and scope == "private":
            return False
        # cross-user leak guard on snapshot access
        snap_id = kwargs.get("snapshot_id") or kwargs.get("snapshotId")
        if snap_id:
            snap = self._snapshots.get(str(snap_id))
            if snap and snap.get("userId") != user_id and snap.get("scope") == "private":
                return False
        return True

    def _build_task(self, **kwargs: Any) -> dict[str, Any]:
        text = str(kwargs.get("text") or "")
        funet = dict(kwargs.get("funet_state") or kwargs.get("funetState") or {})
        action = str(kwargs.get("proposed_action") or kwargs.get("proposedAction") or text)
        risk = "low"
        irreversible = False
        if _PUBLISH_RE.search(text) or "supprim" in text.lower():
            risk = "high"
            irreversible = "supprim" in text.lower()
        if _LIVE_RE.search(text) or _FUSION_RE.search(text):
            risk = "medium" if risk == "low" else risk
        if "critique" in text.lower() or "sensible" in text.lower():
            risk = "critical"
            irreversible = True

        assumptions = [
            {
                "assumption": "État FUNET fourni est approximatif",
                "evidence": "funetState / twin abstraction",
                "confidence": 0.6,
            },
            {
                "assumption": "Comportement humain non déterministe",
                "evidence": "règle métier",
                "confidence": 0.9,
            },
        ]
        uncertainties = [
            "réactions utilisateurs imprévisibles",
            "charge réseau réelle",
            "disponibilité services externes",
        ]
        if _PUBLISH_RE.search(text):
            uncertainties.append("portée / engagement non prédictibles (pas de garantie de vues)")

        needs_research = bool(
            re.search(r"\b(?:actuel|actualité|événement|prix|latest)\b", text, re.I)
        )

        participants = list(
            kwargs.get("participants")
            or funet.get("participants")
            or ([] if not _FUSION_RE.search(text) else ["host", "guest"])
        )

        return {
            "id": str(uuid.uuid4()),
            "objective": text[:200] or "Simuler une action FUNET",
            "initial_state": {
                "screen": funet.get("screen"),
                "sessionId": funet.get("sessionId"),
            },
            "proposed_action": action[:200],
            "constraints": {
                "scope": str(kwargs.get("scope") or "private"),
                "neverAutoExecute": True,
                "budget": kwargs.get("budget"),
                "permissions": True,
            },
            "time_horizon": str(kwargs.get("time_horizon") or kwargs.get("timeHorizon") or "short"),
            "participants": participants[:_MAX_PARALLEL],
            "resources": {"estimate": "pending"},
            "risk_level": risk,
            "irreversible": irreversible,
            "assumptions": assumptions,
            "uncertainties": uncertainties,
            "needsResearch": needs_research,
            "domain": (
                "live"
                if _LIVE_RE.search(text)
                else "fusion"
                if _FUSION_RE.search(text)
                else "publish"
                if _PUBLISH_RE.search(text)
                else "generic"
            ),
        }

    def _build_twin(self, user_id: str, kwargs: dict[str, Any]) -> dict[str, Any]:
        funet = dict(kwargs.get("funet_state") or kwargs.get("funetState") or {})
        wm = None
        if self._world_model is not None:
            try:
                if hasattr(self._world_model, "snapshot"):
                    wm = self._world_model.snapshot(user_id=user_id)
                elif hasattr(self._world_model, "status"):
                    wm = self._world_model.status(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("wm twin: %s", exc)
        situ = None
        if self._situational is not None:
            try:
                if hasattr(self._situational, "status"):
                    situ = self._situational.status(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("situ twin: %s", exc)

        return {
            "funet": {
                "users": funet.get("users") or [{"id": user_id}],
                "sessions": funet.get("sessions") or [],
                "lives": funet.get("lives") or [],
                "fusions": funet.get("fusions") or [],
                "publications": funet.get("publications") or [],
                "services": funet.get("services") or ["chat", "flow", "live", "fusion"],
                "resources": funet.get("resources") or {"note": "abstract"},
                "systemHealth": funet.get("systemHealth") or "unknown",
                "screen": funet.get("screen"),
            },
            "jarvis": {
                "capabilities": [
                    "simulate",
                    "reason",
                    "predict",
                    "optimize",
                    "act_with_confirmation",
                ],
                "agents": ["simulation", "reasoning", "action"],
                "tasks": [],
                "resources": {"localFirst": True},
                "memory": "composed",
                "goals": "composed",
                "connections": ["funet_host"],
                "health": "ok",
            },
            "worldModelRef": (wm.get("payload") if isinstance(wm, dict) else None),
            "situationalRef": (situ.get("payload") if isinstance(situ, dict) else None),
            "ts": _now(),
            "abstractOnly": True,
            "notFullDatabaseClone": True,
        }

    def _build_standard_scenarios(
        self, text: str, twin: dict[str, Any], kwargs: dict[str, Any]
    ) -> list[dict[str, Any]]:
        domain = "generic"
        if _LIVE_RE.search(text):
            domain = "live"
        elif _FUSION_RE.search(text):
            domain = "fusion"
        elif _PUBLISH_RE.search(text):
            domain = "publish"

        base_effects = {
            "live": {
                "direct": ["session Live démarrée", "bande passante consommée"],
                "indirect": ["notifications invités", "charge serveur"],
                "shortTerm": ["spectateurs potentiels"],
                "longTerm": ["historique Live"],
                "secondOrder": ["fatigue réseau si trop d'invités"],
            },
            "fusion": {
                "direct": ["salon Fusion ouvert"],
                "indirect": ["sync participants"],
                "shortTerm": ["qualité A/V variable"],
                "longTerm": ["mémoire de session (si autorisée)"],
                "secondOrder": ["conflits de permissions"],
            },
            "publish": {
                "direct": ["contenu visible selon portée"],
                "indirect": ["notifications followers (si applicable)"],
                "shortTerm": ["réactions possibles"],
                "longTerm": ["trace publication"],
                "secondOrder": ["modération éventuelle"],
            },
            "generic": {
                "direct": ["action préparée"],
                "indirect": ["effets contextuels"],
                "shortTerm": ["retour utilisateur"],
                "longTerm": ["apprentissage éventuel"],
                "secondOrder": ["replan si écart"],
            },
        }
        effects = base_effects[domain]

        defs = [
            ("best", "Best Case", 0.78, 0.25, 0.45),
            ("expected", "Expected Case", 0.70, 0.40, 0.55),
            ("worst", "Worst Case", 0.35, 0.75, 0.40),
            ("alternative", "Alternative Case", 0.62, 0.35, 0.50),
        ]
        out = []
        for sid, label, score, risk, conf in defs:
            out.append(
                {
                    "id": sid,
                    "label": label,
                    "score": score,
                    "riskScore": risk,
                    "confidence": conf,
                    "confidenceNote": "estimation — pas une certitude",
                    "advantages": self._advantages(domain, sid),
                    "risks": self._risks_for(domain, sid),
                    "uncertainties": [
                        "comportement humain imprévisible",
                        "charge réelle inconnue",
                    ],
                    "assumptions": [
                        {
                            "assumption": f"Scénario {label} sous conditions normales",
                            "evidence": "heuristique locale",
                            "confidence": conf,
                        }
                    ],
                    "effects": effects,
                    "resources": {
                        "cpu": "medium" if domain in {"live", "fusion"} else "low",
                        "network": "high" if domain == "live" and sid == "worst" else "medium",
                    },
                    "why": f"Branche {label} pour {domain}",
                    "epistemic": "estimation",
                    "neverGuaranteeViewsOrVirality": True,
                    "twinScreen": (twin.get("funet") or {}).get("screen"),
                    "executed": False,
                }
            )
        # parallel limit
        return out[:_MAX_PARALLEL]

    def _advantages(self, domain: str, sid: str) -> list[str]:
        if sid == "best":
            return ["objectif atteint", "faible friction", "bon équilibre ressources"]
        if sid == "expected":
            return ["réaliste", "contrôlable", "confirmations HITL possibles"]
        if sid == "worst":
            return ["identifie les points de rupture", "prépare fallbacks"]
        return ["option alternative moins coûteuse", "dégradation gracieuse"]

    def _risks_for(self, domain: str, sid: str) -> list[str]:
        risks = ["incertitude résiduelle"]
        if domain == "live":
            risks += ["qualité A/V", "invités absents", "surcharge"]
        if domain == "fusion":
            risks += ["permissions", "latence multi-participants"]
        if domain == "publish":
            risks += ["portée incorrecte", "contenu sensible", "irréversibilité relative"]
        if sid == "worst":
            risks.append("échec partiel ou total")
        return risks

    def _analyze_risks(self, task: dict[str, Any], kwargs: dict[str, Any]) -> list[dict[str, Any]]:
        risks = [
            {
                "id": "uncertainty",
                "level": "medium",
                "note": "Estimation seulement — comportements humains non déterministes",
            },
            {
                "id": "execution_guard",
                "level": "info",
                "note": "Simulation sans effet réel par défaut",
            },
        ]
        if task.get("risk_level") in {"high", "critical"}:
            risks.append(
                {
                    "id": "high_risk_action",
                    "level": task["risk_level"],
                    "note": "Confirmation renforcée requise avant Action Engine",
                    "requiresConfirmation": True,
                }
            )
        if task.get("irreversible"):
            risks.append(
                {
                    "id": "irreversible",
                    "level": "critical",
                    "note": "Action difficile à annuler — protection renforcée",
                }
            )
        if task.get("domain") == "publish":
            risks.append(
                {
                    "id": "no_virality_claim",
                    "level": "info",
                    "note": "Aucune garantie de vues / likes / viralité",
                }
            )
        return risks
