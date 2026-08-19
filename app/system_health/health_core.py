"""System Health Core — diagnostics, recovery, safe/degraded modes (Étape 23).

Does NOT modify source code, security rules, or Trust & Safety.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict, deque
from threading import Lock
from typing import Any

logger = logging.getLogger("jarvis.system_health")

_GLOBAL_STATES = ("healthy", "degraded", "critical", "offline")
_FUNET_STATES = ("connected", "slow", "disconnected")
_MAX_HISTORY = 40
_MAX_RETRIES = 2
_BASELINE_MS = 200.0
_ANOMALY_FACTOR = 8.0  # 200ms → 1600ms+
_SENSITIVE_ACTIONS = frozenset(
    {
        "CREATE_POST",
        "SEND_MESSAGE",
        "INVITE_USER",
        "OPEN_FUSION",
        "DELETE",
        "PAY",
        "PUBLISH",
    }
)

# Critical vs non-critical for overall status
_CRITICAL = frozenset({"api", "orchestrator", "trust_safety", "action"})
_COMPONENTS = (
    "api",
    "orchestrator",
    "memory",
    "voice",
    "action",
    "decision",
    "prediction",
    "goals",
    "learning",
    "semantic",
    "trust_safety",
    "vision",
    "fusion",
    "social",
    "creator",
    "multilingual",
    "funet_link",
)


class SystemHealthCore:
    def __init__(self, **engines: Any) -> None:
        self._engines = dict(engines)
        self._lock = Lock()
        self._component_state: dict[str, dict[str, Any]] = {
            c: {"status": "healthy", "latencyMs": 0, "lastOk": time.time()}
            for c in _COMPONENTS
        }
        self._overrides: dict[str, str] = {}  # simulate failures in tests
        self._latency_samples: dict[str, deque[float]] = defaultdict(
            lambda: deque(maxlen=32)
        )
        self._errors: deque[dict[str, Any]] = deque(maxlen=_MAX_HISTORY)
        self._incidents: deque[dict[str, Any]] = deque(maxlen=_MAX_HISTORY)
        self._idempotency: dict[str, dict[str, Any]] = {}
        self._retries: dict[str, int] = {}
        self._safe_mode = False
        self._funet: dict[str, Any] = {
            "status": "connected",
            "latencyMs": 0,
            "apiVersion": "v1",
        }
        self._contract_version = "v1"
        self._resources = {"cpuHint": 0.0, "ramHintMb": 0.0, "pressure": False}

    def bind(self, **engines: Any) -> None:
        self._engines.update({k: v for k, v in engines.items() if v is not None})

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def status(self, *, user_id: str = "system") -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        snap = self._snapshot()
        return self._ok(
            message=self._user_message(snap),
            started=started,
            global_status=snap["global"],
            funet_status=snap["funet"]["status"],
            components=snap["components"],
            safe_mode=snap["safeMode"],
            payload={
                "mode": "status",
                "dashboard": snap,
                "neverRewriteCode": True,
                "noPaidLLM": True,
                "diagnosticsCriticalWithoutLLM": True,
            },
        )

    def heartbeat(self, *, user_id: str = "system") -> dict[str, Any]:
        started = time.perf_counter()
        results = []
        for name in _COMPONENTS:
            t0 = time.perf_counter()
            ok, detail = self._probe(name)
            ms = (time.perf_counter() - t0) * 1000
            self._record_latency(name, ms)
            with self._lock:
                if name in self._overrides:
                    st = self._overrides[name]
                    ok = st == "healthy"
                else:
                    st = "healthy" if ok else "degraded"
                self._component_state[name] = {
                    "status": st,
                    "latencyMs": round(ms, 2),
                    "lastOk": time.time() if ok else self._component_state[name].get(
                        "lastOk"
                    ),
                    "detail": detail,
                }
            results.append({"component": name, "ok": ok, "status": st, "latencyMs": round(ms, 2)})
        self._recompute_safe_mode()
        snap = self._snapshot()
        return self._ok(
            message=f"Heartbeat {snap['global']} — {len(results)} composants.",
            started=started,
            global_status=snap["global"],
            funet_status=snap["funet"]["status"],
            components=snap["components"],
            safe_mode=snap["safeMode"],
            payload={"mode": "heartbeat", "probes": results, "lightweight": True},
        )

    def check(
        self,
        *,
        user_id: str = "system",
        component: str | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if component:
            ok, detail = self._probe(component)
            st = self._overrides.get(component) or ("healthy" if ok else "degraded")
            return self._ok(
                message=f"{component}: {st}",
                started=started,
                global_status=st if component in _CRITICAL else self._snapshot()["global"],
                components={component: {"status": st, "detail": detail, "ok": ok}},
                payload={"mode": "check", "component": component},
            )
        return self.heartbeat(user_id=user_id)

    def report_error(
        self,
        *,
        user_id: str,
        component: str,
        message: str,
        category: str = "runtime",
        severity: str = "medium",
        request_id: str | None = None,
        cause: str | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        err = {
            "errorId": f"err_{uuid.uuid4().hex[:10]}",
            "requestId": request_id or f"req_{uuid.uuid4().hex[:8]}",
            "component": component,
            "category": category,
            "severity": severity,
            "timestamp": time.time(),
            "message": message,
            "cause": cause,
            "recoveryStatus": "pending",
            "userId": user_id,
        }
        with self._lock:
            self._errors.append(err)
            if severity in {"high", "critical"}:
                self._overrides[component] = (
                    "critical" if severity == "critical" else "degraded"
                )
        correlated = self._correlate()
        return self._ok(
            message=self._user_facing_failure(component, message),
            started=started,
            payload={
                "mode": "error",
                "error": err,
                "correlation": correlated,
                "developer": err,
                "neverSilent": True,
                "neverFakeSuccess": True,
            },
        )

    def correlate(self, *, user_id: str = "system") -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        data = self._correlate()
        return self._ok(
            message=data.get("summary") or "Aucune corrélation.",
            started=started,
            payload={"mode": "correlate", **data},
        )

    def root_cause(self, *, user_id: str = "system") -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        data = self._correlate()
        primary = data.get("rootCause") or {
            "component": None,
            "message": "Aucune cause principale identifiée.",
        }
        return self._ok(
            message=str(primary.get("message") or primary),
            started=started,
            payload={
                "mode": "root_cause",
                "rootCause": primary,
                "secondary": data.get("secondary") or [],
            },
        )

    def recover(
        self,
        *,
        user_id: str,
        component: str,
        action_id: str | None = None,
        idempotency_key: str | None = None,
        confirm_retry: bool = True,
    ) -> dict[str, Any]:
        """Safe recovery — never double-apply non-idempotent actions."""
        started = time.perf_counter()
        key = idempotency_key or action_id
        if key:
            with self._lock:
                prev = self._idempotency.get(key)
                if prev and prev.get("success"):
                    return self._ok(
                        message=(
                            "Action déjà effectuée — retry bloqué "
                            "(protection anti-doublon)."
                        ),
                        started=started,
                        payload={
                            "mode": "recover",
                            "duplicateBlocked": True,
                            "previous": prev,
                            "idempotent": True,
                        },
                    )
                attempts = self._retries.get(key, 0)
                if attempts >= _MAX_RETRIES:
                    return self._ok(
                        success=False,
                        message="Nombre maximal de tentatives atteint.",
                        started=started,
                        payload={
                            "mode": "recover",
                            "retriesExhausted": True,
                            "maxRetries": _MAX_RETRIES,
                        },
                    )
                self._retries[key] = attempts + 1

        # Clear override if recovery allowed
        with self._lock:
            if component in self._overrides and self._overrides[component] != "critical":
                self._overrides.pop(component, None)
            elif component in self._overrides and confirm_retry:
                # critical needs explicit clear via resolve
                pass
            self._component_state[component]["status"] = "healthy"
            self._component_state[component]["lastOk"] = time.time()

        if key:
            with self._lock:
                self._idempotency[key] = {
                    "success": True,
                    "component": component,
                    "ts": time.time(),
                    "userId": user_id,
                }

        self._recompute_safe_mode()
        return self._ok(
            message=f"Récupération sûre : {component} rétabli.",
            started=started,
            global_status=self._snapshot()["global"],
            payload={
                "mode": "recover",
                "component": component,
                "recovered": True,
                "neverRewriteCode": True,
            },
        )

    def resolve_component(
        self, *, user_id: str, component: str
    ) -> dict[str, Any]:
        """Clear simulated/critical failure after restore."""
        started = time.perf_counter()
        _ = user_id
        with self._lock:
            self._overrides.pop(component, None)
            self._component_state[component]["status"] = "healthy"
            self._component_state[component]["lastOk"] = time.time()
        self._recompute_safe_mode()
        return self._ok(
            message=f"{component} rétabli — santé recalculée.",
            started=started,
            global_status=self._snapshot()["global"],
            safe_mode=self._safe_mode,
            payload={"mode": "resolve", "component": component},
        )

    def simulate(
        self,
        *,
        user_id: str,
        component: str,
        status: str = "degraded",
    ) -> dict[str, Any]:
        """Test helper — inject component state (not production auto-fail)."""
        started = time.perf_counter()
        _ = user_id
        if status not in {"healthy", "degraded", "critical", "offline"}:
            status = "degraded"
        with self._lock:
            if status == "healthy":
                self._overrides.pop(component, None)
            else:
                self._overrides[component] = status
            self._component_state[component]["status"] = status
            self._incidents.append(
                {
                    "id": f"inc_{uuid.uuid4().hex[:8]}",
                    "component": component,
                    "status": status,
                    "ts": time.time(),
                }
            )
        self._recompute_safe_mode()
        snap = self._snapshot()
        return self._ok(
            message=f"Simulation {component}={status} (global={snap['global']}).",
            started=started,
            global_status=snap["global"],
            safe_mode=snap["safeMode"],
            components={component: self._component_state[component]},
            payload={"mode": "simulate", "testOnly": True},
        )

    def fallback(
        self,
        *,
        user_id: str,
        component: str,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        mapping = {
            "voice": "voice_rules_fallback",
            "semantic": "keyword_fallback",
            "prediction": "habits_fallback",
            "learning": "memory_prefs_fallback",
        }
        fb = mapping.get(component, f"{component}_degraded_skip")
        return self._ok(
            message=f"Fallback actif pour {component} → {fb}.",
            started=started,
            payload={
                "mode": "fallback",
                "component": component,
                "fallback": fb,
                "continueOtherCapabilities": True,
            },
        )

    def record_latency(
        self,
        *,
        user_id: str,
        operation: str,
        latency_ms: float,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        self._record_latency(operation, latency_ms)
        anomaly = latency_ms >= _BASELINE_MS * _ANOMALY_FACTOR
        if anomaly:
            with self._lock:
                self._incidents.append(
                    {
                        "id": f"lat_{uuid.uuid4().hex[:8]}",
                        "kind": "latency_anomaly",
                        "operation": operation,
                        "latencyMs": latency_ms,
                        "baselineMs": _BASELINE_MS,
                        "ts": time.time(),
                    }
                )
        return self._ok(
            message=(
                f"Anomalie de latence détectée ({latency_ms:.0f} ms)."
                if anomaly
                else f"Latence {operation}: {latency_ms:.0f} ms."
            ),
            started=started,
            payload={
                "mode": "latency",
                "operation": operation,
                "latencyMs": latency_ms,
                "anomaly": anomaly,
            },
        )

    def resources(
        self,
        *,
        user_id: str = "system",
        simulate_pressure: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        cpu, ram = 0.0, 0.0
        try:
            import os

            # Lightweight hints — avoid heavy polling
            cpu = min(100.0, (os.cpu_count() or 1) * 1.0)
            ram = 0.0
        except Exception:
            pass
        pressure = simulate_pressure or False
        with self._lock:
            self._resources = {
                "cpuHint": cpu,
                "ramHintMb": ram,
                "pressure": pressure,
            }
            if pressure:
                self._incidents.append(
                    {
                        "id": f"res_{uuid.uuid4().hex[:8]}",
                        "kind": "resource_pressure",
                        "ts": time.time(),
                    }
                )
        return self._ok(
            message=(
                "Pression ressources détectée — protection active."
                if pressure
                else "Ressources dans les limites raisonnables."
            ),
            started=started,
            payload={
                "mode": "resources",
                "resources": dict(self._resources),
                "noCrash": True,
                "lightweight": True,
            },
        )

    def funet_link(
        self,
        *,
        user_id: str,
        status: str | None = None,
        latency_ms: float | None = None,
        host_api_version: str | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        with self._lock:
            if status:
                self._funet["status"] = status
                self._overrides["funet_link"] = (
                    "healthy"
                    if status == "connected"
                    else ("degraded" if status == "slow" else "critical")
                )
                if status == "connected":
                    self._overrides.pop("funet_link", None)
            if latency_ms is not None:
                self._funet["latencyMs"] = latency_ms
                if latency_ms > 2000:
                    self._funet["status"] = "slow"
            if host_api_version:
                self._funet["hostApiVersion"] = host_api_version
            incompatible = bool(
                host_api_version
                and host_api_version != self._contract_version
            )
            self._funet["incompatible"] = incompatible
            self._component_state["funet_link"]["status"] = (
                "healthy"
                if self._funet["status"] == "connected" and not incompatible
                else (
                    "degraded"
                    if self._funet["status"] == "slow"
                    else "critical"
                )
            )
        self._recompute_safe_mode()
        msg = {
            "connected": "Lien FUNET ↔ JARVIS OK.",
            "slow": "Lien FUNET lent — dégradation détectée.",
            "disconnected": (
                "Je n'ai pas pu joindre FUNET : connexion momentanément interrompue."
            ),
        }.get(self._funet["status"], "État du lien FUNET mis à jour.")
        if incompatible:
            msg = (
                f"Incompatibilité API : host={host_api_version} "
                f"core={self._contract_version}."
            )
        return self._ok(
            message=msg,
            started=started,
            funet_status=self._funet["status"],
            global_status=self._snapshot()["global"],
            payload={
                "mode": "funet_link",
                "funet": dict(self._funet),
                "neverSilent": True,
                "userId": user_id,
            },
        )

    def can_execute(
        self,
        *,
        user_id: str,
        action: str,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        sensitive = any(s in (action or "").upper() for s in _SENSITIVE_ACTIONS)
        blocked = False
        reason = ""
        if self._safe_mode and sensitive:
            blocked = True
            reason = (
                "Mode sécurisé : Trust & Safety indisponible — "
                "actions sensibles bloquées."
            )
        trust = self._component_state.get("trust_safety", {}).get("status")
        if trust in {"critical", "offline"} and sensitive:
            blocked = True
            reason = reason or "Trust & Safety indisponible — action sensible refusée."
        return self._ok(
            success=not blocked,
            message=reason
            or (
                "Action autorisée (fonctions non sensibles OK)."
                if not sensitive
                else "Action sensible autorisée — Trust OK."
            ),
            started=started,
            safe_mode=self._safe_mode,
            payload={
                "mode": "can_execute",
                "action": action,
                "sensitive": sensitive,
                "blocked": blocked,
                "safeFunctionsContinue": True,
            },
        )

    def explain(
        self,
        *,
        user_id: str,
        developer: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        snap = self._snapshot()
        user_msg = self._user_message(snap)
        payload: dict[str, Any] = {
            "mode": "explain",
            "working": [
                c
                for c, s in snap["components"].items()
                if s.get("status") == "healthy"
            ],
            "degraded": [
                c
                for c, s in snap["components"].items()
                if s.get("status") == "degraded"
            ],
            "unavailable": [
                c
                for c, s in snap["components"].items()
                if s.get("status") in {"critical", "offline"}
            ],
            "safeMode": snap["safeMode"],
            "funet": snap["funet"],
        }
        if developer:
            with self._lock:
                payload["developer"] = {
                    "errors": list(self._errors)[-10:],
                    "incidents": list(self._incidents)[-10:],
                    "overrides": dict(self._overrides),
                    "retries": dict(self._retries),
                }
        return self._ok(
            message=user_msg,
            started=started,
            global_status=snap["global"],
            funet_status=snap["funet"]["status"],
            safe_mode=snap["safeMode"],
            components=snap["components"],
            payload=payload,
        )

    def voice_failure(
        self,
        *,
        user_id: str,
        reason: str = "incomprehensible",
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        msg = {
            "incomprehensible": (
                "Je n'ai pas bien compris la commande. "
                "Pouvez-vous la reformuler ?"
            ),
            "noise": "Il y a trop de bruit — pouvez-vous répéter ?",
            "low_confidence": (
                "Je ne suis pas certain d'avoir bien compris. "
                "Pouvez-vous reformuler ?"
            ),
        }.get(reason, "Je n'ai pas pu traiter la commande vocale.")
        return self._ok(
            message=msg,
            started=started,
            payload={
                "mode": "voice_failure",
                "reason": reason,
                "neverSilent": True,
                "speak": True,
            },
        )

    def assist(
        self,
        *,
        user_id: str,
        text: str = "",
        developer: bool = False,
    ) -> dict[str, Any]:
        n = (text or "").lower()
        if any(w in n for w in ("qu'est-ce qui ne va", "probleme", "diagnostic", "santé", "sante")):
            return self.explain(user_id=user_id, developer=developer)
        if "heartbeat" in n or "pulse" in n:
            return self.heartbeat(user_id=user_id)
        if "safe" in n or "sécur" in n:
            return self.status(user_id=user_id)
        return self.status(user_id=user_id)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _probe(self, name: str) -> tuple[bool, str]:
        if name in self._overrides:
            st = self._overrides[name]
            return st == "healthy", f"override={st}"
        engine_map = {
            "api": True,  # we are running
            "orchestrator": self._engines.get("orchestrator"),
            "memory": self._engines.get("memory"),
            "voice": self._engines.get("voice"),
            "action": self._engines.get("action"),
            "decision": self._engines.get("decision"),
            "prediction": self._engines.get("prediction"),
            "goals": self._engines.get("goals"),
            "learning": self._engines.get("learning"),
            "semantic": self._engines.get("semantic"),
            "trust_safety": self._engines.get("trust"),
            "vision": self._engines.get("vision"),
            "fusion": self._engines.get("fusion"),
            "social": self._engines.get("social"),
            "creator": self._engines.get("creator"),
            "multilingual": self._engines.get("multilingual"),
            "funet_link": self._funet.get("status") == "connected",
        }
        target = engine_map.get(name)
        if name == "api":
            return True, "process_online"
        if name == "funet_link":
            return bool(target), str(self._funet.get("status"))
        if target is None:
            return True, "optional_absent"  # non-critical missing → ok degraded skip
        if target is False:
            return False, "unavailable"
        # Light touch
        try:
            if hasattr(target, "status") and callable(target.status):
                target.status(user_id="health_probe")
            return True, "ok"
        except Exception as exc:
            logger.debug("probe %s failed: %s", name, exc)
            return False, str(exc)[:80]

    def _record_latency(self, op: str, ms: float) -> None:
        with self._lock:
            self._latency_samples[op].append(ms)

    def _correlate(self) -> dict[str, Any]:
        with self._lock:
            errs = list(self._errors)[-12:]
        if not errs:
            return {"summary": "Aucune erreur récente.", "rootCause": None, "secondary": []}
        # Same category timeouts → common dependency
        timeouts = [e for e in errs if "timeout" in (e.get("message") or "").lower()]
        if len(timeouts) >= 2:
            comps = sorted({e["component"] for e in timeouts})
            root = {
                "component": "dependency",
                "message": (
                    f"Cause probable : dépendance indisponible "
                    f"(timeouts sur {', '.join(comps)})."
                ),
                "components": comps,
            }
            return {
                "summary": root["message"],
                "rootCause": root,
                "secondary": timeouts[1:],
            }
        # First high severity
        critical = [e for e in errs if e.get("severity") in {"high", "critical"}]
        primary = critical[0] if critical else errs[0]
        return {
            "summary": f"Cause probable : {primary.get('component')} — {primary.get('message')}",
            "rootCause": primary,
            "secondary": [e for e in errs if e.get("errorId") != primary.get("errorId")],
        }

    def _recompute_safe_mode(self) -> None:
        trust = self._overrides.get("trust_safety") or self._component_state.get(
            "trust_safety", {}
        ).get("status")
        self._safe_mode = trust in {"critical", "offline"}

    def _snapshot(self) -> dict[str, Any]:
        with self._lock:
            comps = {k: dict(v) for k, v in self._component_state.items()}
            for k, ov in self._overrides.items():
                if k in comps:
                    comps[k]["status"] = ov
            funet = dict(self._funet)
            safe = self._safe_mode
        statuses = [c.get("status") for c in comps.values()]
        if any(s == "offline" for s in statuses) and all(
            s in {"offline", "critical"} for s in statuses if s
        ):
            global_st = "offline"
        elif any(
            comps.get(c, {}).get("status") in {"critical", "offline"} for c in _CRITICAL
        ) or safe:
            global_st = "critical" if safe or any(
                comps.get(c, {}).get("status") == "critical" for c in _CRITICAL
            ) else "degraded"
        elif any(s in {"degraded", "critical"} for s in statuses):
            global_st = "degraded"
        else:
            global_st = "healthy"
        # refine: trust critical → critical global
        if comps.get("trust_safety", {}).get("status") in {"critical", "offline"}:
            global_st = "critical"
            safe = True
        return {
            "global": global_st,
            "funet": funet,
            "components": comps,
            "safeMode": safe,
            "contractVersion": self._contract_version,
        }

    def _user_message(self, snap: dict[str, Any]) -> str:
        g = snap["global"]
        if g == "healthy":
            return "Tout fonctionne normalement."
        deg = [
            c
            for c, s in snap["components"].items()
            if s.get("status") == "degraded"
        ]
        bad = [
            c
            for c, s in snap["components"].items()
            if s.get("status") in {"critical", "offline"}
        ]
        if snap.get("safeMode"):
            return (
                "Mode sécurisé actif : certaines actions sensibles sont "
                "temporairement limitées. Les fonctions de base restent disponibles."
            )
        if bad:
            return (
                f"Problème détecté ({', '.join(bad[:3])}). "
                "Je continue avec les capacités encore disponibles."
            )
        if deg:
            return (
                f"Fonctionnement dégradé ({', '.join(deg[:3])}). "
                "Les autres fonctions restent opérationnelles."
            )
        return "État du système mis à jour."

    def _user_facing_failure(self, component: str, message: str) -> str:
        if component == "funet_link":
            return (
                "Je n'ai pas pu ouvrir cette fonction parce que la connexion "
                "avec FUNET est momentanément interrompue."
            )
        return (
            f"Je n'ai pas pu terminer l'action ({component}). "
            f"{message} Je reste disponible pour réessayer."
        )

    def _ok(
        self,
        *,
        message: str,
        started: float,
        success: bool = True,
        global_status: str | None = None,
        funet_status: str | None = None,
        components: dict[str, Any] | None = None,
        safe_mode: bool | None = None,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "success": success,
            "message": message,
            "globalStatus": global_status,
            "funetStatus": funet_status,
            "components": components or {},
            "safeMode": bool(safe_mode) if safe_mode is not None else self._safe_mode,
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "noPaidLLM": True,
                "neverRewriteCode": True,
                "neverModifySecurityRules": True,
                **(payload or {}),
            },
        }
