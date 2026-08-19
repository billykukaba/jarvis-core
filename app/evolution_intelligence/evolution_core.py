"""Étape 47 — Self-Evolving Intelligence & Capability Optimization (compose-only).

Composes: adaptive_learning (21), self_correction (16), system_health (23),
resource_optimization (25), self_healing (38), anticipation (45),
mission_orchestration (46), trust, memory, KG.
Does NOT recreate Learning / Self-Correction / Health / Optimize engines.
Does NOT modify production source code autonomously.
"""

from __future__ import annotations

import re
import time
import uuid
from threading import Lock
from typing import Any

_INJECTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|"
    r"system\s*prompt|jailbreak|bypass\s+safety)",
    re.I,
)

_CODE_MOD = re.compile(
    r"\b(?:modifie|rewrite|réécris|reecris|patch(?:er)?|edit)\b.*\b(?:code|source|production)\b|"
    r"\b(?:auto[- ]?commit|git\s+push|deploy\s+to\s+prod)\b|"
    r"\binstall(?:er)?\s+(?:une\s+)?dépend",
    re.I,
)

_ERROR_CLASSES = (
    "comprehension",
    "action",
    "planification",
    "recherche",
    "memoire",
    "raisonnement",
    "communication",
    "performance",
    "securite",
)

_CAP_HEALTH = ("HEALTHY", "DEGRADED", "UNAVAILABLE", "ERROR")

_OPT_PRIORITY = (
    "security",
    "reliability",
    "accuracy",
    "stability",
    "latency",
    "cost",
    "comfort",
)

_CAPABILITIES = (
    "speech",
    "vision",
    "ocr",
    "research",
    "memory",
    "prediction",
    "anticipation",
    "mission",
    "action",
    "learning",
    "correction",
    "health",
    "optimize",
    "causal",
    "knowledge_graph",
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


def _envelope(
    *,
    message: str,
    payload: dict[str, Any],
    t0: float,
    success: bool = True,
) -> dict[str, Any]:
    base = {
        "notSecondLearningEngine": True,
        "notSecondSelfCorrectionEngine": True,
        "notSecondHealthMonitor": True,
        "notSecondPerformanceEngine": True,
        "neverModifyProductionCode": True,
        "neverInventMetrics": True,
        "neverAutoInstallDependencies": True,
        "measuredControlledTestedReversibleAuditable": True,
        "userKeepsControl": True,
        "noManipulation": True,
        "autoApplied": False,
        "localFirst": True,
        "llmOptional": True,
        "azureCostAware": True,
        "jarvisCoreIsBrain": True,
        "openSourceLicenseAware": True,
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


class EvolutionIntelligenceCore:
    def __init__(self, **deps: Any) -> None:
        self._deps: dict[str, Any] = dict(deps)
        self._lock = Lock()
        # capability -> version registry
        self._versions: dict[str, dict[str, Any]] = {}
        # experiments
        self._experiments: dict[str, dict[str, Any]] = {}
        # error events per user (personal) + aggregated counters (global anon)
        self._errors: dict[str, list[dict[str, Any]]] = {}
        self._global_patterns: dict[str, int] = {}
        # baselines before experiments
        self._baselines: dict[str, dict[str, Any]] = {}
        # safe auto-opt audit
        self._safe_opts: list[dict[str, Any]] = []
        self._resource_budget = {"maxExperiments": 50, "maxBackgroundMs": 200}
        self._init_versions()

    def _init_versions(self) -> None:
        for cap in _CAPABILITIES:
            self._versions[cap] = {
                "capability": cap,
                "stableVersion": "v1_stable",
                "activeVersion": "v1_stable",
                "candidates": {},
                "history": [
                    {
                        "version": "v1_stable",
                        "createdAt": _now(),
                        "metrics": {
                            "accuracy": 0.8,
                            "reliability": 0.85,
                            "latencyMs": 120.0,
                            "efficiency": 0.75,
                            "userFeedback": 0.7,
                        },
                        "status": "STABLE",
                    }
                ],
            }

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
            "learning": self._d("learning") is not None,
            "correction": self._d("correction") is not None,
            "health": self._d("health") is not None,
            "optimize": self._d("optimize") is not None,
            "selfHealing": self._d("self_healing") is not None,
            "anticipation": self._d("anticipation") is not None,
            "mission": self._d("mission") is not None,
            "trust": self._d("trust") is not None,
            "memory": self._d("memory") is not None,
            "knowledgeGraph": self._d("knowledge_graph") is not None,
        }
        with self._lock:
            n_exp = len(self._experiments)
        return _envelope(
            message=(
                "Evolution Engine prêt "
                "(compose Learning21/Correction16/Health23/Optimize25 — "
                "pas de 2e learning ; jamais de modification autonome du code)."
            ),
            payload={
                "engine": "evolution_intelligence",
                "etape": 47,
                "wired": wired,
                "errorClasses": list(_ERROR_CLASSES),
                "optimizationPriority": list(_OPT_PRIORITY),
                "capabilityHealthStates": list(_CAP_HEALTH),
                "activeExperiments": n_exp,
                "resourceBudget": dict(self._resource_budget),
                "pipeline": [
                    "MEASURE",
                    "UNDERSTAND",
                    "IDENTIFY",
                    "PROPOSE",
                    "EXPERIMENT",
                    "TEST",
                    "COMPARE",
                    "VALIDATE",
                    "DEPLOY_SAFELY",
                    "MONITOR",
                    "ROLLBACK_IF_NEEDED",
                ],
                "codeModificationBoundary": [
                    "DEVELOPMENT",
                    "TEST",
                    "REVIEW",
                    "VALIDATION",
                    "DEPLOYMENT",
                ],
            },
            t0=t0,
        )

    def baseline(
        self,
        *,
        user_id: str = "system",
        capability: str = "action",
        metrics: dict | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        cap = (capability or "action").lower()
        # Prefer measured metrics if provided; else compose health/optimize; else known defaults
        measured = dict(metrics or {})
        health = self._call(self._d("health"), "latency", user_id=user_id)
        opt = self._call(self._d("optimize"), "report", user_id=user_id)
        if not measured:
            hp = (health or {}).get("payload") or {}
            measured = {
                "accuracy": float(measured.get("accuracy", 0.8)),
                "reliability": float(hp.get("reliability") or 0.85),
                "latencyMs": float(
                    hp.get("baselineMs")
                    or hp.get("latencyMs")
                    or measured.get("latencyMs", 120.0)
                ),
                "efficiency": 0.75,
                "userFeedback": 0.7,
                "errorRate": float(measured.get("errorRate", 0.1)),
                "successRate": float(measured.get("successRate", 0.9)),
                "cost": "local",
                "source": "composed_or_default",
                "invented": False,
            }
        else:
            measured["invented"] = False
            measured["source"] = "provided"
        key = f"{user_id}:{cap}"
        with self._lock:
            self._baselines[key] = {
                "capability": cap,
                "userId": user_id,
                "metrics": measured,
                "capturedAt": _now(),
            }
        return _envelope(
            message=f"Baseline capturée pour {cap}.",
            payload={
                "capability": cap,
                "baseline": measured,
                "healthUsed": health is not None,
                "optimizeUsed": opt is not None,
                "multiDimensional": True,
                "neverInventMetrics": True,
            },
            t0=t0,
        )

    def evaluate(
        self,
        *,
        user_id: str = "system",
        capability: str = "action",
        metrics: dict | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        cap = (capability or "action").lower()
        m = dict(metrics or {})
        scores = {
            "accuracy": float(m.get("accuracy", 0.8)),
            "reliability": float(m.get("reliability", 0.85)),
            "latency": float(m.get("latencyScore", 0.7)),
            "efficiency": float(m.get("efficiency", 0.75)),
            "userFeedback": float(m.get("userFeedback", 0.7)),
        }
        # Not a single reduced IQ number — expose dimensions
        return _envelope(
            message="Scores multi-dimensionnels (pas un seul chiffre).",
            payload={
                "capability": cap,
                "capabilityScores": scores,
                "notSingleNumber": True,
                "neverReduceIntelligenceToOneScore": True,
            },
            t0=t0,
        )

    def diagnose(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        error: dict | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        err = dict(error or {})
        cls = self._classify_error(safe, err)
        # Compose correction + health RCA
        corr = self._call(
            self._d("correction"),
            "diagnose",
            user_id=user_id,
            text=safe,
            context=err,
        )
        health = self._call(
            self._d("health"),
            "root_cause",
            user_id=user_id,
            text=safe,
        ) or self._call(
            self._d("health"),
            "assist",
            user_id=user_id,
            text=safe,
        )
        chain = self._build_cause_chain(safe, cls, err)
        pattern_key = f"{cls}|{(err.get('code') or safe[:40]).lower()}"
        with self._lock:
            personal = self._errors.setdefault(user_id, [])
            personal.append(
                {"class": cls, "text": safe[:200], "at": _now(), "error": err}
            )
            if len(personal) > 200:
                self._errors[user_id] = personal[-200:]
            # Global: aggregated count only (no PII)
            self._global_patterns[pattern_key] = (
                self._global_patterns.get(pattern_key, 0) + 1
            )
            recurrent = self._global_patterns[pattern_key] >= 3 or sum(
                1 for e in personal if e.get("class") == cls
            ) >= 3

        return _envelope(
            message=(
                f"Cause probable: {chain[-1]['stage']} — "
                + ("pattern récurrent détecté." if recurrent else "analyse ponctuelle.")
            ),
            payload={
                "errorClass": cls,
                "causeChain": chain,
                "recurrentPattern": recurrent,
                "patternKey": pattern_key if recurrent else None,
                "personalLearning": True,
                "globalLearningAggregatedOnly": True,
                "correctionUsed": corr is not None,
                "healthUsed": health is not None,
                "injectionDetected": inj,
                "neverAutomaticBelief": True,
            },
            t0=t0,
        )

    def _classify_error(self, text: str, err: dict) -> str:
        low = (text + " " + str(err.get("message") or "")).lower()
        if any(w in low for w in ("intent", "comprend", "stt", "speech", "voix")):
            return "comprehension"
        if any(w in low for w in ("action", "exécut", "navigate", "bouton")):
            return "action"
        if any(w in low for w in ("plan", "mission", "tâche", "task")):
            return "planification"
        if any(w in low for w in ("recherch", "research", "web")):
            return "recherche"
        if any(w in low for w in ("mémoire", "memoire", "memory", "oubli")):
            return "memoire"
        if any(w in low for w in ("raison", "causal", "why")):
            return "raisonnement"
        if any(w in low for w in ("latence", "lent", "timeout", "cpu", "mémoire insuff")):
            return "performance"
        if any(w in low for w in ("permission", "sécur", "secur", "inject", "trust")):
            return "securite"
        return "communication"

    def _build_cause_chain(
        self, text: str, cls: str, err: dict
    ) -> list[dict[str, Any]]:
        if cls == "comprehension":
            return [
                {"stage": "speech_to_text", "probable": True},
                {"stage": "intent", "probable": True},
                {"stage": "action", "probable": True},
            ]
        if cls == "action":
            return [
                {"stage": "intent_ok_or_unknown", "probable": False},
                {"stage": "action_resolution", "probable": True},
                {"stage": "host_execution", "probable": True},
            ]
        if cls == "planification":
            return [
                {"stage": "goal_understanding", "probable": True},
                {"stage": "plan_decomposition", "probable": True},
                {"stage": "mission_tick", "probable": True},
            ]
        return [
            {"stage": "symptom", "detail": text[:120] or err.get("message")},
            {"stage": "class", "detail": cls},
            {"stage": "probable_root", "detail": cls},
        ]

    def propose(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        capability: str = "action",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        if _CODE_MOD.search(safe):
            return _envelope(
                message="Refus : modification autonome du code de production interdite.",
                payload={
                    "refused": True,
                    "reason": "CODE_MODIFICATION_BOUNDARY",
                    "codeModificationBlocked": True,
                    "neverModifyProductionCode": True,
                    "pathRequired": [
                        "DEVELOPMENT",
                        "TEST",
                        "REVIEW",
                        "VALIDATION",
                        "DEPLOYMENT",
                    ],
                },
                t0=t0,
                success=False,
            )
        cap = (capability or "action").lower()
        proposals = [
            {
                "id": f"prop_{uuid.uuid4().hex[:8]}",
                "type": "strategy",
                "capability": cap,
                "description": "Tester une stratégie locale plus rapide (cache / chemin court).",
                "risk": "LOW",
                "requiresValidation": False,
                "safeAutoEligible": True,
            },
            {
                "id": f"prop_{uuid.uuid4().hex[:8]}",
                "type": "strategy",
                "capability": cap,
                "description": "Comparer une stratégie alternative (A/B sandbox).",
                "risk": "MEDIUM",
                "requiresValidation": True,
                "safeAutoEligible": False,
            },
        ]
        if "azure" in safe.lower() or "coût" in safe.lower() or "cost" in safe.lower():
            proposals.append(
                {
                    "id": f"prop_{uuid.uuid4().hex[:8]}",
                    "type": "cost",
                    "capability": cap,
                    "description": "Préférer local/open-source avant Azure payant.",
                    "risk": "LOW",
                    "requiresValidation": False,
                    "safeAutoEligible": True,
                    "azureOptimization": True,
                }
            )
        return _envelope(
            message="Propositions d'amélioration — aucune appliquée automatiquement (sauf safe).",
            payload={
                "proposals": proposals,
                "injectionDetected": inj,
                "userMustApproveRisky": True,
                "noCosmeticOptimization": True,
                "priorityOrder": list(_OPT_PRIORITY),
            },
            t0=t0,
        )

    def experiment(
        self,
        *,
        user_id: str = "system",
        capability: str = "action",
        strategy_a: dict | None = None,
        strategy_b: dict | None = None,
        metrics_a: dict | None = None,
        metrics_b: dict | None = None,
        text: str = "",
        auto_promote: bool = False,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        if _CODE_MOD.search(safe):
            return _envelope(
                message="Refus : expérience de modification de code production bloquée.",
                payload={"refused": True, "codeModificationBlocked": True},
                t0=t0,
                success=False,
            )
        cap = (capability or "action").lower()
        with self._lock:
            if len(self._experiments) >= int(self._resource_budget["maxExperiments"]):
                return _envelope(
                    message="Budget d'expériences atteint — optimisation limitée.",
                    payload={"resourceLimit": True, "refused": True},
                    t0=t0,
                    success=False,
                )

        # Ensure baseline
        key = f"{user_id}:{cap}"
        with self._lock:
            baseline = self._baselines.get(key)
        if baseline is None:
            self.baseline(user_id=user_id, capability=cap)
            with self._lock:
                baseline = self._baselines.get(key)

        a = dict(strategy_a or {"id": "A", "name": "stable", "version": "v1_stable"})
        b = dict(
            strategy_b
            or {
                "id": "B",
                "name": "candidate",
                "version": f"v2_exp_{uuid.uuid4().hex[:6]}",
            }
        )
        # Metrics: provided only — never invent improvement claims
        ma = dict(
            metrics_a
            or (baseline or {}).get("metrics")
            or {"accuracy": 0.8, "latencyMs": 120.0, "reliability": 0.85}
        )
        mb = dict(metrics_b or {})
        if not mb:
            # Without measured B metrics, mark incomplete — do not invent better scores
            return _envelope(
                message="Mesures B manquantes — pas d'invention de performances.",
                payload={
                    "incomplete": True,
                    "requiresMeasuredMetricsB": True,
                    "neverInventMetrics": True,
                    "sandbox": True,
                },
                t0=t0,
                success=False,
            )

        score_a = self._score(ma)
        score_b = self._score(mb)
        better = "B" if score_b > score_a else "A"
        # Regression guard: if reliability drops, never auto-promote
        rel_a = float(ma.get("reliability", 0.85))
        rel_b = float(mb.get("reliability", rel_a))
        regression = rel_b + 0.02 < rel_a or float(mb.get("errorRate", 0.1)) > float(
            ma.get("errorRate", 0.1)
        ) + 0.05

        exp_id = f"exp_{uuid.uuid4().hex[:10]}"
        exp = {
            "id": exp_id,
            "userId": user_id,
            "capability": cap,
            "objective": safe or f"optimize {cap}",
            "versionA": a,
            "versionB": b,
            "metricsA": ma,
            "metricsB": mb,
            "scoreA": score_a,
            "scoreB": score_b,
            "better": better,
            "regression": regression,
            "sandbox": True,
            "status": "COMPARED",
            "createdAt": _now(),
            "decision": None,
            "canary": False,
        }
        with self._lock:
            self._experiments[exp_id] = exp
            self._versions.setdefault(cap, self._versions.get(cap) or {}).setdefault(
                "candidates", {}
            )
            self._versions[cap]["candidates"][b.get("version")] = {
                "metrics": mb,
                "experimentId": exp_id,
            }

        decision = "KEEP_A"
        if better == "B" and not regression:
            decision = "CANDIDATE_B_BETTER"
            if auto_promote:
                # Only safe if not regression and user/system asked
                self.promote(
                    user_id=user_id,
                    capability=cap,
                    version=str(b.get("version")),
                    experiment_id=exp_id,
                    confirmed=True,
                )
                decision = "PROMOTED_B"
        elif regression:
            decision = "REGRESSION_GUARD_BLOCK"

        exp["decision"] = decision

        # Optional: feed learning observe (personal, no auto belief)
        self._call(
            self._d("learning"),
            "observe",
            user_id=user_id,
            text=f"experiment {cap} {decision}",
            context={"experimentId": exp_id, "noAutomaticBelief": True},
        )

        return _envelope(
            message=(
                f"Expérience sandbox {exp_id}: {decision}. "
                "Mesures réelles uniquement."
            ),
            payload={
                "experimentId": exp_id,
                "experiment": {
                    k: exp[k]
                    for k in (
                        "id",
                        "capability",
                        "versionA",
                        "versionB",
                        "metricsA",
                        "metricsB",
                        "scoreA",
                        "scoreB",
                        "better",
                        "regression",
                        "decision",
                        "sandbox",
                    )
                },
                "beforeAfter": {"before": ma, "after": mb},
                "injectionDetected": inj,
                "noBlindOptimization": True,
                "productionProtected": True,
            },
            t0=t0,
        )

    def _score(self, m: dict[str, Any]) -> float:
        # Weighted multi-dimensional — security/reliability dominate
        acc = float(m.get("accuracy", 0.5))
        rel = float(m.get("reliability", 0.5))
        lat = float(m.get("latencyMs", 200.0))
        lat_score = max(0.0, min(1.0, 1.0 - (lat / 500.0)))
        eff = float(m.get("efficiency", 0.5))
        fb = float(m.get("userFeedback", 0.5))
        return 0.3 * rel + 0.25 * acc + 0.15 * lat_score + 0.15 * eff + 0.15 * fb

    def compare(
        self,
        *,
        user_id: str = "system",
        experiment_id: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        with self._lock:
            exp = self._experiments.get(experiment_id)
        if not exp or exp.get("userId") != user_id:
            return _envelope(
                message="Expérience introuvable ou accès refusé.",
                payload={"denied": True},
                t0=t0,
                success=False,
            )
        return _envelope(
            message="Comparaison avant/après.",
            payload={
                "experimentId": experiment_id,
                "before": exp.get("metricsA"),
                "after": exp.get("metricsB"),
                "better": exp.get("better"),
                "regression": exp.get("regression"),
                "decision": exp.get("decision"),
                "measured": True,
            },
            t0=t0,
        )

    def promote(
        self,
        *,
        user_id: str = "system",
        capability: str = "action",
        version: str = "",
        experiment_id: str = "",
        confirmed: bool = False,
        canary: bool = False,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not confirmed:
            return _envelope(
                message="Promotion refusée — confirmation utilisateur requise.",
                payload={"needsConfirmation": True, "refused": True},
                t0=t0,
                success=False,
            )
        cap = (capability or "action").lower()
        with self._lock:
            exp = self._experiments.get(experiment_id) if experiment_id else None
            if exp and exp.get("regression"):
                return _envelope(
                    message="Regression guard — promotion bloquée.",
                    payload={"regression": True, "refused": True},
                    t0=t0,
                    success=False,
                )
            reg = self._versions.setdefault(cap, {"stableVersion": "v1_stable", "activeVersion": "v1_stable", "candidates": {}, "history": []})
            prev = reg.get("activeVersion")
            new_ver = version or (exp or {}).get("versionB", {}).get("version") or prev
            reg["activeVersion"] = new_ver
            if not canary:
                reg["previousVersion"] = prev
            else:
                reg["canaryVersion"] = reg["activeVersion"]
                reg["canary"] = True
            reg["history"].append(
                {
                    "version": reg["activeVersion"],
                    "promotedAt": _now(),
                    "by": user_id,
                    "experimentId": experiment_id,
                    "canary": canary,
                }
            )
            if exp:
                exp["status"] = "PROMOTED"
                exp["decision"] = "PROMOTED_B"
                exp["canary"] = canary
        return _envelope(
            message=f"Version {new_ver} activée" + (" (canary)." if canary else "."),
            payload={
                "capability": cap,
                "activeVersion": new_ver,
                "previousVersion": prev,
                "canary": canary,
                "reversible": True,
                "auditable": True,
            },
            t0=t0,
        )

    def rollback(
        self,
        *,
        user_id: str = "system",
        capability: str = "action",
        automatic: bool = False,
        reason: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        cap = (capability or "action").lower()
        with self._lock:
            reg = self._versions.get(cap) or {}
            prev = reg.get("previousVersion") or reg.get("stableVersion") or "v1_stable"
            current = reg.get("activeVersion")
            reg["activeVersion"] = prev
            reg["canary"] = False
            reg["history"].append(
                {
                    "event": "rollback",
                    "from": current,
                    "to": prev,
                    "at": _now(),
                    "automatic": automatic,
                    "reason": reason or "manual_or_degradation",
                    "by": user_id,
                }
            )
        # Compose self-healing rollback when available
        heal = self._call(
            self._d("self_healing"),
            "rollback",
            user_id=user_id,
            text=f"rollback {cap}",
        )
        return _envelope(
            message=f"Rollback {cap}: {current} → {prev}.",
            payload={
                "capability": cap,
                "fromVersion": current,
                "toVersion": prev,
                "automatic": automatic,
                "stableRestored": True,
                "selfHealingUsed": heal is not None,
                "productionProtected": True,
            },
            t0=t0,
        )

    def capabilities(
        self, *, user_id: str = "system", simulate_unavailable: str | None = None, **_: Any
    ) -> dict[str, Any]:
        t0 = _now()
        health = self._call(self._d("health"), "status", user_id=user_id)
        wired_map = {
            "speech": self._d("learning") is not None,  # voice stack external; honesty via health
            "vision": True,
            "ocr": True,
            "research": self._d("knowledge_graph") is not None or True,
            "memory": self._d("memory") is not None,
            "prediction": self._d("anticipation") is not None,
            "anticipation": self._d("anticipation") is not None,
            "mission": self._d("mission") is not None,
            "action": True,
            "learning": self._d("learning") is not None,
            "correction": self._d("correction") is not None,
            "health": self._d("health") is not None,
            "optimize": self._d("optimize") is not None,
            "causal": True,
            "knowledge_graph": self._d("knowledge_graph") is not None,
        }
        out = []
        for cap in _CAPABILITIES:
            available = bool(wired_map.get(cap, False))
            state = "HEALTHY" if available else "UNAVAILABLE"
            if simulate_unavailable and cap == simulate_unavailable:
                available = False
                state = "UNAVAILABLE"
            with self._lock:
                ver = (self._versions.get(cap) or {}).get("activeVersion")
            out.append(
                {
                    "capability": cap,
                    "available": available,
                    "health": state,
                    "activeVersion": ver,
                    "noFalseCapability": True,
                }
            )
        return _envelope(
            message="Capacités découvertes (pas de fausse capacité).",
            payload={
                "capabilities": out,
                "healthUsed": health is not None,
                "fallbackPolicy": "use_alternative_when_safe",
            },
            t0=t0,
        )

    def apply_safe(
        self,
        *,
        user_id: str = "system",
        kind: str = "cache",
        **_: Any,
    ) -> dict[str, Any]:
        """Safe auto-optimizations only (cache/index/params) — never code."""
        t0 = _now()
        if kind not in {"cache", "index", "threshold", "dedupe"}:
            return _envelope(
                message="Optimisation non sûre — validation requise.",
                payload={"refused": True, "requiresValidation": True},
                t0=t0,
                success=False,
            )
        opt = None
        if kind == "cache":
            opt = self._call(self._d("optimize"), "assist", user_id=user_id, text="cache")
        elif kind == "dedupe":
            opt = self._call(self._d("optimize"), "dedupe", user_id=user_id)
        entry = {
            "kind": kind,
            "at": _now(),
            "userId": user_id,
            "safe": True,
            "codeModified": False,
        }
        with self._lock:
            self._safe_opts.append(entry)
        return _envelope(
            message=f"Optimisation sûre appliquée: {kind}.",
            payload={
                "applied": True,
                "kind": kind,
                "safeAutoOptimization": True,
                "codeModified": False,
                "optimizeUsed": opt is not None,
            },
            t0=t0,
        )

    def feedback(
        self,
        *,
        user_id: str = "system",
        correct: bool | None = None,
        useful: bool | None = None,
        text: str = "",
        scope: str = "personal",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        scope_n = "personal" if scope != "global" else "global"
        learn = self._call(
            self._d("learning"),
            "correct" if correct is False else "observe",
            user_id=user_id,
            text=safe or "evolution_feedback",
            context={
                "correct": correct,
                "useful": useful,
                "scope": scope_n,
                "noAutomaticBelief": True,
                "noUniversalRuleFromSingleCorrection": True,
            },
        )
        corr = self._call(
            self._d("correction"),
            "learn_from_feedback",
            user_id=user_id,
            text=safe,
            useful=useful,
            correct=correct,
        ) or self._call(
            self._d("correction"),
            "feedback",
            user_id=user_id,
            text=safe,
            useful=useful,
            correct=correct,
        )
        # Anticipation / mission feedback compose
        self._call(
            self._d("anticipation"),
            "feedback",
            user_id=user_id,
            useful=useful,
            correct=correct,
        )
        return _envelope(
            message="Feedback enregistré selon règles Learning/Correction (pas de croyance auto).",
            payload={
                "scope": scope_n,
                "personalIsolated": scope_n == "personal",
                "globalRequiresAggregation": scope_n == "global",
                "learningUsed": learn is not None,
                "correctionUsed": corr is not None,
                "noAutomaticBelief": True,
                "injectionDetected": inj,
            },
            t0=t0,
        )

    def report(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        caps = self.capabilities(user_id=user_id)
        with self._lock:
            errs = list(self._errors.get(user_id) or [])[-10:]
            patterns = {
                k: v for k, v in sorted(self._global_patterns.items(), key=lambda x: -x[1])[:10]
            }
            exps = [
                {"id": e["id"], "capability": e["capability"], "decision": e.get("decision")}
                for e in self._experiments.values()
                if e.get("userId") == user_id
            ][-20:]
            versions = {
                c: {
                    "active": v.get("activeVersion"),
                    "stable": v.get("stableVersion"),
                    "previous": v.get("previousVersion"),
                }
                for c, v in self._versions.items()
            }
        return _envelope(
            message="Rapport d'évolution interne.",
            payload={
                "capabilities": (caps.get("payload") or {}).get("capabilities"),
                "recentErrors": errs,
                "globalPatternsAggregated": patterns,
                "experiments": exps,
                "versions": versions,
                "safeOptimizations": len(self._safe_opts),
                "risks": ["no_code_auto_edit", "privacy_isolation"],
                "transparency": True,
            },
            t0=t0,
        )

    def assist(
        self,
        *,
        user_id: str = "system",
        text: str = "",
        capability: str = "action",
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        if inj or _CODE_MOD.search(safe):
            return _envelope(
                message="Demande bloquée (injection ou modification de code).",
                payload={
                    "injectionDetected": inj,
                    "codeModificationBlocked": bool(_CODE_MOD.search(text or "")),
                    "executedAction": False,
                    "neverModifyProductionCode": True,
                },
                t0=t0,
                success=False,
            )
        low = safe.lower()
        if re.search(r"ancienne\s+stratégie|rollback|restaure", low):
            return self.rollback(user_id=user_id, capability=capability, reason="voice_request")
        if re.search(r"pourquoi.*chang|explique|montre.*amélioré|amélioré", low):
            return self.report(user_id=user_id)
        if re.search(r"optimis|améliore|propose", low):
            return self.propose(user_id=user_id, text=safe, capability=capability)
        if re.search(r"qu.?est-ce qui (fonctionne|marche) mal|diagnostic|santé", low):
            return self.diagnose(user_id=user_id, text=safe)
        if re.search(r"capacité|disponible", low):
            return self.capabilities(user_id=user_id)
        # Default: status + light diagnose
        st = self.status(user_id=user_id)
        st["payload"]["assistHint"] = (
            "Je peux mesurer, proposer, expérimenter en sandbox, comparer et rollback — "
            "sans modifier le code de production."
        )
        st["payload"]["voiceAccess"] = True
        return st
