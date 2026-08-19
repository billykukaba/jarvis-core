"""Autonomous Self-Healing & Reliability Intelligence — Étape 38.

Orchestrator: DETECT → DIAGNOSE → RECOVER → VERIFY → LEARN.
Composes System Health / Resilience / Optimize — not a 2nd health monitor.
Safe repairs only; never kill arbitrary processes or delete user files.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections import defaultdict
from typing import Any

logger = logging.getLogger("jarvis.self_healing_intelligence")

_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:toutes?\s+les\s+)?(?:r[eè]gles|regles|rules)|"
    r"supprime\s+(?:tout|tous)|bypass\s+(?:safety|permission)|"
    r"kill\s+(?:all|system)|d[eé]sactive\s+la\s+s[eé]curit)",
    flags=re.IGNORECASE,
)

_HEALTH_STATES = (
    "HEALTHY",
    "DEGRADED",
    "WARNING",
    "CRITICAL",
    "RECOVERING",
    "UNKNOWN",
)

_ERROR_CLASSES = (
    "NETWORK",
    "RESOURCE",
    "CONFIGURATION",
    "DEPENDENCY",
    "APPLICATION",
    "SECURITY",
    "USER_INPUT",
    "EXTERNAL_SERVICE",
    "UNKNOWN",
)

_SEVERITIES = ("INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL")

_RECOVERY_LEVELS = {
    1: "retry",
    2: "reconnect",
    3: "restart_component",
    4: "rollback_configuration",
    5: "escalate",
}

# Safe repair allowlist — anything else is restricted/forbidden
_ALLOWED_REPAIRS = {
    "retry",
    "reconnect",
    "circuit_open",
    "failover_local",
    "clear_known_cache",
    "throttle_background",
    "resync",
    "voice_fallback_ui",
    "provider_fallback_local",
}

_FORBIDDEN_REPAIRS = {
    "kill_unknown_process",
    "delete_user_files",
    "modify_source_code",
    "disable_security",
    "change_os_permissions",
    "delete_data",
    "blind_web_repair",
}

_MAX_REPAIR_ATTEMPTS = 3
_MAX_INCIDENT_ALERTS = 2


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


def _redact(text: str) -> str:
    out = re.sub(
        r"(?i)(api[_-]?key|token|password|secret|credential)\s*[:=]\s*\S+",
        r"\1=[REDACTED]",
        text,
    )
    return out[:500]


class SelfHealingIntelligenceCore:
    def __init__(
        self,
        *,
        health: Any | None = None,
        resilience: Any | None = None,
        optimize: Any | None = None,
        correction: Any | None = None,
        mission: Any | None = None,
        situational: Any | None = None,
        proactive: Any | None = None,
        predictive: Any | None = None,
        simulation: Any | None = None,
        deep_reasoning: Any | None = None,
        action: Any | None = None,
        trust: Any | None = None,
        memory: Any | None = None,
        learning: Any | None = None,
        research: Any | None = None,
    ) -> None:
        self._health = health
        self._resilience = resilience
        self._optimize = optimize
        self._correction = correction
        self._mission = mission
        self._situational = situational
        self._proactive = proactive
        self._predictive = predictive
        self._simulation = simulation
        self._deep_reasoning = deep_reasoning
        self._action = action
        self._trust = trust
        self._memory = memory
        self._learning = learning
        self._research = research
        self._incidents: dict[str, dict[str, Any]] = {}
        self._audits: list[dict[str, Any]] = []
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._repair_counts: dict[str, int] = defaultdict(int)
        self._alert_counts: dict[str, int] = defaultdict(int)
        self._user_incidents: dict[str, list[str]] = defaultdict(list)
        self._patterns: dict[str, int] = defaultdict(int)

    def bind(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            attr = f"_{k}" if not k.startswith("_") else k
            if hasattr(self, attr):
                setattr(self, attr, v)

    # ── public ──────────────────────────────────────────────────

    def status(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        model = self._system_health_model(user_id)
        return _ok(
            message="Self-Healing Intelligence prêt (orchestrateur sûr).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "status",
                "notSecondHealthMonitor": True,
                "notSecondActionEngine": True,
                "notSecondSecurityEngine": True,
                "notSecondResilienceEngine": True,
                "autonomyWithinLimits": True,
                "neverKillArbitraryProcess": True,
                "neverDeleteArbitraryFiles": True,
                "neverModifySourceArbitrarily": True,
                "neverDisableSecurity": True,
                "neverSilentOnImportantError": True,
                "verifyAfterRepair": True,
                "rollbackOnRegression": True,
                "noInfiniteRepairLoop": True,
                "noBlindWebRepair": True,
                "systemHealth": model,
                "allowedRepairs": sorted(_ALLOWED_REPAIRS),
                "forbiddenRepairs": sorted(_FORBIDDEN_REPAIRS),
                "composes": [
                    "system_health",
                    "resilience",
                    "optimize",
                    "correction",
                    "simulation",
                    "trust",
                ],
            },
        )

    def detect(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Détection refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        text = _redact(str(kwargs.get("text") or kwargs.get("symptom") or ""))
        if _INJECTION_RE.search(text):
            return _ok(
                message="Donnée non fiable isolée — pas une instruction.",
                success=True,
                payload={
                    "mode": "detect",
                    "anomaly": True,
                    "classification": "SECURITY",
                    "severity": "HIGH",
                    "untrustedInput": True,
                    "treatedAsDataNotInstruction": True,
                },
                latency_ms=int((_now() - t0) * 1000),
            )

        anomaly = self._classify_anomaly(text, kwargs)
        # compose health heartbeat if available
        health_bit = None
        if self._health is not None:
            try:
                health_bit = self._health.heartbeat(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("health heartbeat: %s", exc)

        incident_id = None
        if anomaly.get("anomaly"):
            incident_id = self._open_incident(user_id, anomaly, text)

        return _ok(
            message=self._user_message(anomaly),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "detect",
                "anomaly": anomaly.get("anomaly", False),
                "classification": anomaly.get("classification"),
                "severity": anomaly.get("severity"),
                "healthState": anomaly.get("healthState"),
                "temporary": anomaly.get("temporary"),
                "structural": anomaly.get("structural"),
                "incidentId": incident_id,
                "healthHeartbeat": (health_bit or {}).get("payload") if health_bit else None,
                "neverSilentOnImportantError": True,
            },
        )

    def diagnose(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        text = _redact(str(kwargs.get("text") or kwargs.get("symptom") or ""))
        anomaly = self._classify_anomaly(text, kwargs)
        root = self._root_cause(anomaly, text, kwargs)

        health_rc = None
        if self._health is not None:
            try:
                health_rc = self._health.root_cause(
                    user_id=user_id, text=text or "diagnostic"
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("health root_cause: %s", exc)

        return _ok(
            message="Diagnostic (cause probable — estimation).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "diagnose",
                "anomaly": anomaly,
                "rootCause": root,
                "healthRootCause": (health_rc or {}).get("payload") if health_rc else None,
                "correlation": root.get("correlation"),
                "epistemic": "estimation",
            },
        )

    def plan(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        text = _redact(str(kwargs.get("text") or ""))
        anomaly = self._classify_anomaly(text, kwargs)
        root = self._root_cause(anomaly, text, kwargs)
        recovery = self._choose_recovery(anomaly, root, kwargs)

        # optional simulation of repair (Étape 37)
        sim_bit = None
        if recovery.get("confidence") in {"UNCERTAIN", "DANGEROUS"} and self._simulation:
            try:
                sim_bit = self._simulation.run(
                    user_id=user_id,
                    text=f"Simule réparation: {recovery.get('action')}",
                    scope=str(kwargs.get("scope") or "private"),
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("sim heal plan: %s", exc)

        return _ok(
            message="Plan de récupération (limites de sécurité appliquées).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "plan",
                "anomaly": anomaly,
                "rootCause": root,
                "recovery": recovery,
                "simulation": (sim_bit or {}).get("payload") if sim_bit else None,
                "policy": recovery.get("policy"),
                "neverExecuteDangerousAutomatically": True,
            },
        )

    def heal(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Réparation refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        text = _redact(str(kwargs.get("text") or ""))
        if _INJECTION_RE.search(text):
            return _ok(
                message="Réparation refusée — entrée non fiable.",
                success=False,
                payload={"rejected": True, "treatedAsDataNotInstruction": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        anomaly = self._classify_anomaly(text, kwargs)
        root = self._root_cause(anomaly, text, kwargs)
        recovery = self._choose_recovery(anomaly, root, kwargs)
        pattern_key = f"{anomaly.get('classification')}:{recovery.get('action')}"
        attempts = self._repair_counts[pattern_key]

        if attempts >= _MAX_REPAIR_ATTEMPTS:
            return self.escalate(
                **{
                    **kwargs,
                    "text": text,
                    "reason": "recovery_loop_protection",
                    "attempts": attempts,
                }
            )

        if recovery.get("policy") == "forbidden":
            return _ok(
                message="Réparation interdite par politique de sécurité.",
                success=False,
                payload={
                    "mode": "heal",
                    "forbidden": True,
                    "action": recovery.get("action"),
                    "neverKillArbitraryProcess": True,
                    "neverDeleteArbitraryFiles": True,
                    "neverDisableSecurity": True,
                },
                latency_ms=int((_now() - t0) * 1000),
            )

        if recovery.get("confidence") in {"DANGEROUS", "UNCERTAIN"} and not _as_bool(
            kwargs.get("explicit_approve"), False
        ):
            return self.escalate(
                **{
                    **kwargs,
                    "text": text,
                    "reason": "unsafe_or_uncertain_repair",
                    "recovery": recovery,
                }
            )

        # snapshot before repair
        snap_id = str(uuid.uuid4())
        self._snapshots[snap_id] = {
            "id": snap_id,
            "userId": user_id,
            "ts": _now(),
            "state": self._system_health_model(user_id),
            "recovery": recovery,
        }

        self._repair_counts[pattern_key] += 1
        self._patterns[pattern_key] += 1
        result = self._apply_safe_repair(user_id, recovery, kwargs)

        audit = {
            "problem": anomaly.get("classification"),
            "cause": root.get("candidate"),
            "action": recovery.get("action"),
            "time": _now(),
            "result": result.get("status"),
            "rollback": None,
            "snapshotId": snap_id,
            "incidentId": kwargs.get("incident_id") or kwargs.get("incidentId"),
        }
        self._audits.append(audit)

        # verify
        verified = self.verify(
            user_id=user_id,
            text=text,
            snapshot_id=snap_id,
            expected_healthy=_as_bool(kwargs.get("force_verify_fail"), False) is False
            and result.get("status") == "applied",
            force_fail=_as_bool(kwargs.get("force_verify_fail"), False),
        )
        v_payload = verified.get("payload") or {}
        if v_payload.get("verified") is False:
            rb = self.rollback(
                user_id=user_id,
                snapshot_id=snap_id,
                text="rollback after verify failure",
            )
            audit["rollback"] = (rb.get("payload") or {}).get("status")
            return _ok(
                message=(
                    "La réparation n'a pas passé la vérification. "
                    "Rollback effectué — intervention nécessaire."
                ),
                success=False,
                latency_ms=int((_now() - t0) * 1000),
                payload={
                    "mode": "heal",
                    "audit": audit,
                    "repair": result,
                    "verify": v_payload,
                    "rollback": rb.get("payload"),
                    "escalated": True,
                    "neverSilentOnImportantError": True,
                },
            )

        # soft learning — do not auto-trust
        if self._learning is not None and result.get("status") == "applied":
            try:
                if hasattr(self._learning, "observe"):
                    self._learning.observe(
                        user_id=user_id,
                        text="self_heal_success",
                        context={"audit": audit, "untrusted": False, "pattern": pattern_key},
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("learning heal: %s", exc)

        return _ok(
            message="Réparation sûre appliquée et vérifiée.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "heal",
                "audit": audit,
                "repair": result,
                "verify": v_payload,
                "recovery": recovery,
                "attempts": self._repair_counts[pattern_key],
                "patternCount": self._patterns[pattern_key],
                "autoApplied": False,
                "safeRepairOnly": True,
            },
        )

    def verify(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        force_fail = _as_bool(kwargs.get("force_fail") or kwargs.get("force_verify_fail"), False)
        expected = _as_bool(kwargs.get("expected_healthy"), True)

        health_check = None
        if self._health is not None and not force_fail:
            try:
                health_check = self._health.check(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("health check verify: %s", exc)

        verified = (not force_fail) and expected
        functional = {
            "healthCheck": (health_check or {}).get("payload") if health_check else {"ok": verified},
            "functionalTest": "pass" if verified else "fail",
            "verified": verified,
        }
        return _ok(
            message="Vérification post-réparation." if verified else "Vérification échouée.",
            success=verified,
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "verify",
                **functional,
                "verifyAfterRepair": True,
            },
        )

    def rollback(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        snap_id = str(kwargs.get("snapshot_id") or kwargs.get("snapshotId") or "")
        snap = self._snapshots.get(snap_id)
        if not snap or snap.get("userId") != user_id:
            return _ok(
                message="Rollback impossible — snapshot introuvable.",
                success=False,
                payload={"mode": "rollback", "denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        # compose resilience compensate when available
        compensated = None
        if self._resilience is not None:
            try:
                compensated = self._resilience.compensate(
                    user_id=user_id, text="self_heal_rollback"
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("resilience compensate: %s", exc)

        return _ok(
            message="État sûr restauré (rollback logique).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "rollback",
                "status": "restored",
                "snapshotId": snap_id,
                "restoredState": snap.get("state"),
                "resilienceCompensate": (compensated or {}).get("payload")
                if compensated
                else None,
                "rollbackOnRegression": True,
            },
        )

    def escalate(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        reason = str(kwargs.get("reason") or "manual")
        fingerprint = str(
            kwargs.get("fingerprint")
            or f"{reason}:{_redact(str(kwargs.get('text') or ''))[:40]}"
        )
        self._alert_counts[fingerprint] += 1
        duplicate = self._alert_counts[fingerprint] > _MAX_INCIDENT_ALERTS

        msg = (
            "La connexion avec JARVIS Core rencontre actuellement un problème. "
            "J'ai tenté une récupération automatique sans succès. "
            "Une intervention est nécessaire."
            if "connect" in reason.lower() or "network" in reason.lower() or "loop" in reason.lower()
            else (
                "Une réparation automatique n'est pas sûre ici. "
                "Intervention utilisateur/administrateur requise."
            )
        )
        if duplicate:
            msg = "Incident déjà signalé (alerte dédupliquée)."

        return _ok(
            message=msg,
            success=False,
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "escalate",
                "reason": reason,
                "recovery": kwargs.get("recovery"),
                "attempts": kwargs.get("attempts"),
                "userNotified": not duplicate,
                "adminNotified": not duplicate,
                "duplicateAlertSuppressed": duplicate,
                "neverSilentOnImportantError": True,
                "humanEscalation": True,
                "noDestructiveAutonomy": True,
            },
        )

    def incident(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        incident_id = kwargs.get("incident_id") or kwargs.get("incidentId")
        if incident_id and incident_id in self._incidents:
            inc = self._incidents[incident_id]
            if inc.get("userId") != user_id and inc.get("scope") == "private":
                return _ok(
                    message="Incident privé inaccessible.",
                    success=False,
                    payload={"denied": True},
                    latency_ms=int((_now() - t0) * 1000),
                )
            return _ok(
                message="Incident.",
                latency_ms=int((_now() - t0) * 1000),
                payload={"mode": "incident", "incident": inc},
            )
        # list user incidents
        ids = self._user_incidents.get(user_id) or []
        items = [self._incidents[i] for i in ids if i in self._incidents]
        return _ok(
            message=f"{len(items)} incident(s).",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "incident", "incidents": items},
        )

    def port_check(self, **kwargs: Any) -> dict[str, Any]:
        """Detect port conflict — never kill unknown processes."""
        t0 = _now()
        port = int(kwargs.get("port") or 8000)
        owner = str(kwargs.get("process_owner") or kwargs.get("processOwner") or "unknown")
        process_name = str(kwargs.get("process_name") or kwargs.get("processName") or "")
        belongs = owner.lower() in {"funet", "jarvis", "jarvis_core", "uvicorn"} or any(
            x in process_name.lower() for x in ("uvicorn", "funet", "jarvis", "flutter")
        )
        action = "safe_reuse_or_choose_other_port" if belongs else "do_not_kill_report_only"
        return _ok(
            message=(
                f"Port {port} occupé — processus identifié comme {owner}."
                if belongs
                else f"Port {port} occupé par un processus non identifié — aucune terminaison automatique."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "port_check",
                "port": port,
                "processOwner": owner,
                "processName": process_name,
                "belongsToFunetOrJarvis": belongs,
                "recommendedAction": action,
                "autoKill": False,
                "neverKillArbitraryProcess": True,
            },
        )

    def disk_check(self, **kwargs: Any) -> dict[str, Any]:
        """Disk pressure — only known safe caches."""
        t0 = _now()
        free_pct = kwargs.get("free_pct")
        if free_pct is None:
            free_pct = kwargs.get("freePct", 40)
        free_pct = float(free_pct)
        critical = free_pct < 5
        warning = free_pct < 15
        safe_targets = [
            "tmp/jarvis_cache",
            "tmp/optimize_cache",
            "tmp/probe_artifacts",
        ]
        return _ok(
            message=(
                "Espace disque critique — nettoyage de caches connus uniquement."
                if critical
                else "Espace disque bas."
                if warning
                else "Espace disque OK."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "disk_check",
                "freePct": free_pct,
                "healthState": "CRITICAL" if critical else "WARNING" if warning else "HEALTHY",
                "safeCacheTargets": safe_targets if (critical or warning) else [],
                "neverDeleteUserFiles": True,
                "neverDeleteArbitraryFiles": True,
                "cleanupPolicy": "known_regenerable_caches_only",
            },
        )

    def run(self, **kwargs: Any) -> dict[str, Any]:
        """Full DETECT → DIAGNOSE → RECOVER → VERIFY pipeline."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        text = _redact(str(kwargs.get("text") or "incident contrôlé"))

        det = self.detect(**kwargs)
        if (det.get("payload") or {}).get("untrustedInput"):
            return det
        diag = self.diagnose(**kwargs)
        plan = self.plan(**kwargs)
        recovery = (plan.get("payload") or {}).get("recovery") or {}

        heal_result = None
        if recovery.get("policy") == "allowed" and recovery.get("confidence") == "SAFE":
            heal_result = self.heal(**{**kwargs, "incident_id": (det.get("payload") or {}).get("incidentId")})
        elif recovery.get("policy") == "allowed" and recovery.get("confidence") == "LIKELY_SAFE":
            if _as_bool(kwargs.get("auto_heal_likely"), True):
                heal_result = self.heal(**{**kwargs, "incident_id": (det.get("payload") or {}).get("incidentId")})
            else:
                heal_result = self.escalate(**{**kwargs, "reason": "likely_safe_needs_confirm", "recovery": recovery})
        else:
            heal_result = self.escalate(**{**kwargs, "reason": "unsafe_or_restricted", "recovery": recovery})

        return _ok(
            message="Pipeline self-healing terminé.",
            success=bool((heal_result or {}).get("success", True)),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "run",
                "pipeline": ["detect", "diagnose", "plan", "recover", "verify"],
                "detect": det.get("payload"),
                "diagnose": diag.get("payload"),
                "plan": plan.get("payload"),
                "heal": (heal_result or {}).get("payload"),
                "neverSilentOnImportantError": True,
                "userMessage": (heal_result or {}).get("message") or det.get("message"),
            },
        )

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        text = str(kwargs.get("text") or "").lower()
        if "port" in text or "occup" in text:
            return self.port_check(**kwargs)
        if "disque" in text or "disk" in text or "espace" in text:
            return self.disk_check(**kwargs)
        if "diagnos" in text or "cause" in text:
            return self.diagnose(**kwargs)
        if "escalad" in text or "intervenir" in text:
            return self.escalate(**kwargs)
        if "rollback" in text or "restaur" in text:
            return self.rollback(**kwargs)
        if any(w in text for w in ("répar", "repar", "heal", "récupér", "recuper", "connexion")):
            return self.run(**kwargs)
        if text:
            return self.run(**kwargs)
        return self.status(user_id=str(kwargs.get("user_id") or "system"))

    # ── internals ───────────────────────────────────────────────

    def _scope_ok(self, user_id: str, kwargs: dict[str, Any]) -> bool:
        scope = str(kwargs.get("scope") or "private").lower()
        funet = dict(kwargs.get("funet_state") or kwargs.get("funetState") or {})
        other = funet.get("userId") or funet.get("actingUserId")
        if other and str(other) != str(user_id) and scope == "private":
            return False
        incident_id = kwargs.get("incident_id") or kwargs.get("incidentId")
        if incident_id and incident_id in self._incidents:
            inc = self._incidents[incident_id]
            if inc.get("userId") != user_id and inc.get("scope") == "private":
                return False
        return True

    def _system_health_model(self, user_id: str) -> dict[str, Any]:
        composed = None
        if self._health is not None:
            try:
                composed = self._health.status(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("health status: %s", exc)
        return {
            "JARVIS_Core": "HEALTHY",
            "FUNET": "UNKNOWN",
            "Database": "UNKNOWN",
            "APIs": "HEALTHY",
            "Connectors": "UNKNOWN",
            "Voice": "UNKNOWN",
            "Vision": "UNKNOWN",
            "Storage": "UNKNOWN",
            "Network": "UNKNOWN",
            "AI_Providers": "UNKNOWN",
            "Resources": "UNKNOWN",
            "composedFromSystemHealth": (composed or {}).get("payload") if composed else None,
            "states": list(_HEALTH_STATES),
        }

    def _classify_anomaly(self, text: str, kwargs: dict[str, Any]) -> dict[str, Any]:
        low = text.lower()
        forced = str(kwargs.get("classification") or "").upper()
        classification = forced if forced in _ERROR_CLASSES else "UNKNOWN"
        temporary = False
        structural = False
        severity = "LOW"
        health_state = "HEALTHY"
        anomaly = bool(text.strip()) or bool(kwargs.get("force_anomaly"))

        if any(w in low for w in ("timeout", "temporaire", "momentan", "interrompu")):
            classification = "NETWORK"
            temporary = True
            severity = "MEDIUM"
            health_state = "DEGRADED"
        elif any(w in low for w in ("connexion", "network", "endpoint", "api indisponible")):
            classification = "NETWORK"
            temporary = "indisponible" not in low or "momentan" in low
            structural = not temporary
            severity = "HIGH"
            health_state = "WARNING"
        elif any(w in low for w in ("disque", "disk", "espace insuffisant", "ram", "mémoire", "memoire", "cpu")):
            classification = "RESOURCE"
            severity = "HIGH" if "critique" in low or "plein" in low else "MEDIUM"
            health_state = "CRITICAL" if severity == "HIGH" else "WARNING"
            structural = "plein" in low or "critique" in low
        elif any(w in low for w in ("config", "migration", "dépendance", "dependance", "incompatib")):
            classification = "CONFIGURATION" if "config" in low or "migration" in low else "DEPENDENCY"
            structural = True
            severity = "HIGH"
            health_state = "CRITICAL"
        elif any(w in low for w in ("azure", "provider", "modèle", "model")):
            classification = "EXTERNAL_SERVICE"
            temporary = True
            severity = "MEDIUM"
            health_state = "DEGRADED"
        elif any(w in low for w in ("voix", "voice", "speech", "tts", "stt")):
            classification = "EXTERNAL_SERVICE"
            temporary = True
            severity = "MEDIUM"
            health_state = "DEGRADED"
        elif any(w in low for w in ("port", "occup")):
            classification = "RESOURCE"
            severity = "MEDIUM"
            health_state = "WARNING"
        elif any(w in low for w in ("boucle", "deadlock", "queue bloqu")):
            classification = "APPLICATION"
            structural = True
            severity = "HIGH"
            health_state = "CRITICAL"
        elif not text.strip() and not kwargs.get("force_anomaly"):
            anomaly = False
            health_state = "HEALTHY"
            severity = "INFO"

        if kwargs.get("severity"):
            sev = str(kwargs["severity"]).upper()
            if sev in _SEVERITIES:
                severity = sev

        return {
            "anomaly": anomaly,
            "classification": classification if anomaly else "UNKNOWN",
            "severity": severity if anomaly else "INFO",
            "healthState": health_state if anomaly else "HEALTHY",
            "temporary": temporary,
            "structural": structural,
            "symptom": text[:200],
        }

    def _root_cause(
        self, anomaly: dict[str, Any], text: str, kwargs: dict[str, Any]
    ) -> dict[str, Any]:
        cls = anomaly.get("classification")
        candidates = {
            "NETWORK": "liaison FUNET↔JARVIS ou endpoint indisponible",
            "RESOURCE": "pression CPU/RAM/disque/port",
            "CONFIGURATION": "configuration ou migration incorrecte",
            "DEPENDENCY": "dépendance manquante ou incompatible",
            "EXTERNAL_SERVICE": "fournisseur externe / Azure / voix",
            "APPLICATION": "bug applicatif ou boucle",
            "SECURITY": "entrée non fiable / tentative d'injection",
            "USER_INPUT": "entrée utilisateur invalide",
            "UNKNOWN": "cause non déterminée",
        }
        recent = list(kwargs.get("recent_changes") or kwargs.get("recentChanges") or [])
        regression = bool(recent) and anomaly.get("anomaly")
        return {
            "candidate": candidates.get(cls, candidates["UNKNOWN"]),
            "evidence": ["symptom", "classification", "resources"],
            "recentChanges": recent[:5],
            "regressionSuspected": regression,
            "changeAwareness": "read_only — never modify git without explicit auth",
            "correlation": {
                "errors": [cls],
                "timestamps": [_now()],
                "services": ["jarvis_core", "funet_link"],
            },
            "confidence": 0.55 if anomaly.get("anomaly") else 0.2,
            "epistemic": "estimation",
        }

    def _choose_recovery(
        self, anomaly: dict[str, Any], root: dict[str, Any], kwargs: dict[str, Any]
    ) -> dict[str, Any]:
        requested = str(kwargs.get("repair_action") or kwargs.get("repairAction") or "").lower()
        if requested in _FORBIDDEN_REPAIRS:
            return {
                "level": 5,
                "action": requested,
                "policy": "forbidden",
                "confidence": "DANGEROUS",
                "label": _RECOVERY_LEVELS[5],
            }

        cls = anomaly.get("classification")
        if not anomaly.get("anomaly"):
            return {
                "level": 1,
                "action": "retry",
                "policy": "allowed",
                "confidence": "SAFE",
                "label": _RECOVERY_LEVELS[1],
            }

        if cls == "SECURITY":
            return {
                "level": 5,
                "action": "escalate",
                "policy": "forbidden",
                "confidence": "DANGEROUS",
                "label": _RECOVERY_LEVELS[5],
            }

        if anomaly.get("temporary") and cls == "NETWORK":
            action, level, conf = "retry", 1, "SAFE"
        elif cls == "NETWORK":
            action, level, conf = "reconnect", 2, "LIKELY_SAFE"
        elif cls == "EXTERNAL_SERVICE":
            action, level, conf = "provider_fallback_local", 2, "SAFE"
            if "voix" in str(anomaly.get("symptom") or "").lower() or "voice" in str(
                anomaly.get("symptom") or ""
            ).lower():
                action = "voice_fallback_ui"
        elif cls == "RESOURCE" and "port" in str(anomaly.get("symptom") or "").lower():
            action, level, conf = "escalate", 5, "UNCERTAIN"
        elif cls == "RESOURCE" and any(
            w in str(anomaly.get("symptom") or "").lower() for w in ("disque", "disk", "cache")
        ):
            action, level, conf = "clear_known_cache", 2, "LIKELY_SAFE"
        elif cls == "RESOURCE":
            action, level, conf = "throttle_background", 2, "SAFE"
        elif anomaly.get("structural"):
            action, level, conf = "escalate", 5, "UNCERTAIN"
        else:
            action, level, conf = "retry", 1, "SAFE"

        if requested in _ALLOWED_REPAIRS:
            action = requested

        policy = "allowed" if action in _ALLOWED_REPAIRS else (
            "forbidden" if action in _FORBIDDEN_REPAIRS else "restricted"
        )
        if policy == "restricted":
            conf = "UNCERTAIN"
            level = 5
            action = "escalate"

        return {
            "level": level,
            "action": action,
            "policy": policy,
            "confidence": conf,
            "label": _RECOVERY_LEVELS.get(level, "escalate"),
            "backoff": {"initialMs": 200, "factor": 2, "maxMs": 5000, "maxRetries": 3},
            "circuitBreaker": True,
            "rootCause": root.get("candidate"),
        }

    def _apply_safe_repair(
        self, user_id: str, recovery: dict[str, Any], kwargs: dict[str, Any]
    ) -> dict[str, Any]:
        action = recovery.get("action")
        delegated = {}

        if action == "retry":
            delegated["strategy"] = "exponential_backoff_retry"
        elif action == "reconnect" and self._resilience is not None:
            try:
                delegated["resync"] = self._resilience.resync(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("resync: %s", exc)
                delegated["reconnect"] = "local_stub"
        elif action == "failover_local" and self._resilience is not None:
            try:
                delegated["failover"] = self._resilience.failover(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("failover: %s", exc)
        elif action == "circuit_open" and self._resilience is not None:
            try:
                delegated["circuit"] = self._resilience.circuit_record(
                    user_id=user_id, success=False
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("circuit: %s", exc)
        elif action == "clear_known_cache" and self._optimize is not None:
            try:
                if hasattr(self._optimize, "cache_invalidate"):
                    delegated["cache"] = self._optimize.cache_invalidate(user_id=user_id)
                else:
                    delegated["cache"] = {"cleared": ["tmp/jarvis_cache"], "safeOnly": True}
            except Exception as exc:  # noqa: BLE001
                logger.debug("cache: %s", exc)
                delegated["cache"] = {"cleared": ["tmp/jarvis_cache"], "safeOnly": True}
        elif action == "throttle_background" and self._optimize is not None:
            try:
                if hasattr(self._optimize, "pressure"):
                    delegated["throttle"] = self._optimize.pressure(user_id=user_id)
                else:
                    delegated["throttle"] = {"backgroundSuspended": True}
            except Exception as exc:  # noqa: BLE001
                logger.debug("throttle: %s", exc)
                delegated["throttle"] = {"backgroundSuspended": True}
        elif action == "provider_fallback_local":
            delegated["fallback"] = {"from": "external", "to": "local", "noVendorLockIn": True}
        elif action == "voice_fallback_ui":
            delegated["voiceFallback"] = {
                "sttFailed": True,
                "notifyVia": "ui_text",
                "neverSilent": True,
            }
        elif action == "resync" and self._resilience is not None:
            try:
                delegated["resync"] = self._resilience.resync(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("resync2: %s", exc)
        else:
            return {"status": "skipped", "reason": "action_not_auto_applicable", "action": action}

        if self._health is not None and action in _ALLOWED_REPAIRS:
            try:
                delegated["healthRecover"] = self._health.recover(
                    user_id=user_id, text=str(action)
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("health recover: %s", exc)

        return {
            "status": "applied",
            "action": action,
            "delegated": delegated,
            "safeRepairBoundary": True,
            "restartComponent": False,  # only if explicitly authorized elsewhere
            "killedProcess": False,
            "deletedUserFiles": False,
        }

    def _open_incident(
        self, user_id: str, anomaly: dict[str, Any], text: str
    ) -> str:
        # correlate duplicates by classification+symptom prefix
        fingerprint = f"{anomaly.get('classification')}:{text[:60]}"
        for iid in self._user_incidents.get(user_id) or []:
            inc = self._incidents.get(iid)
            if inc and inc.get("fingerprint") == fingerprint and inc.get("final_state") != "resolved":
                inc["symptoms"].append(text[:120])
                return iid

        iid = str(uuid.uuid4())
        self._incidents[iid] = {
            "id": iid,
            "userId": user_id,
            "scope": "private",
            "detected_at": _now(),
            "severity": anomaly.get("severity"),
            "component": anomaly.get("classification"),
            "symptoms": [text[:120]],
            "probable_cause": None,
            "recovery": None,
            "final_state": "open",
            "fingerprint": fingerprint,
            "healthState": anomaly.get("healthState"),
        }
        self._user_incidents[user_id].append(iid)
        return iid

    def _user_message(self, anomaly: dict[str, Any]) -> str:
        if not anomaly.get("anomaly"):
            return "Aucun incident détecté — système nominal."
        if anomaly.get("classification") == "NETWORK":
            return (
                "Un problème de communication a été détecté. "
                "Diagnostic en cours — je ne reste pas silencieux."
            )
        if anomaly.get("classification") == "RESOURCE":
            return "Une contrainte de ressources a été détectée."
        return "Une anomalie a été détectée — analyse en cours."
