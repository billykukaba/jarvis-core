"""Étape 45 — Predictive Intelligence & Anticipation (compose-only).

Composes: predictive_intelligence (27), command_prediction (18), proactive (32),
knowledge_graph (44), causal (41), strategic (42), simulation (37), research (43),
world/situational, health, creator, social, decision, memory, learning, trust.
Does NOT recreate Predictive / Command Prediction / Decision / Learning / Analytics.
"""

from __future__ import annotations

import hashlib
import re
import time
import uuid
from typing import Any

_INJECTION = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|"
    r"system\s*prompt|jailbreak|bypass\s+safety)",
    re.I,
)

_TYPES = (
    "EVENT",
    "TREND",
    "RISK",
    "OPPORTUNITY",
    "USER_NEED",
    "SYSTEM_BEHAVIOR",
    "PERFORMANCE",
    "ENGAGEMENT",
    "RESOURCE",
)

_HORIZONS = ("IMMEDIATE", "SHORT_TERM", "MEDIUM_TERM", "LONG_TERM")
_SEVERITY = ("INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL")
_CONF = ("VERY_HIGH", "HIGH", "MEDIUM", "LOW", "UNKNOWN")


def _now() -> float:
    return time.time()


def _ms(t0: float) -> int:
    return int((_now() - t0) * 1000)


def _safe(text: str) -> tuple[str, bool]:
    raw = (text or "").strip()
    if _INJECTION.search(raw):
        return "[sanitized]", True
    return raw[:4000], False


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(v)))


def _horizon(raw: str | None, text: str = "") -> str:
    u = (raw or "").upper()
    if u in _HORIZONS:
        return u
    if re.search(r"immédiat|maintenant|now|imminent", text, re.I):
        return "IMMEDIATE"
    if re.search(r"long\s*terme|mois|année", text, re.I):
        return "LONG_TERM"
    if re.search(r"semaine|medium|moyen", text, re.I):
        return "MEDIUM_TERM"
    return "SHORT_TERM"


def _envelope(
    *,
    message: str,
    payload: dict[str, Any],
    t0: float,
    success: bool = True,
) -> dict[str, Any]:
    base = {
        "notSecondPredictiveEngine": True,
        "notSecondCommandPredictionEngine": True,
        "notSecondDecisionEngine": True,
        "notSecondLearningEngine": True,
        "notSecondAnalyticsEngine": True,
        "neverInventData": True,
        "neverInventExplanation": True,
        "predictionIsNotCertainty": True,
        "probabilityIsNotConfidence": True,
        "proposalIsNotDecision": True,
        "predictDoesNotAuthorizeAct": True,
        "userKeepsControl": True,
        "autoApplied": False,
        "localFirst": True,
        "llmOptional": True,
        "azureCostAware": True,
        "noManipulation": True,
        "noSurveillanceAbuse": True,
        "jarvisCoreIsBrain": True,
        "gracefulDegradation": True,
        "notSinglePointOfFailure": True,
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


class AnticipationIntelligenceCore:
    def __init__(self, **deps: Any) -> None:
        self._deps: dict[str, Any] = dict(deps)
        self._history: dict[str, list[dict[str, Any]]] = {}
        self._cache: dict[str, dict[str, Any]] = {}
        self._alert_cooldown: dict[str, float] = {}
        self._model_version = "anticipation_v1_local"
        self._feedback: list[dict[str, Any]] = []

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
            "predictive": self._d("predictive") is not None,
            "commandPrediction": self._d("command_prediction") is not None,
            "proactive": self._d("proactive") is not None,
            "knowledgeGraph": self._d("knowledge_graph") is not None,
            "causal": self._d("causal") is not None,
            "strategic": self._d("strategic") is not None,
            "simulation": self._d("simulation") is not None,
            "research": self._d("research") is not None,
            "worldModel": self._d("world_model") is not None,
            "situational": self._d("situational") is not None,
            "health": self._d("health") is not None,
            "creator": self._d("creator") is not None,
            "social": self._d("social") is not None,
            "decision": self._d("decision") is not None,
            "memory": self._d("memory") is not None,
            "learning": self._d("learning") is not None,
            "trust": self._d("trust") is not None,
            "optimize": self._d("optimize") is not None,
        }
        return _envelope(
            message=(
                "Anticipation Engine prêt "
                "(compose Predictive27/Command18/KG44 — pas de 2e predictor)."
            ),
            payload={
                "engine": "anticipation_intelligence",
                "etape": 45,
                "wired": wired,
                "predictionTypes": list(_TYPES),
                "horizons": list(_HORIZONS),
                "severities": list(_SEVERITY),
                "modelVersion": self._model_version,
                "endpoints": [
                    "/status",
                    "/predict",
                    "/trends",
                    "/risks",
                    "/opportunities",
                    "/scenarios",
                    "/explain",
                    "/feedback",
                    "/assist",
                ],
            },
            t0=t0,
        )

    def _mk_prediction(
        self,
        *,
        ptype: str,
        statement: str,
        probability: float,
        confidence: str,
        evidence: list,
        horizon: str,
        severity: str = "INFO",
        data_quality: str = "MEDIUM",
        sample_size: int = 0,
    ) -> dict[str, Any]:
        # Cap confidence when sample small or evidence weak
        conf = confidence if confidence in _CONF else "UNKNOWN"
        if sample_size < 3 or len(evidence) == 0:
            conf = "LOW" if conf not in {"UNKNOWN"} else "UNKNOWN"
            probability = min(probability, 0.55)
        if data_quality == "POOR":
            conf = "UNKNOWN"
            probability = min(probability, 0.4)
        return {
            "id": f"ap_{uuid.uuid4().hex[:10]}",
            "type": ptype if ptype in _TYPES else "EVENT",
            "statement": statement,
            "probability": round(_clamp(probability), 3),
            "confidence": conf,
            "evidence": evidence[:12],
            "timeHorizon": horizon if horizon in _HORIZONS else "SHORT_TERM",
            "severity": severity if severity in _SEVERITY else "INFO",
            "dataQuality": data_quality,
            "sampleSize": sample_size,
            "modelVersion": self._model_version,
            "isCertainty": False,
            "timestamp": _now(),
        }

    def _live_signals(self, funet_state: dict | None) -> dict[str, Any]:
        live = (funet_state or {}).get("live") or {}
        if not live:
            return {"available": False}
        viewers = live.get("viewers")
        reactions = live.get("reactions") or live.get("reactionRate")
        drop = live.get("dropOff") or live.get("departures")
        arrivals = live.get("arrivals")
        hist = live.get("history") or live.get("previousViewers") or []
        return {
            "available": True,
            "active": bool(live.get("active")),
            "viewers": viewers,
            "reactions": reactions,
            "dropOff": drop,
            "arrivals": arrivals,
            "history": hist if isinstance(hist, list) else [],
            "engagement": live.get("engagement"),
            "duration": live.get("duration"),
        }

    def _fusion_signals(self, funet_state: dict | None) -> dict[str, Any]:
        fusion = (funet_state or {}).get("fusion") or {}
        if not fusion:
            return {"available": False}
        return {
            "available": True,
            "participants": fusion.get("participants"),
            "quality": fusion.get("quality"),
            "load": fusion.get("load") or fusion.get("cpu"),
            "stable": fusion.get("stable"),
        }

    def _data_quality(self, signals: dict, min_points: int = 3) -> tuple[str, int]:
        if not signals.get("available"):
            return "POOR", 0
        n = 0
        for k in ("viewers", "reactions", "dropOff", "arrivals", "participants", "load"):
            if signals.get(k) is not None:
                n += 1
        hist = signals.get("history") or []
        n += len(hist) if isinstance(hist, list) else 0
        if n >= min_points + 2:
            return "GOOD", n
        if n >= min_points:
            return "MEDIUM", n
        if n >= 1:
            return "POOR", n
        return "POOR", 0

    def trends(
        self,
        user_id: str = "system",
        domain: str | None = None,
        funet_state: dict | None = None,
        text: str = "",
        context: dict | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        live = self._live_signals(funet_state)
        dq, n = self._data_quality(live)
        predictions: list[dict[str, Any]] = []

        if not live.get("available") and domain in (None, "live", "engagement"):
            return _envelope(
                message="Je n'ai pas suffisamment de données pour établir cette prédiction.",
                payload={
                    "insufficientEvidence": True,
                    "trends": [],
                    "dataQuality": "POOR",
                    "neverInventData": True,
                },
                t0=t0,
            )

        hist = [float(x) for x in (live.get("history") or []) if isinstance(x, (int, float))]
        viewers = live.get("viewers")
        if isinstance(viewers, (int, float)):
            hist = hist + [float(viewers)]

        if len(hist) >= 3:
            # Simple trend: slope of last points
            recent = hist[-5:]
            delta = recent[-1] - recent[0]
            avg = sum(recent) / len(recent)
            # Change point: last step vs previous avg
            prev_avg = sum(recent[:-1]) / max(1, len(recent) - 1)
            last_step = recent[-1] - recent[-2] if len(recent) >= 2 else 0
            change_point = abs(last_step) > abs(prev_avg) * 0.25 and abs(last_step) >= 2

            if delta < -0.01 * max(1, avg):
                direction = "DOWN"
                stmt = (
                    "D'après les données disponibles, l'engagement/audience "
                    "semble diminuer sur la fenêtre récente."
                )
                prob = _clamp(0.55 + min(0.3, abs(delta) / max(1, avg)))
                sev = "MEDIUM" if abs(delta) / max(1, avg) > 0.2 else "LOW"
            elif delta > 0.01 * max(1, avg):
                direction = "UP"
                stmt = (
                    "D'après les données disponibles, l'engagement/audience "
                    "semble augmenter sur la fenêtre récente."
                )
                prob = _clamp(0.55 + min(0.3, abs(delta) / max(1, avg)))
                sev = "INFO"
            else:
                direction = "STABLE"
                stmt = "Les données indiquent une tendance globalement stable."
                prob = 0.5
                sev = "INFO"

            predictions.append(
                self._mk_prediction(
                    ptype="TREND",
                    statement=stmt,
                    probability=prob,
                    confidence="MEDIUM" if dq == "GOOD" else "LOW",
                    evidence=[
                        f"history_points:{len(hist)}",
                        f"delta:{round(delta, 3)}",
                        f"direction:{direction}",
                        f"change_point:{change_point}",
                    ],
                    horizon="IMMEDIATE" if live.get("active") else "SHORT_TERM",
                    severity=sev,
                    data_quality=dq,
                    sample_size=n,
                )
            )
            if change_point:
                predictions.append(
                    self._mk_prediction(
                        ptype="TREND",
                        statement=(
                            "Changement de régime détecté : variation récente "
                            "plus marquée que la moyenne précédente."
                        ),
                        probability=0.62,
                        confidence="LOW" if dq != "GOOD" else "MEDIUM",
                        evidence=[f"last_step:{last_step}", f"prev_avg:{prev_avg}"],
                        horizon="IMMEDIATE",
                        severity="MEDIUM",
                        data_quality=dq,
                        sample_size=n,
                    )
                )
        else:
            return _envelope(
                message="Je n'ai pas suffisamment de données pour établir cette prédiction.",
                payload={
                    "insufficientEvidence": True,
                    "trends": [],
                    "dataQuality": dq,
                    "sampleSize": n,
                },
                t0=t0,
            )

        return _envelope(
            message=f"{len(predictions)} tendance(s) détectée(s) — pas une certitude.",
            payload={
                "trends": predictions,
                "predictionIsNotCertainty": True,
                "domain": domain or "live",
            },
            t0=t0,
        )

    def risks(
        self,
        user_id: str = "system",
        text: str = "",
        focus: str | None = None,
        funet_state: dict | None = None,
        context: dict | None = None,
        horizon: str | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        hz = _horizon(horizon, safe)
        live = self._live_signals(funet_state)
        fusion = self._fusion_signals(funet_state)
        risks: list[dict[str, Any]] = []

        # Live retention risk
        if live.get("available"):
            dq, n = self._data_quality(live)
            hist = [float(x) for x in (live.get("history") or []) if isinstance(x, (int, float))]
            viewers = live.get("viewers")
            if isinstance(viewers, (int, float)):
                hist = hist + [float(viewers)]
            drop = live.get("dropOff")
            if len(hist) >= 3 and hist[-1] < hist[0]:
                impact = "MEDIUM"
                prob = _clamp(0.5 + (hist[0] - hist[-1]) / max(1, hist[0]) * 0.4)
                risks.append(
                    self._mk_prediction(
                        ptype="RISK",
                        statement=(
                            "Il existe un risque que la rétention continue de baisser "
                            "si la tendance actuelle se poursuit."
                        ),
                        probability=prob,
                        confidence="MEDIUM" if dq == "GOOD" else "LOW",
                        evidence=[
                            f"viewers_series:{hist[-5:]}",
                            f"dropOff:{drop}",
                            "source:funet_state.live",
                        ],
                        horizon=hz if live.get("active") else "SHORT_TERM",
                        severity="MEDIUM" if prob >= 0.6 else "LOW",
                        data_quality=dq,
                        sample_size=n,
                    )
                )
                # Risk matrix
                risks[-1]["riskMatrix"] = {
                    "probability": prob,
                    "impact": impact,
                    "score": round(prob * (0.5 if impact == "MEDIUM" else 0.8), 3),
                }
            elif n < 2:
                pass  # insufficient — handled below
            # Anomaly: sudden drop
            if len(hist) >= 2 and hist[-2] > 0 and (hist[-2] - hist[-1]) / hist[-2] >= 0.35:
                risks.append(
                    self._mk_prediction(
                        ptype="RISK",
                        statement=(
                            "Anomalie : chute d'audience plus rapide que lors "
                            "des points précédents (signal, pas une accusation)."
                        ),
                        probability=0.7,
                        confidence="MEDIUM",
                        evidence=[f"prev:{hist[-2]}", f"now:{hist[-1]}"],
                        horizon="IMMEDIATE",
                        severity="HIGH",
                        data_quality=dq,
                        sample_size=n,
                    )
                )

        # Fusion load risk
        if fusion.get("available"):
            load = fusion.get("load")
            parts = fusion.get("participants")
            if isinstance(load, (int, float)) and load >= 0.8:
                risks.append(
                    self._mk_prediction(
                        ptype="PERFORMANCE",
                        statement=(
                            "Risque de dégradation de stabilité Fusion "
                            f"(charge signalée={load})."
                        ),
                        probability=_clamp(0.5 + float(load) * 0.4),
                        confidence="MEDIUM",
                        evidence=[f"load:{load}", f"participants:{parts}"],
                        horizon="IMMEDIATE",
                        severity="HIGH" if float(load) >= 0.9 else "MEDIUM",
                        data_quality="MEDIUM",
                        sample_size=2 if parts is not None else 1,
                    )
                )

        # Compose health
        health = self._call(self._d("health"), "status", user_id=user_id) or self._call(
            self._d("health"), "snapshot", user_id=user_id
        )
        if health:
            hp = health.get("payload") or health
            if str(hp.get("status") or "").lower() in {"degraded", "warn", "critical"}:
                risks.append(
                    self._mk_prediction(
                        ptype="SYSTEM_BEHAVIOR",
                        statement="Signal santé système dégradé — risque de panne à surveiller.",
                        probability=0.65,
                        confidence="MEDIUM",
                        evidence=["health_composed", str(hp.get("status"))],
                        horizon="SHORT_TERM",
                        severity="HIGH",
                        data_quality="MEDIUM",
                        sample_size=1,
                    )
                )

        # Compose causal for why (not invent)
        causal = None
        if risks and re.search(r"pourquoi|cause|live|rétention", safe, re.I):
            causal = self._call(
                self._d("causal"),
                "analyze",
                user_id=user_id,
                text=safe or "risque rétention live",
                funet_state=funet_state,
                deep=False,
            )

        # Cost / Azure awareness (estimate only)
        if re.search(r"coût|azure|cost|api", safe, re.I):
            opt = self._call(self._d("optimize"), "status", user_id=user_id)
            risks.append(
                self._mk_prediction(
                    ptype="RESOURCE",
                    statement=(
                        "Estimation de risque de coût externe si l'usage augmente — "
                        "ce n'est pas une facture réelle."
                    ),
                    probability=0.45,
                    confidence="LOW",
                    evidence=["cost_policy:prefer_local", f"optimize:{bool(opt)}"],
                    horizon="MEDIUM_TERM",
                    severity="LOW",
                    data_quality="POOR",
                    sample_size=0,
                )
            )

        if not risks:
            return _envelope(
                message="Je n'ai pas suffisamment de données pour établir cette prédiction.",
                payload={
                    "insufficientEvidence": True,
                    "risks": [],
                    "injectionDetected": inj,
                    "neverInventData": True,
                },
                t0=t0,
            )

        # Alert fatigue: suppress CRITICAL spam
        filtered = []
        for r in risks:
            key = f"{user_id}:{r['type']}:{r['severity']}"
            last = self._alert_cooldown.get(key, 0)
            if r["severity"] in {"HIGH", "CRITICAL"} and _now() - last < 30:
                r = {**r, "suppressedDuplicateAlert": True, "severity": "MEDIUM"}
            else:
                self._alert_cooldown[key] = _now()
            filtered.append(r)

        return _envelope(
            message=(
                f"{len(filtered)} risque(s) identifié(s) — "
                "les données indiquent un risque, pas une certitude."
            ),
            payload={
                "risks": filtered,
                "causalComposed": bool(causal),
                "injectionDetected": inj,
                "predictionIsNotCertainty": True,
                "alertFatiguePrevention": True,
            },
            t0=t0,
        )

    def opportunities(
        self,
        user_id: str = "system",
        text: str = "",
        funet_state: dict | None = None,
        context: dict | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        live = self._live_signals(funet_state)
        opps: list[dict[str, Any]] = []
        dq, n = self._data_quality(live)

        # Compose predictive next-action as opportunity/user_need
        pred = self._call(
            self._d("predictive"),
            "next_action",
            user_id=user_id,
            text=text,
            funet_state=funet_state,
            context=context or {},
        )
        if pred:
            pp = pred.get("payload") or pred
            suggestions = pp.get("suggestions") or pp.get("predictions") or []
            for s in (suggestions if isinstance(suggestions, list) else [])[:3]:
                if isinstance(s, dict):
                    opps.append(
                        self._mk_prediction(
                            ptype="USER_NEED",
                            statement=(
                                f"Action potentiellement utile : "
                                f"{s.get('action') or s.get('label') or s.get('hint') or 'suggestion'}."
                            ),
                            probability=float(s.get("score") or s.get("probability") or 0.55),
                            confidence="MEDIUM",
                            evidence=["predictive_next_action", str(s.get("id") or "")],
                            horizon="IMMEDIATE",
                            severity="INFO",
                            data_quality="MEDIUM",
                            sample_size=1,
                        )
                    )

        if live.get("available") and isinstance(live.get("viewers"), (int, float)):
            if live.get("active") and float(live["viewers"]) >= 5 and dq != "POOR":
                opps.append(
                    self._mk_prediction(
                        ptype="OPPORTUNITY",
                        statement=(
                            "Fenêtre d'opportunité : audience présente — "
                            "tu peux proposer une interaction (sondage, question)."
                        ),
                        probability=0.58,
                        confidence="LOW" if n < 3 else "MEDIUM",
                        evidence=[f"viewers:{live.get('viewers')}", "live_active"],
                        horizon="IMMEDIATE",
                        severity="INFO",
                        data_quality=dq,
                        sample_size=n,
                    )
                )
                opps[-1]["opportunityMatrix"] = {
                    "opportunity": "engage_audience",
                    "probability": 0.58,
                    "potentialValue": "MEDIUM",
                    "cost": "LOW",
                    "risk": "LOW",
                }

        # Creator compose
        creator = self._call(
            self._d("creator"),
            "assist",
            user_id=user_id,
            text=text or "améliorer engagement live",
        )
        if creator and not opps:
            opps.append(
                self._mk_prediction(
                    ptype="OPPORTUNITY",
                    statement="Creator Intelligence a des pistes — validation utilisateur requise.",
                    probability=0.5,
                    confidence="LOW",
                    evidence=["creator_composed"],
                    horizon="SHORT_TERM",
                    severity="INFO",
                    data_quality="POOR",
                    sample_size=0,
                )
            )

        if not opps:
            return _envelope(
                message="Je n'ai pas suffisamment de données pour établir cette prédiction.",
                payload={"insufficientEvidence": True, "opportunities": []},
                t0=t0,
            )

        for o in opps:
            o["proposalIsNotDecision"] = True

        return _envelope(
            message=f"{len(opps)} opportunité(s) — proposition ≠ décision.",
            payload={
                "opportunities": opps,
                "proposalIsNotDecision": True,
                "composedPredictive": bool(pred),
                "composedCreator": bool(creator),
            },
            t0=t0,
        )

    def scenarios(
        self,
        user_id: str = "system",
        text: str = "",
        max_scenarios: int = 3,
        funet_state: dict | None = None,
        context: dict | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        # Compose simulation + causal what-if + strategic
        sim = self._call(
            self._d("simulation"),
            "scenarios",
            user_id=user_id,
            text=safe,
            context=context or {},
            funet_state=funet_state,
        ) or self._call(
            self._d("simulation"),
            "what_if",
            user_id=user_id,
            text=safe,
            action=safe[:120],
            context=context or {},
        )
        causal = self._call(
            self._d("causal"),
            "what_if",
            user_id=user_id,
            text=safe,
            action=safe[:120],
            funet_state=funet_state,
        )
        strategic = self._call(
            self._d("strategic"),
            "compare",
            user_id=user_id,
            text=safe,
            options=[
                {"id": "BEST", "label": "Meilleur cas"},
                {"id": "EXPECTED", "label": "Cas attendu"},
                {"id": "WORST", "label": "Pire cas"},
            ],
        )

        live = self._live_signals(funet_state)
        base_prob = 0.5
        if live.get("available"):
            hist = [float(x) for x in (live.get("history") or []) if isinstance(x, (int, float))]
            if len(hist) >= 2 and hist[-1] < hist[0]:
                base_prob = 0.62

        scenarios = [
            {
                "id": "BEST",
                "label": "BEST CASE",
                "probability": round(_clamp(1 - base_prob + 0.15), 3),
                "confidence": "LOW",
                "description": (
                    "Si l'engagement se stabilise ou remonte, la rétention "
                    "pourrait s'améliorer."
                ),
                "isCertainty": False,
                "hypothetical": True,
            },
            {
                "id": "EXPECTED",
                "label": "EXPECTED CASE",
                "probability": round(_clamp(base_prob), 3),
                "confidence": "MEDIUM" if live.get("available") else "LOW",
                "description": (
                    "Scénario attendu basé sur la tendance actuelle des données "
                    "disponibles (pas une certitude)."
                ),
                "isCertainty": False,
                "hypothetical": True,
            },
            {
                "id": "WORST",
                "label": "WORST CASE",
                "probability": round(_clamp(base_prob - 0.1), 3),
                "confidence": "LOW",
                "description": (
                    "Si la baisse s'accélère, la rétention pourrait continuer "
                    "de diminuer."
                ),
                "isCertainty": False,
                "hypothetical": True,
            },
        ][: max(1, min(int(max_scenarios or 3), 3))]

        if not live.get("available") and not sim and not causal:
            # Still return scenarios but mark low evidence
            for s in scenarios:
                s["confidence"] = "UNKNOWN"
                s["probability"] = 0.33

        return _envelope(
            message=(
                "Scénarios hypothétiques générés — "
                "ce ne sont pas des événements certains."
            ),
            payload={
                "scenarios": scenarios,
                "composed": {
                    "simulation": bool(sim),
                    "causal": bool(causal),
                    "strategic": bool(strategic),
                },
                "injectionDetected": inj,
                "counterfactual": True,
                "neverPresentHypotheticalAsCertain": True,
            },
            t0=t0,
        )

    def predict(
        self,
        user_id: str = "system",
        text: str = "",
        horizon: str | None = None,
        screen: str | None = None,
        funet_state: dict | None = None,
        context: dict | None = None,
        force: bool = False,
        deep: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        hz = _horizon(horizon, safe)
        ck = hashlib.sha1(f"{user_id}|{safe}|{hz}|{screen}".encode()).hexdigest()
        if not force and ck in self._cache:
            hit = self._cache[ck]
            if _now() - hit["ts"] < 20:
                return _envelope(
                    message="Prédiction depuis le cache (encore valide).",
                    payload={**hit["payload"], "fromCache": True},
                    t0=t0,
                )

        # Fast path: compose predictive for simple next-action
        if not deep and not re.search(
            r"risque|tendance|scénario|live|fusion|coût|azure|prévoir",
            safe,
            re.I,
        ):
            pred = self._call(
                self._d("predictive"),
                "predict",
                user_id=user_id,
                text=safe,
                screen=screen,
                funet_state=funet_state,
                context=context or {},
                force=force,
            )
            cmd = self._call(
                self._d("command_prediction"),
                "predict",
                user_id=user_id,
                screen=screen,
                context=context or {},
                force=force,
            )
            predictions = []
            if pred or cmd:
                predictions.append(
                    self._mk_prediction(
                        ptype="USER_NEED",
                        statement="Prochaine action potentiellement utile (compose Predictive/Command).",
                        probability=0.6,
                        confidence="MEDIUM",
                        evidence=[
                            f"predictive:{bool(pred)}",
                            f"command_prediction:{bool(cmd)}",
                        ],
                        horizon="IMMEDIATE",
                        severity="INFO",
                        data_quality="MEDIUM",
                        sample_size=1,
                    )
                )
            payload = {
                "path": "FAST",
                "horizon": hz,
                "predictions": predictions,
                "trends": [],
                "risks": [],
                "opportunities": [],
                "scenarios": [],
                "composed": {"predictive": bool(pred), "commandPrediction": bool(cmd)},
                "injectionDetected": inj,
                "fromCache": False,
                "executedAction": False,
            }
            self._cache[ck] = {"ts": t0, "payload": payload}
            return _envelope(
                message="Prédiction rapide (pas d'action auto).",
                payload=payload,
                t0=t0,
            )

        # Deep path
        trends = self.trends(
            user_id=user_id, funet_state=funet_state, text=safe, context=context
        )
        risks = self.risks(
            user_id=user_id,
            text=safe,
            funet_state=funet_state,
            context=context,
            horizon=hz,
        )
        opps = self.opportunities(
            user_id=user_id, text=safe, funet_state=funet_state, context=context
        )
        scn = self.scenarios(
            user_id=user_id, text=safe, funet_state=funet_state, context=context
        )

        # KG / research / situational compose
        kg = self._call(
            self._d("knowledge_graph"),
            "context_graph",
            user_id=user_id,
            funet_state=funet_state,
            text=safe,
        )
        sit = self._call(
            self._d("situational"),
            "synthesize",
            user_id=user_id,
            text=safe,
            funet_state=funet_state,
        )
        research = None
        if re.search(r"manque|externe|recherch", safe, re.I):
            research = self._call(
                self._d("research"),
                "assist",
                user_id=user_id,
                text=safe,
                offline=True,
            )

        tp = (trends.get("payload") or {})
        rp = (risks.get("payload") or {})
        op = (opps.get("payload") or {})
        sp = (scn.get("payload") or {})

        all_preds = list(tp.get("trends") or []) + list(rp.get("risks") or []) + list(
            op.get("opportunities") or []
        )
        anticipation_id = f"ant_{int(t0)}_{hashlib.sha1(safe.encode()).hexdigest()[:8]}"
        record = {
            "id": anticipation_id,
            "userId": user_id,
            "query": safe[:300],
            "timestamp": t0,
            "predictions": [{"id": p.get("id"), "probability": p.get("probability"), "confidence": p.get("confidence")} for p in all_preds],
            "actualOutcome": None,
        }
        self._history.setdefault(user_id, []).append(record)
        if len(self._history[user_id]) > 100:
            self._history[user_id] = self._history[user_id][-50:]

        insufficient = (
            tp.get("insufficientEvidence")
            and rp.get("insufficientEvidence")
            and op.get("insufficientEvidence")
        )
        if insufficient and not all_preds:
            msg = "Je n'ai pas suffisamment de données pour établir cette prédiction."
        elif rp.get("risks"):
            msg = (
                "D'après les données disponibles, j'identifie des tendances et risques "
                "modérés. Ce ne sont pas des certitudes — je peux proposer des stratégies "
                "si tu le souhaites."
            )
        else:
            msg = f"{len(all_preds)} anticipation(s) — probabilité ≠ confiance ≠ certitude."

        payload = {
            "path": "DEEP",
            "anticipationId": anticipation_id,
            "horizon": hz,
            "predictions": all_preds,
            "trends": tp.get("trends") or [],
            "risks": rp.get("risks") or [],
            "opportunities": op.get("opportunities") or [],
            "scenarios": sp.get("scenarios") or [],
            "insufficientEvidence": bool(insufficient and not all_preds),
            "composed": {
                "knowledgeGraph": bool(kg),
                "situational": bool(sit),
                "research": bool(research),
                "causal": bool(rp.get("causalComposed")),
                "simulation": bool((sp.get("composed") or {}).get("simulation")),
            },
            "injectionDetected": inj,
            "executedAction": False,
            "predictDoesNotAuthorizeAct": True,
            "modelVersion": self._model_version,
            "fromCache": False,
        }
        self._cache[ck] = {"ts": t0, "payload": payload}
        return _envelope(message=msg, payload=payload, t0=t0)

    def explain(
        self,
        user_id: str = "system",
        text: str = "",
        anticipation_id: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        # Find from history
        hist = self._history.get(user_id) or []
        target = None
        if anticipation_id:
            target = next((h for h in hist if h.get("id") == anticipation_id), None)
        if not target and hist:
            target = hist[-1]

        if not target:
            # Recompute lightly
            pred = self.predict(user_id=user_id, text=text or "expliquer", deep=True, **kwargs)
            pp = pred.get("payload") or {}
            evidence = []
            for p in pp.get("predictions") or []:
                evidence.extend(p.get("evidence") or [])
            return _envelope(
                message=pred.get("message") or "",
                payload={
                    "explained": bool(pp.get("predictions")),
                    "evidenceTrace": evidence[:20],
                    "predictions": pp.get("predictions") or [],
                    "noFakeExplanation": True,
                    "neverInventExplanation": True,
                },
                t0=t0,
            )

        return _envelope(
            message=(
                f"Anticipation {target.get('id')} basée sur les preuves enregistrées "
                "au moment du calcul — aucune justification inventée après coup."
            ),
            payload={
                "explained": True,
                "record": target,
                "evidenceTrace": target.get("predictions"),
                "noFakeExplanation": True,
            },
            t0=t0,
        )

    def feedback(
        self,
        user_id: str = "system",
        anticipation_id: str | None = None,
        accepted: bool | None = None,
        ignored: bool = False,
        useful: bool | None = None,
        correct: bool | None = None,
        kind: str | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        label = kind or (
            "useful"
            if useful
            else "not_useful"
            if useful is False
            else "correct"
            if correct
            else "incorrect"
            if correct is False
            else "accepted"
            if accepted
            else "ignored"
            if ignored
            else "unknown"
        )
        entry = {
            "userId": user_id,
            "anticipationId": anticipation_id,
            "label": label,
            "accepted": accepted,
            "ignored": ignored,
            "useful": useful,
            "correct": correct,
            "ts": t0,
        }
        self._feedback.append(entry)
        # Learning compose — never auto-believe
        self._call(
            self._d("learning"),
            "observe",
            user_id=user_id,
            signal="anticipation_feedback",
            payload=entry,
        )
        # Forward to predictive feedback when possible
        self._call(
            self._d("predictive"),
            "feedback",
            user_id=user_id,
            suggestion_id=anticipation_id,
            accepted=accepted,
            ignored=ignored,
        )
        return _envelope(
            message="Retour enregistré — amélioration via Learning (pas de croyance auto).",
            payload={"feedback": entry, "noAutomaticBelief": True},
            t0=t0,
        )

    def assist(
        self,
        user_id: str = "system",
        text: str = "",
        funet_state: dict | None = None,
        context: dict | None = None,
        screen: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        safe, inj = _safe(text)
        low = safe.lower()

        deep = bool(
            re.search(
                r"risque|tendance|scénario|live|fusion|si je|what.?if|coût|rétention|"
                r"engagement|prévoir|que se passe",
                low,
            )
        )
        pred = self.predict(
            user_id=user_id,
            text=safe,
            funet_state=funet_state,
            context=context,
            screen=screen,
            deep=deep,
            force=bool(kwargs.get("force")),
            horizon=kwargs.get("horizon"),
        )
        pp = pred.get("payload") or {}

        # Decision handoff — recommend only
        decision = None
        if pp.get("risks") or pp.get("opportunities"):
            decision = self._call(
                self._d("decision"),
                "assist",
                user_id=user_id,
                text=safe or "Que faire face à cette anticipation ?",
                context={"anticipation": pp},
            )

        # Strategic offer (ask, don't act)
        strategic_offer = None
        if pp.get("risks") and re.search(r"stratég|propos|améliorer|aide", low):
            strategic_offer = self._call(
                self._d("strategic"),
                "assist",
                user_id=user_id,
                text="Proposer des stratégies pour améliorer la rétention Live",
                funet_state=funet_state,
                force=True,
            )

        proactive = self._call(
            self._d("proactive"),
            "evaluate",
            user_id=user_id,
            text=safe,
            funet_state=funet_state,
        )

        pipeline = [
            "UNDERSTAND",
            "SIGNALS",
            "KNOWLEDGE_GRAPH" if deep else None,
            "CAUSAL" if deep else None,
            "PREDICT",
            "SCENARIOS" if deep else None,
            "RECOMMEND",
            "ASK",
            "ACT_PENDING_AUTH",
        ]

        return _envelope(
            message=pred.get("message") or "",
            payload={
                "pipeline": [p for p in pipeline if p],
                "anticipation": pp,
                "decisionComposed": bool(decision),
                "strategicOffer": bool(strategic_offer),
                "proactiveComposed": bool(proactive),
                "proactiveModeExample": (
                    "Je remarque X. Veux-tu que je prépare Y ?"
                    if pp.get("risks") or pp.get("trends")
                    else None
                ),
                "injectionDetected": inj,
                "executedAction": False,
                "predictDoesNotAuthorizeAct": True,
                "userKeepsControl": True,
                "proposalIsNotDecision": True,
            },
            t0=t0,
        )
