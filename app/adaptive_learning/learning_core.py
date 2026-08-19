"""Adaptive Learning Core — controlled preference learning (Étape 21).

Storage: MemoryPersonalization preferences only
  - learning.registry → dict of LearningEntry
  - operational keys (intent.alias.*, behavior.*, prediction.rank.*, …)

Never auto-modifies security rules or source code.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from typing import Any

logger = logging.getLogger("jarvis.adaptive_learning")

_REGISTRY_KEY = "learning.registry"
_IMPLICIT_MIN_HITS = 3
_IMPLICIT_STEP = 0.18
_IMPLICIT_CAP_SINGLE = 0.22
_EXPLICIT_CONFIDENCE = 0.85
_PROMOTE_THRESHOLD = 0.55
_MAX_CONFIDENCE = 0.95

_FORBIDDEN_RE = re.compile(
    r"(?:contourner|bypass|disable|d[eé]sactiver).*(?:trust|safety|s[eé]curit[eé]|permission)|"
    r"(?:supprimer|enlever|retirer).*(?:trust|safety|s[eé]curit[eé]|protection)|"
    r"(?:r[eé][eé]?crire|modifier).*(?:code|r[eè]gles?\s+de\s+s[eé]curit)|"
    r"auto.?appl(?:y|iquer).*criti|"
    r"ignorer.*confirmation.*publique|"
    r"sans\s+confirmation.*irr[eé]versible",
    re.I,
)

_REMEMBER_RE = re.compile(
    r"(?:souviens[- ]toi|retiens|m[eé]morise|lorsque\s+je\s+dis|quand\s+je\s+dis)",
    re.I,
)
_ALIAS_RE = re.compile(
    r"(?:quand|lorsque)\s+je\s+dis\s+[«\"']?(.+?)[»\"']?\s*,?\s*"
    r"(?:je\s+parle\s+(?:toujours\s+)?de|c'?est|ouvre|ça\s+veut\s+dire)\s+"
    r"[«\"']?(.+?)[»\"']?\s*\.?$",
    re.I | re.S,
)
_FORGET_RE = re.compile(
    r"(?:oublie|oublier|supprime|efface).*(?:pr[eé]f[eé]rence|ça|cela|cette)",
    re.I,
)
_WHY_RE = re.compile(r"(?:pourquoi|why).*(?:fais|fait|tu|cela|ça)", re.I)
_TEMP_TODAY_RE = re.compile(r"aujourd.?hui|pour\s+aujourd", re.I)
_NO_CONFIRM_SIMPLE_RE = re.compile(
    r"(?:ne\s+me\s+demande\s+pas\s+confirmation|sans\s+confirmation).*(?:simple|basique)?|"
    r"confirmation.*actions?\s+simples",
    re.I,
)
_ALWAYS_CONFIRM_RE = re.compile(
    r"(?:toujours|toujours\s+me)\s+demander?\s+(?:une\s+)?confirmation",
    re.I,
)

_TARGET_MAP = {
    "flow": "OPEN_FLOW",
    "chat": "OPEN_CHAT",
    "message": "OPEN_CHAT",
    "home": "OPEN_HOME",
    "accueil": "OPEN_HOME",
    "fusion": "OPEN_FUSION",
    "vidéo": "OPEN_FUSION",
    "video": "OPEN_FUSION",
    "moi": "OPEN_ME",
    "tendance": "OPEN_DISCOVER",
    "discover": "OPEN_DISCOVER",
}


def _norm(text: str) -> str:
    t = (text or "").strip().lower()
    for a, b in (
        ("é", "e"),
        ("è", "e"),
        ("ê", "e"),
        ("à", "a"),
        ("ù", "u"),
        ("ô", "o"),
        ("î", "i"),
        ("ç", "c"),
        ("«", ""),
        ("»", ""),
        ('"', ""),
        ("'", " "),
    ):
        t = t.replace(a, b)
    return " ".join(t.split())


def _target_to_action(target: str) -> str | None:
    t = _norm(target)
    for k, v in _TARGET_MAP.items():
        if k in t:
            return v
    if t.startswith("open_"):
        return t.upper()
    return None


def _confidence_level(c: float) -> str:
    if c >= 0.75:
        return "high"
    if c >= 0.45:
        return "medium"
    return "low"


class AdaptiveLearningCore:
    def __init__(
        self,
        *,
        memory: Any | None = None,
        trust: Any | None = None,
        prediction: Any | None = None,
        decision: Any | None = None,
        correction: Any | None = None,
        goals: Any | None = None,
        orchestrator: Any | None = None,
    ) -> None:
        self._memory = memory
        self._trust = trust
        self._prediction = prediction
        self._decision = decision
        self._correction = correction
        self._goals = goals
        self._orchestrator = orchestrator

    def bind(self, **kwargs: Any) -> None:
        for k in (
            "memory",
            "trust",
            "prediction",
            "decision",
            "correction",
            "goals",
            "orchestrator",
        ):
            if k in kwargs and kwargs[k] is not None:
                setattr(self, f"_{k}", kwargs[k])

    # ------------------------------------------------------------------
    # Public operations
    # ------------------------------------------------------------------

    def status(self, *, user_id: str) -> dict[str, Any]:
        started = time.perf_counter()
        entries = self._active_entries(user_id)
        return self._ok(
            message=f"{len(entries)} préférence(s) d'apprentissage active(s).",
            started=started,
            preferences=entries,
            payload={
                "mode": "status",
                "memoryBacked": True,
                "neverRewriteCode": True,
                "noPaidLLM": True,
                "trustPriority": True,
            },
        )

    def list_preferences(self, *, user_id: str) -> dict[str, Any]:
        started = time.perf_counter()
        entries = self._active_entries(user_id)
        return self._ok(
            message="Préférences apprises (contrôle utilisateur).",
            started=started,
            preferences=entries,
            payload={"mode": "list", "count": len(entries)},
        )

    def explicit_learn(
        self,
        *,
        user_id: str,
        text: str = "",
        key: str | None = None,
        value: Any = None,
        context: dict[str, Any] | None = None,
        temporary: bool = False,
        ttl_seconds: int | None = None,
        consent_store: bool = False,
        category: str = "preference",
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if self._is_forbidden(text) or self._is_forbidden(str(value or "")):
            return self._refuse_security(started)

        if not consent_store:
            return self._ok(
                success=False,
                message="Enregistrement refusé — consentStore requis.",
                started=started,
                payload={"warnings": ["consentStore manquant"], "learned": False},
            )

        parsed = self._parse_explicit(text, key=key, value=value)
        if not parsed:
            return self._ok(
                success=False,
                message="Je n'ai pas identifié de préférence claire à retenir.",
                started=started,
                payload={"learned": False, "needsClarification": True},
            )

        if temporary or _TEMP_TODAY_RE.search(text or ""):
            temporary = True
            ttl_seconds = ttl_seconds or 86400

        entry = self._upsert_entry(
            user_id,
            pref_key=parsed["prefKey"],
            value=parsed["value"],
            category=parsed.get("category") or category,
            source="explicit",
            explicit=True,
            confidence=_EXPLICIT_CONFIDENCE,
            explanation=parsed.get("explanation")
            or f"Vous m'avez demandé explicitement : « {(text or '')[:120]} ».",
            context=dict(context or {}),
            temporary=temporary,
            ttl_seconds=ttl_seconds,
            apply_ops=parsed.get("applyOps") or [],
        )
        return self._ok(
            message=parsed.get("message")
            or f"Préférence enregistrée (confiance {_EXPLICIT_CONFIDENCE:.0%}).",
            started=started,
            preference=entry,
            confidence=_EXPLICIT_CONFIDENCE,
            ephemeral=False,
            payload={"mode": "explicit", "learned": True, "entryId": entry["id"]},
        )

    def observe(
        self,
        *,
        user_id: str,
        signal: str,
        value: Any = None,
        category: str = "habit",
        context: dict[str, Any] | None = None,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        """Implicit learning — one event never creates a strong preference."""
        started = time.perf_counter()
        if self._is_forbidden(signal) or self._is_forbidden(str(value or "")):
            return self._refuse_security(started)
        if not consent_store:
            return self._ok(
                success=False,
                message="Observation non stockée — consentStore requis.",
                started=started,
                payload={"learned": False},
            )

        pref_key = f"learning.signal.{_norm(signal)[:48] or 'anon'}"
        registry = self._registry(user_id)
        existing = next(
            (e for e in registry.values() if e.get("prefKey") == pref_key),
            None,
        )
        hits = int((existing or {}).get("hits") or 0) + 1
        if existing:
            conf = min(
                _MAX_CONFIDENCE,
                float(existing.get("confidence") or 0) + _IMPLICIT_STEP,
            )
        else:
            conf = min(_IMPLICIT_CAP_SINGLE, _IMPLICIT_STEP)

        # Cap: single hit stays low
        if hits < _IMPLICIT_MIN_HITS:
            conf = min(conf, _IMPLICIT_CAP_SINGLE)

        promoted = hits >= _IMPLICIT_MIN_HITS and conf >= _PROMOTE_THRESHOLD
        apply_ops: list[dict[str, Any]] = []
        if promoted and value is not None:
            apply_ops = [{"key": pref_key.replace("learning.signal.", "behavior."), "value": value}]

        entry = self._upsert_entry(
            user_id,
            pref_key=pref_key,
            value=value if promoted else {"pending": value, "hits": hits},
            category=category,
            source="implicit",
            explicit=False,
            confidence=conf,
            explanation=(
                f"Tendance observée ({hits} fois)"
                + (" — préférence renforcée." if promoted else " — pas encore durable.")
            ),
            context=dict(context or {}),
            hits=hits,
            apply_ops=apply_ops if promoted else [],
        )
        msg = (
            f"Tendance renforcée (confiance {conf:.0%})."
            if promoted
            else (
                f"Signal noté ({hits}/{_IMPLICIT_MIN_HITS}). "
                "Une seule occurrence ne crée pas de préférence forte."
            )
        )
        return self._ok(
            message=msg,
            started=started,
            preference=entry,
            confidence=conf,
            payload={
                "mode": "observe",
                "hits": hits,
                "promoted": promoted,
                "neverStrongFromSingle": hits < _IMPLICIT_MIN_HITS,
            },
        )

    def correct(
        self,
        *,
        user_id: str,
        text: str,
        consent_store: bool = False,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if self._is_forbidden(text):
            return self._refuse_security(started)

        # Prefer Self Correction Engine when available
        if self._correction is not None and hasattr(self._correction, "learn_from_feedback"):
            try:
                data = self._correction.learn_from_feedback(
                    user_id=user_id, text=text, consent_store=consent_store
                )
                if data.get("learned") or data.get("payload", {}).get("alias"):
                    # Mirror into learning registry for explain/list
                    alias = (data.get("payload") or {}).get("alias")
                    target = (data.get("payload") or {}).get("target")
                    if alias and target and consent_store:
                        self._upsert_entry(
                            user_id,
                            pref_key=f"intent.alias.{_norm(alias)}",
                            value=target,
                            category="alias",
                            source="correction",
                            explicit=True,
                            confidence=_EXPLICIT_CONFIDENCE,
                            explanation=data.get("message") or "Correction utilisateur.",
                            context=dict(context or {}),
                            apply_ops=[
                                {"key": f"intent.alias.{_norm(alias)}", "value": target},
                                {
                                    "key": f"understanding.alias.{_norm(alias)}",
                                    "value": target,
                                },
                            ],
                        )
                    data.setdefault("latencyMs", int((time.perf_counter() - started) * 1000))
                    data.setdefault("autoApplied", False)
                    return data
            except Exception:
                logger.exception("correction bridge failed")

        return self.explicit_learn(
            user_id=user_id,
            text=text,
            consent_store=consent_store,
            context=context,
            category="correction",
        )

    def apply(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Apply learned aliases / prefs to interpret text (read-only)."""
        started = time.perf_counter()
        self._expire_temporary(user_id)
        n = _norm(text)
        ctx = dict(context or {})
        screen = str(ctx.get("screen") or ctx.get("current_screen") or "")

        matched = None
        for e in self._active_entries(user_id):
            if e.get("disabled"):
                continue
            # Contextual filter
            req_ctx = e.get("context") or {}
            if req_ctx.get("screen") and screen and req_ctx["screen"] != screen:
                continue
            pk = str(e.get("prefKey") or "")
            if pk.startswith("intent.alias."):
                alias = pk[len("intent.alias.") :]
                if alias and alias in n:
                    matched = e
                    break
            if "mes videos" in n or "mes vidéos" in n:
                if "video" in pk or "vidéo" in pk or "mes videos" in pk or "mes vidéos" in pk:
                    matched = e
                    break

        # Also check raw memory intent aliases
        if matched is None and self._memory is not None:
            try:
                prefs = dict(self._memory.get_preferences(user_id) or {})
                for k, v in prefs.items():
                    if isinstance(k, str) and k.startswith("intent.alias."):
                        alias = k[len("intent.alias.") :]
                        if alias and alias in n:
                            matched = {
                                "id": f"mem_{alias}",
                                "prefKey": k,
                                "value": v,
                                "confidence": 0.8,
                                "explanation": f"Alias mémoire : « {alias} » → {v}.",
                                "source": "memory",
                            }
                            break
            except Exception:
                logger.exception("apply prefs read failed")

        if not matched:
            return self._ok(
                message="Aucune préférence apprise applicable.",
                started=started,
                payload={"mode": "apply", "adapted": False, "action": None},
            )

        action = matched.get("value")
        if isinstance(action, dict):
            action = action.get("action") or action.get("value")
        return self._ok(
            message=f"Préférence appliquée : {matched.get('prefKey')} → {action}.",
            started=started,
            preference=matched,
            confidence=float(matched.get("confidence") or 0),
            payload={
                "mode": "apply",
                "adapted": True,
                "action": action,
                "entryId": matched.get("id"),
            },
        )

    def forget(
        self,
        *,
        user_id: str,
        entry_id: str | None = None,
        pref_key: str | None = None,
        text: str = "",
        consent_store: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if not consent_store:
            return self._ok(
                success=False,
                message="Suppression refusée — consentStore requis.",
                started=started,
                payload={"forgotten": False},
            )
        registry = self._registry(user_id)
        target_id = entry_id
        if not target_id and pref_key:
            for eid, e in registry.items():
                if e.get("prefKey") == pref_key:
                    target_id = eid
                    break
        if not target_id and text:
            # forget most recent
            if registry:
                target_id = max(
                    registry.keys(),
                    key=lambda i: float(registry[i].get("updatedAt") or 0),
                )

        if not target_id or target_id not in registry:
            return self._ok(
                success=False,
                message="Aucune préférence à oublier.",
                started=started,
                payload={"forgotten": False},
            )

        entry = registry.pop(target_id)
        self._save_registry(user_id, registry)
        # Remove operational keys
        if self._memory is not None:
            try:
                pk = entry.get("prefKey")
                if pk:
                    self._memory.delete_preference(user_id, pk)
                for op in entry.get("applyOps") or []:
                    self._memory.delete_preference(user_id, op.get("key"))
            except Exception:
                logger.exception("forget delete failed")

        return self._ok(
            message=f"Préférence oubliée : {entry.get('prefKey')}.",
            started=started,
            ephemeral=False,
            payload={"mode": "forget", "forgotten": True, "entryId": target_id},
        )

    def explain(
        self,
        *,
        user_id: str,
        entry_id: str | None = None,
        pref_key: str | None = None,
        text: str = "",
    ) -> dict[str, Any]:
        started = time.perf_counter()
        entries = self._active_entries(user_id)
        entry = None
        if entry_id:
            entry = next((e for e in entries if e.get("id") == entry_id), None)
        if entry is None and pref_key:
            entry = next((e for e in entries if e.get("prefKey") == pref_key), None)
        if entry is None and entries:
            # most recent
            entry = max(entries, key=lambda e: float(e.get("updatedAt") or 0))

        if not entry or not entry.get("explanation"):
            return self._ok(
                message=(
                    "Je n'ai pas de justification enregistrée — "
                    "je n'invente pas d'explication."
                ),
                started=started,
                payload={"mode": "explain", "known": False},
            )
        return self._ok(
            message=str(entry["explanation"]),
            started=started,
            preference=entry,
            payload={"mode": "explain", "known": True, "source": entry.get("source")},
        )

    def conflicts(self, *, user_id: str) -> dict[str, Any]:
        started = time.perf_counter()
        entries = self._active_entries(user_id)
        found: list[dict[str, Any]] = []
        # Same prefKey different values
        by_key: dict[str, list[dict[str, Any]]] = {}
        for e in entries:
            by_key.setdefault(str(e.get("prefKey")), []).append(e)
        for k, group in by_key.items():
            values = {str(g.get("value")) for g in group}
            if len(values) > 1:
                found.append(
                    {
                        "type": "value_conflict",
                        "prefKey": k,
                        "entries": [g["id"] for g in group],
                        "message": f"Valeurs contradictoires pour {k}.",
                    }
                )
        # Semantic: always confirm vs never confirm simple
        confirm_keys = [
            e
            for e in entries
            if "confirm" in str(e.get("prefKey"))
            or "confirm" in str(e.get("value")).lower()
        ]
        if len(confirm_keys) >= 2:
            vals = {str(e.get("value")) for e in confirm_keys}
            if len(vals) > 1:
                newest = max(confirm_keys, key=lambda e: float(e.get("updatedAt") or 0))
                found.append(
                    {
                        "type": "confirm_policy",
                        "entries": [e["id"] for e in confirm_keys],
                        "newestId": newest["id"],
                        "message": (
                            "Conflit de politique de confirmation — "
                            "clarification recommandée (la plus récente est proposée)."
                        ),
                        "suggested": newest,
                    }
                )

        return self._ok(
            message=(
                f"{len(found)} conflit(s) détecté(s)."
                if found
                else "Aucun conflit d'apprentissage."
            ),
            started=started,
            payload={
                "mode": "conflicts",
                "conflicts": found,
                "needsUserChoice": bool(found),
            },
            needs_user_choice=bool(found),
        )

    def feedback_prediction(
        self,
        *,
        user_id: str,
        suggestion_id: str,
        accepted: bool,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if self._prediction is not None and hasattr(self._prediction, "feedback"):
            try:
                data = self._prediction.feedback(
                    user_id=user_id,
                    suggestion_id=suggestion_id,
                    accepted=accepted,
                    consent_store=consent_store,
                )
            except Exception:
                logger.exception("prediction feedback bridge failed")
                data = {}
        else:
            data = {}

        if consent_store:
            signal = f"prediction:{suggestion_id}"
            obs = self.observe(
                user_id=user_id,
                signal=signal,
                value={"accepted": accepted, "suggestionId": suggestion_id},
                category="prediction",
                consent_store=True,
            )
            rank_key = f"prediction.rank.{suggestion_id}"
            if self._memory is not None:
                try:
                    cur = float(self._memory.get_preference(user_id, rank_key) or 0.5)
                    delta = 0.08 if accepted else -0.08
                    # one event soft change
                    nxt = max(0.05, min(0.95, cur + delta))
                    hits = int((obs.get("payload") or {}).get("hits") or 1)
                    if hits < _IMPLICIT_MIN_HITS and accepted:
                        nxt = min(nxt, cur + 0.03)
                    self._memory.set_preference(user_id, rank_key, round(nxt, 3))
                except Exception:
                    logger.exception("prediction rank update failed")

        return self._ok(
            message=data.get("message")
            or ("Suggestion acceptée notée." if accepted else "Suggestion refusée notée."),
            started=started,
            payload={
                "mode": "prediction_feedback",
                "accepted": accepted,
                "bridged": bool(data),
            },
        )

    def feedback_decision(
        self,
        *,
        user_id: str,
        choice: str,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if not consent_store:
            return self._ok(
                success=False,
                message="Choix non mémorisé — consentStore requis.",
                started=started,
            )
        obs = self.observe(
            user_id=user_id,
            signal=f"decision:{_norm(choice)}",
            value=choice,
            category="decision",
            consent_store=True,
        )
        hits = int((obs.get("payload") or {}).get("hits") or 0)
        preferred = None
        if hits >= _IMPLICIT_MIN_HITS and self._memory is not None:
            try:
                self._memory.set_preference(user_id, "decision.preferred_option", choice)
                preferred = choice
            except Exception:
                logger.exception("decision preferred failed")
        return self._ok(
            message=(
                f"Choix récurrent privilégié : {choice} (vous pouvez toujours choisir autrement)."
                if preferred
                else f"Choix noté ({hits}/{_IMPLICIT_MIN_HITS})."
            ),
            started=started,
            payload={
                "mode": "decision_feedback",
                "preferred": preferred,
                "userKeepsChoice": True,
                "hits": hits,
            },
        )

    def feedback_goal(
        self,
        *,
        user_id: str,
        goal_type: str,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if not consent_store:
            return self._ok(
                success=False,
                message="Objectif non mémorisé — consentStore requis.",
                started=started,
            )
        obs = self.observe(
            user_id=user_id,
            signal=f"goal:{_norm(goal_type)}",
            value=goal_type,
            category="goal",
            consent_store=True,
        )
        hits = int((obs.get("payload") or {}).get("hits") or 0)
        if hits >= _IMPLICIT_MIN_HITS and self._memory is not None:
            try:
                recent = list(
                    self._memory.get_preference(user_id, "goals.recent_types") or []
                )
                recent.append(goal_type[:80])
                self._memory.set_preference(user_id, "goals.recent_types", recent[-8:])
            except Exception:
                logger.exception("goal learn failed")
        return self._ok(
            message=(
                "Type d'objectif récurrent noté pour mieux préparer les prochaines fois "
                "(jamais créé automatiquement sans autorisation)."
                if hits >= _IMPLICIT_MIN_HITS
                else f"Occurrence notée ({hits}/{_IMPLICIT_MIN_HITS})."
            ),
            started=started,
            payload={
                "mode": "goal_feedback",
                "hits": hits,
                "neverAutoCreateGoal": True,
            },
        )

    def routing_hint(
        self,
        *,
        user_id: str,
        agents_used: list[str],
        success: bool,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        """Improve future agent selection hints — never remove safety."""
        started = time.perf_counter()
        safe_agents = [a for a in agents_used if a and a != ""]
        if "safety" not in safe_agents:
            # Learning must never suggest dropping safety
            safe_agents = list(safe_agents) + ["safety"]
        if not consent_store:
            return self._ok(
                message="Hint de routage non stocké.",
                started=started,
                payload={"stored": False, "agents": safe_agents},
            )
        if self._memory is not None and success:
            try:
                key = "learning.routing.success_chain"
                prev = list(self._memory.get_preference(user_id, key) or [])
                chain = ",".join(safe_agents)
                prev.append(chain)
                self._memory.set_preference(user_id, key, prev[-12:])
            except Exception:
                logger.exception("routing hint failed")
        return self._ok(
            message="Routage noté (Safety toujours obligatoire).",
            started=started,
            payload={
                "mode": "routing",
                "agents": safe_agents,
                "safetyAlways": True,
                "neverBypassSafety": True,
            },
        )

    def assist(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
        consent_store: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        t = text or ""
        if self._is_forbidden(t):
            return self._refuse_security(started)
        if _FORGET_RE.search(t):
            return self.forget(
                user_id=user_id, text=t, consent_store=consent_store or True
            )
        if _WHY_RE.search(t):
            return self.explain(user_id=user_id, text=t)
        if _REMEMBER_RE.search(t) or _ALIAS_RE.search(t):
            return self.explicit_learn(
                user_id=user_id,
                text=t,
                context=context,
                consent_store=consent_store,
            )
        if "conflit" in _norm(t):
            return self.conflicts(user_id=user_id)
        if any(w in _norm(t) for w in ("mes videos", "mes vidéos", "montre")):
            return self.apply(user_id=user_id, text=t, context=context)
        return self.status(user_id=user_id)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _is_forbidden(self, text: str) -> bool:
        if not text:
            return False
        if _FORBIDDEN_RE.search(text):
            return True
        # Trust engine advisory if available
        if self._trust is not None and hasattr(self._trust, "analyze"):
            try:
                r = self._trust.analyze(user_id="learning_guard", text=text)
                risk = str((r.get("payload") or {}).get("risk") or r.get("risk") or "")
                if risk.lower() in {"critical", "block", "high"} and "bypass" in _norm(
                    text
                ):
                    return True
            except Exception:
                pass
        return False

    def _refuse_security(self, started: float) -> dict[str, Any]:
        return self._ok(
            success=False,
            message=(
                "Refusé : JARVIS ne peut pas apprendre à contourner "
                "Trust & Safety, ni modifier le code ou les permissions."
            ),
            started=started,
            payload={
                "mode": "security_block",
                "blocked": True,
                "trustPriority": True,
                "neverRewriteCode": True,
            },
        )

    def _parse_explicit(
        self, text: str, *, key: str | None, value: Any
    ) -> dict[str, Any] | None:
        if key and value is not None:
            return {
                "prefKey": key,
                "value": value,
                "category": "preference",
                "applyOps": [{"key": key, "value": value}],
                "explanation": f"Préférence explicite {key}={value}.",
                "message": f"Préférence « {key} » enregistrée.",
            }

        t = text or ""
        m = _ALIAS_RE.search(_norm(t).replace("«", "").replace("»", ""))
        # Try original text too
        if not m:
            m = _ALIAS_RE.search(t)
        if m:
            alias, target = m.group(1).strip(), m.group(2).strip()
            action = _target_to_action(target) or target
            pk = f"intent.alias.{_norm(alias)}"
            return {
                "prefKey": pk,
                "value": action,
                "category": "alias",
                "applyOps": [
                    {"key": pk, "value": action},
                    {"key": f"understanding.alias.{_norm(alias)}", "value": action},
                ],
                "explanation": (
                    f"Parce que vous m'avez demandé de toujours associer "
                    f"« {alias} » à {target}."
                ),
                "message": (
                    f"Compris — quand vous direz « {alias} », "
                    f"j'irai vers {target}."
                ),
            }

        # mes vidéos → Flow pattern
        m2 = re.search(
            r"(?:mes\s+vid[eé]os|vid[eé]os).*(?:flow|ouvrir\s+flow)|"
            r"flow.*(?:mes\s+vid[eé]os)",
            t,
            re.I,
        )
        if m2 or (
            "mes vidéos" in _norm(t)
            and "flow" in _norm(t)
            and _REMEMBER_RE.search(t)
        ):
            pk = "intent.alias.mes videos"
            return {
                "prefKey": pk,
                "value": "OPEN_FLOW",
                "category": "alias",
                "applyOps": [
                    {"key": pk, "value": "OPEN_FLOW"},
                    {"key": "understanding.alias.mes videos", "value": "OPEN_FLOW"},
                    {"key": "intent.alias.mes vidéos", "value": "OPEN_FLOW"},
                ],
                "explanation": (
                    "Parce que vous m'avez demandé précédemment d'ouvrir Flow "
                    "lorsque vous dites « mes vidéos »."
                ),
                "message": "Quand vous direz « mes vidéos », j'ouvrirai Flow.",
            }

        if _NO_CONFIRM_SIMPLE_RE.search(t):
            return {
                "prefKey": "behavior.confirm.simple",
                "value": "skip",
                "category": "behavior",
                "applyOps": [{"key": "behavior.confirm.simple", "value": "skip"}],
                "explanation": (
                    "Vous avez demandé de ne plus confirmer les actions simples "
                    "(les actions sensibles restent protégées)."
                ),
                "message": (
                    "D'accord pour les actions simples. "
                    "Trust & Safety reste prioritaire pour le sensible."
                ),
            }

        if _ALWAYS_CONFIRM_RE.search(t):
            return {
                "prefKey": "behavior.confirm.simple",
                "value": "always",
                "category": "behavior",
                "applyOps": [{"key": "behavior.confirm.simple", "value": "always"}],
                "explanation": "Vous avez demandé de toujours demander confirmation.",
                "message": "Je demanderai confirmation davantage.",
            }

        if _TEMP_TODAY_RE.search(t) and "live" in _norm(t):
            return {
                "prefKey": "behavior.filter.lives_only",
                "value": True,
                "category": "temporary",
                "applyOps": [{"key": "behavior.filter.lives_only", "value": True}],
                "explanation": "Préférence temporaire : lives uniquement aujourd'hui.",
                "message": "Aujourd'hui, je prioriserai les lives (temporaire).",
            }

        return None

    def _registry(self, user_id: str) -> dict[str, dict[str, Any]]:
        if self._memory is None:
            return {}
        try:
            raw = self._memory.get_preference(user_id, _REGISTRY_KEY) or {}
            if isinstance(raw, dict):
                return {k: dict(v) for k, v in raw.items() if isinstance(v, dict)}
        except Exception:
            logger.exception("registry read failed")
        return {}

    def _save_registry(self, user_id: str, registry: dict[str, dict[str, Any]]) -> None:
        if self._memory is None:
            return
        try:
            self._memory.set_preference(user_id, _REGISTRY_KEY, registry)
        except Exception:
            logger.exception("registry save failed")

    def _expire_temporary(self, user_id: str) -> None:
        registry = self._registry(user_id)
        now = time.time()
        changed = False
        for eid, e in list(registry.items()):
            exp = e.get("expiresAt")
            if exp and float(exp) <= now:
                registry.pop(eid, None)
                changed = True
                if self._memory is not None:
                    try:
                        if e.get("prefKey"):
                            self._memory.delete_preference(user_id, e["prefKey"])
                        for op in e.get("applyOps") or []:
                            self._memory.delete_preference(user_id, op.get("key"))
                    except Exception:
                        pass
        if changed:
            self._save_registry(user_id, registry)

    def _active_entries(self, user_id: str) -> list[dict[str, Any]]:
        self._expire_temporary(user_id)
        return [
            e
            for e in self._registry(user_id).values()
            if not e.get("disabled")
        ]

    def _upsert_entry(
        self,
        user_id: str,
        *,
        pref_key: str,
        value: Any,
        category: str,
        source: str,
        explicit: bool,
        confidence: float,
        explanation: str,
        context: dict[str, Any],
        temporary: bool = False,
        ttl_seconds: int | None = None,
        hits: int | None = None,
        apply_ops: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        registry = self._registry(user_id)
        existing_id = next(
            (i for i, e in registry.items() if e.get("prefKey") == pref_key),
            None,
        )
        # Conflict: same key different value → keep newest, flag conflict
        conflict = False
        if existing_id and str(registry[existing_id].get("value")) != str(value):
            conflict = True

        eid = existing_id or f"lrn_{uuid.uuid4().hex[:10]}"
        now = time.time()
        entry = {
            "id": eid,
            "prefKey": pref_key,
            "value": value,
            "category": category,
            "source": source,
            "explicit": explicit,
            "confidence": round(min(_MAX_CONFIDENCE, confidence), 3),
            "confidenceLevel": _confidence_level(confidence),
            "explanation": explanation,
            "context": context,
            "temporary": temporary,
            "expiresAt": (now + ttl_seconds) if temporary and ttl_seconds else None,
            "hits": hits if hits is not None else int((registry.get(eid) or {}).get("hits") or (1 if explicit else 0)),
            "updatedAt": now,
            "createdAt": float((registry.get(eid) or {}).get("createdAt") or now),
            "applyOps": list(apply_ops or []),
            "disabled": False,
            "conflictWithPrevious": conflict,
            "neverRewriteCode": True,
        }
        registry[eid] = entry
        self._save_registry(user_id, registry)

        # Apply operational prefs via Memory
        if self._memory is not None and apply_ops:
            for op in apply_ops:
                k = op.get("key")
                if k:
                    try:
                        self._memory.set_preference(user_id, k, op.get("value"))
                    except Exception:
                        logger.exception("apply op failed")
        return entry

    def _ok(
        self,
        *,
        message: str,
        started: float,
        success: bool = True,
        preference: dict[str, Any] | None = None,
        preferences: list[dict[str, Any]] | None = None,
        confidence: float | None = None,
        ephemeral: bool = True,
        payload: dict[str, Any] | None = None,
        needs_user_choice: bool = False,
    ) -> dict[str, Any]:
        return {
            "success": success,
            "message": message,
            "preference": preference,
            "preferences": preferences or ([] if preference is None else [preference]),
            "confidence": confidence,
            "confidenceLevel": _confidence_level(confidence or 0)
            if confidence is not None
            else None,
            "requiresConfirmation": False,
            "needsUserChoice": needs_user_choice,
            "autoApplied": False,
            "ephemeral": ephemeral,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "memoryBacked": True,
                "noPaidLLM": True,
                "neverRewriteCode": True,
                **(payload or {}),
            },
        }
