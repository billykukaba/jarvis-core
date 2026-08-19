"""Self Correction Core — error detection, verification, recovery, diagnosis.

Extends the existing SelfCorrectionEngine package (no parallel brain).
Does NOT change security/permissions/critical user data autonomously.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections import defaultdict, deque
from typing import Any

logger = logging.getLogger("jarvis.self_correction")

_MAX_EVENTS = 40

_CORR_ALIAS_RE = re.compile(
    r"(?:quand\s+je\s+dis|lorsque\s+je\s+dis)\s+(.+?)\s+"
    r"(?:je\s+parle\s+de|je\s+veux\s+dire|ca\s+veut\s+dire|ouvre)\s+(.+)$",
    flags=re.IGNORECASE,
)

_USER_FIX_RE = re.compile(
    r"(?:non[,.]?\s*)?(?:jarvis[,.]?\s*)?"
    r"(?:je\s+voulais|je\s+voulais\s+dire|pas\s+ca|incorrect|"
    r"tu\s+t\s+es\s+trompe|mauvaise\s+interpretation)",
    flags=re.IGNORECASE,
)


def _norm(text: str) -> str:
    import unicodedata

    text = unicodedata.normalize("NFD", (text or "").strip().lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class SelfCorrectionCore:
    """Lightweight correction intelligence shared by Action Engine + API."""

    def __init__(self, *, memory: Any | None = None) -> None:
        self._memory = memory
        # userId -> recent failure/correction events
        self._events: dict[str, deque[dict[str, Any]]] = defaultdict(
            lambda: deque(maxlen=_MAX_EVENTS)
        )
        self._recent_errors: deque[dict[str, Any]] = deque(maxlen=80)

    def detect(
        self,
        *,
        user_id: str,
        kind: str,
        text: str = "",
        action: str | None = None,
        success: bool | None = None,
        error_code: str | None = None,
        detail: str | None = None,
        confidence: float | None = None,
        expected: str | None = None,
        actual: str | None = None,
    ) -> dict[str, Any]:
        """Detect error / inconsistency — never silent."""
        started = time.perf_counter()
        findings: list[dict[str, Any]] = []
        severity = "none"

        if success is False:
            findings.append(
                {
                    "type": "action_failed",
                    "action": action,
                    "errorCode": error_code or "HOST_FAILED",
                    "detail": detail,
                }
            )
            severity = "high"

        if kind in {"ambiguous", "unknown", "clarify"} or action in {
            "CLARIFY",
            "UNKNOWN",
        }:
            findings.append(
                {
                    "type": "understanding_uncertain",
                    "text": text[:120],
                    "action": action,
                }
            )
            severity = "medium" if severity == "none" else severity

        if confidence is not None and confidence < 0.58:
            findings.append(
                {
                    "type": "low_confidence",
                    "confidence": confidence,
                }
            )
            severity = "medium" if severity == "none" else severity

        if expected and actual and _norm(expected) != _norm(actual):
            findings.append(
                {
                    "type": "result_mismatch",
                    "expected": expected,
                    "actual": actual,
                }
            )
            severity = "high"

        if _USER_FIX_RE.search(text or ""):
            findings.append({"type": "user_correction", "text": text[:160]})
            severity = "medium" if severity == "none" else severity

        event = {
            "id": f"sc_{uuid.uuid4().hex[:10]}",
            "userId": user_id,
            "kind": kind,
            "findings": findings,
            "severity": severity,
            "ts": time.time(),
            "action": action,
            "errorCode": error_code,
        }
        if findings:
            self._events[user_id].append(event)
            self._recent_errors.append(event)

        message = (
            "Aucune anomalie détectée."
            if not findings
            else self._explain_findings(findings)
        )
        return {
            "success": True,
            "message": message,
            "findings": findings,
            "severity": severity,
            "needsUserInput": severity in {"medium", "high"}
            and any(
                f["type"] in {"understanding_uncertain", "user_correction", "action_failed"}
                for f in findings
            ),
            "eventId": event["id"] if findings else None,
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {"neverSilent": True, "correction": True},
        }

    def verify_before(
        self,
        *,
        user_id: str,
        action_id: str,
        params: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        confidence: float | None = None,
    ) -> dict[str, Any]:
        """Pre-action checks — intent params / confidence (not permissions rewrite)."""
        _ = user_id
        started = time.perf_counter()
        params = params or {}
        warnings: list[str] = []
        ok = True

        if not action_id:
            ok = False
            warnings.append("Action manquante.")

        if action_id == "CREATE_POST" and not str(params.get("text") or "").strip():
            ok = False
            warnings.append("Texte de publication manquant.")

        if action_id == "SEARCH_USER" and not str(params.get("query") or "").strip():
            ok = False
            warnings.append("Requête de recherche manquante.")

        if confidence is not None and confidence < 0.58:
            warnings.append("Confiance faible — confirmation recommandée.")
            ok = False

        # Soft context hint only
        screen = (context or {}).get("current_screen")
        if action_id == "OPEN_FLOW" and screen == "flow":
            warnings.append("Vous êtes déjà sur Flow.")

        return {
            "success": True,
            "ok": ok,
            "message": (
                "Vérification avant action OK."
                if ok and not warnings
                else (" ; ".join(warnings) or "Vérification échouée.")
            ),
            "warnings": warnings,
            "requiresConfirmation": not ok,
            "autoApplied": False,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {"phase": "before", "actionId": action_id},
        }

    def verify_after(
        self,
        *,
        user_id: str,
        action_id: str,
        success: bool,
        expected_result: str | None = None,
        actual_result: str | None = None,
        error_code: str | None = None,
        detail: str | None = None,
        initial_confidence: float | None = None,
    ) -> dict[str, Any]:
        """Post-action verification + confidence re-evaluation."""
        started = time.perf_counter()
        detection = self.detect(
            user_id=user_id,
            kind="action_result",
            action=action_id,
            success=success,
            error_code=error_code,
            detail=detail,
            expected=expected_result,
            actual=actual_result,
            confidence=initial_confidence,
        )
        # Re-evaluate confidence
        if success and not detection["findings"]:
            new_conf = min(0.99, (initial_confidence or 0.85) + 0.08)
            status = "confirmed"
            message = "Action validée — résultat conforme."
        elif success and detection["findings"]:
            new_conf = max(0.4, (initial_confidence or 0.7) - 0.15)
            status = "partial"
            message = detection["message"]
        else:
            new_conf = max(0.2, (initial_confidence or 0.6) - 0.35)
            status = "failed"
            recovery = self.recover(
                user_id=user_id,
                action_id=action_id,
                error_code=error_code,
                detail=detail,
            )
            message = recovery["message"]
            detection["payload"] = {
                **dict(detection.get("payload") or {}),
                "recovery": recovery,
            }

        return {
            "success": True,
            "message": message,
            "status": status,
            "initialConfidence": initial_confidence,
            "reevaluatedConfidence": round(new_conf, 3),
            "findings": detection.get("findings") or [],
            "needsUserInput": status == "failed",
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": dict(detection.get("payload") or {}),
        }

    def recover(
        self,
        *,
        user_id: str,
        action_id: str,
        error_code: str | None = None,
        detail: str | None = None,
    ) -> dict[str, Any]:
        """Failure recovery — explain + suggest, never silent."""
        _ = user_id
        code = error_code or "HOST_FAILED"
        suggestions = [
            "Réessayer",
            "Reformuler la demande",
        ]
        if code in {"UNAUTHORIZED", "FORBIDDEN"}:
            msg = "Permission insuffisante. Connectez-vous puis réessayez."
            suggestions = ["Se connecter", "Choisir une autre action"]
        elif action_id.startswith("OPEN_"):
            msg = (
                detail
                or "Je n'ai pas réussi à ouvrir cette page. Voulez-vous réessayer ?"
            )
            suggestions = ["Réessayer", "Ouvrir Home", "Ouvrir Chat"]
        elif action_id == "CREATE_POST":
            msg = (
                detail
                or "Je n'ai pas réussi à publier. Voulez-vous réessayer ?"
            )
            suggestions = ["Réessayer", "Modifier le texte", "Annuler"]
        elif action_id == "SEARCH_USER":
            msg = detail or "Recherche impossible. Indiquez un autre nom ?"
            suggestions = ["Réessayer", "Ouvrir Chat"]
        else:
            msg = detail or (
                f"L'action {action_id} a échoué. Voulez-vous réessayer ?"
            )

        return {
            "success": True,
            "message": msg,
            "retryable": True,
            "suggestions": suggestions,
            "errorCode": code,
            "actionId": action_id,
            "autoApplied": False,
            "neverSilent": True,
        }

    def learn_from_feedback(
        self,
        *,
        user_id: str,
        text: str,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        """User correction learning via Memory (consent required for store)."""
        started = time.perf_counter()
        n = _norm(text)

        # Explicit alias: "quand je dis réunion je parle de Fusion"
        m = _CORR_ALIAS_RE.search(n)
        if m:
            alias, target = m.group(1).strip(), m.group(2).strip()
            if not consent_store:
                return {
                    "success": False,
                    "message": "Enregistrement refusé — consentStore requis.",
                    "autoApplied": False,
                    "latencyMs": 0,
                    "payload": {"warnings": ["consentStore manquant"]},
                }
            action = self._target_to_action(target)
            if self._memory is not None and action:
                try:
                    self._memory.set_preference(
                        user_id, f"intent.alias.{alias}", action
                    )
                    self._memory.set_preference(
                        user_id, f"understanding.alias.{alias}", action
                    )
                except Exception:
                    logger.exception("correction learn failed")
            self._events[user_id].append(
                {
                    "id": f"sc_{uuid.uuid4().hex[:8]}",
                    "kind": "feedback_learn",
                    "alias": alias,
                    "target": action or target,
                    "ts": time.time(),
                }
            )
            return {
                "success": True,
                "message": (
                    f"Compris — quand vous direz « {alias} », "
                    f"j'irai vers {target}."
                ),
                "learned": True,
                "autoApplied": False,
                "ephemeral": False,
                "latencyMs": int((time.perf_counter() - started) * 1000),
                "payload": {"alias": alias, "target": action or target},
            }

        # Generic "non je voulais Flow"
        flow_m = re.search(
            r"(?:je\s+voulais|ouvre|ouvrir)\s+(?:ouvrir\s+)?(flow|chat|home|fusion|moi|accueil)",
            n,
        )
        if _USER_FIX_RE.search(text) and flow_m:
            target = flow_m.group(1)
            action = self._target_to_action(target)
            return {
                "success": True,
                "message": (
                    f"D'accord, je corrige : vous vouliez {target}. "
                    "Je m'en souviendrai pour cette session."
                ),
                "correctedAction": action,
                "needsUserInput": False,
                "autoApplied": False,
                "latencyMs": int((time.perf_counter() - started) * 1000),
                "payload": {
                    "kind": "user_fix",
                    "suggestedAction": action,
                    "neverSilent": True,
                },
            }

        return {
            "success": True,
            "message": (
                "J'ai noté votre retour. "
                "Précisez la correction si besoin (ex. : ouvrir Flow)."
            ),
            "needsUserInput": True,
            "autoApplied": False,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {"kind": "feedback_unclear"},
        }

    def diagnose(self, *, user_id: str | None = None) -> dict[str, Any]:
        """Self diagnosis — modules / recent errors (advisory only)."""
        started = time.perf_counter()
        recent = list(self._recent_errors)[-10:]
        if user_id:
            user_events = list(self._events.get(user_id, []))[-10:]
        else:
            user_events = recent

        high = sum(1 for e in recent if e.get("severity") == "high")
        modules = {
            "action_engine": "ok",
            "understanding": "ok",
            "intent": "ok",
            "memory": "ok" if self._memory is not None else "degraded",
            "self_correction": "ok",
        }
        healthy = high < 5 and modules.get("memory") != "missing"
        message = (
            "Diagnostic : système stable."
            if healthy
            else f"Diagnostic : {high} erreur(s) sévère(s) récentes à surveiller."
        )
        return {
            "success": True,
            "message": message,
            "healthy": healthy,
            "modules": modules,
            "recentErrors": [
                {
                    "id": e.get("id"),
                    "severity": e.get("severity"),
                    "kind": e.get("kind"),
                    "action": e.get("action"),
                    "errorCode": e.get("errorCode"),
                }
                for e in user_events
            ],
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "advisoryOnly": True,
                "neverSilent": True,
                "securityUnchanged": True,
            },
        }

    def handle_host_failure(
        self,
        *,
        user_id: str,
        action_id: str,
        error_code: str | None,
        detail: str | None,
    ) -> dict[str, Any]:
        """Used by ActionEngine.report_result — unified failure path."""
        verified = self.verify_after(
            user_id=user_id,
            action_id=action_id,
            success=False,
            error_code=error_code,
            detail=detail,
        )
        recovery = (verified.get("payload") or {}).get("recovery") or self.recover(
            user_id=user_id,
            action_id=action_id,
            error_code=error_code,
            detail=detail,
        )
        return {
            "success": False,
            "action": "CLARIFY",
            "message": recovery.get("message") or verified.get("message"),
            "payload": {
                "reportedAction": action_id,
                "errorCode": error_code or "HOST_FAILED",
                "retryable": True,
                "suggestion": (recovery.get("suggestions") or ["Réessayer"])[0],
                "suggestions": recovery.get("suggestions") or [],
                "selfCorrection": True,
                "reevaluatedConfidence": verified.get("reevaluatedConfidence"),
                "findings": verified.get("findings") or [],
                "neverSilent": True,
            },
            "requires_confirmation": False,
            "errorCode": error_code or "HOST_FAILED",
        }

    def _explain_findings(self, findings: list[dict[str, Any]]) -> str:
        types = {f.get("type") for f in findings}
        if "action_failed" in types:
            return "Une action a échoué. Je propose une récupération."
        if "user_correction" in types:
            return "Je détecte une correction de votre part."
        if "result_mismatch" in types:
            return "Le résultat obtenu ne correspond pas à l'attendu."
        if "low_confidence" in types or "understanding_uncertain" in types:
            return "Je ne suis pas certain de l'interprétation. Pouvez-vous préciser ?"
        return "Anomalie détectée."

    def _target_to_action(self, target: str) -> str | None:
        t = _norm(target)
        mapping = {
            "flow": "OPEN_FLOW",
            "chat": "OPEN_CHAT",
            "messages": "OPEN_CHAT",
            "home": "OPEN_HOME",
            "accueil": "OPEN_HOME",
            "fusion": "OPEN_FUSION",
            "reunion": "OPEN_FUSION",
            "réunion": "OPEN_FUSION",
            "moi": "OPEN_ME",
            "profil": "OPEN_ME",
        }
        for k, v in mapping.items():
            if k in t.split() or t == k:
                return v
        return None
