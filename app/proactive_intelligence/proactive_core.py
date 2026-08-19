"""Proactive Intelligence Core — attention decisions (Étape 32).

Pipeline:
  Situational → Prediction/Memory/Goals → Proactive → Attention →
  Notification / Voice / UI / Action (host)

Never auto-executes sensitive actions. Proactive ≠ intrusive.
"""

from __future__ import annotations

import hashlib
import logging
import time
import uuid
from collections import defaultdict, deque
from typing import Any

logger = logging.getLogger("jarvis.proactive_intelligence")

_PREF_MODE = "proactive.mode"  # more | normal | discreet | silent
_PREF_VOICE = "proactive.voice"
_PREF_MAX_PER_HOUR = "proactive.max_per_hour"
_PREF_DISABLED_TYPES = "proactive.disabled_types"
_PREF_FOCUS = "proactive.focus_mode"
_PREF_DND = "proactive.do_not_disturb"

_DECISIONS = (
    "IGNORE",
    "DEFER",
    "BATCH",
    "NOTIFY",
    "SUGGEST",
    "ASK_CONFIRMATION",
    "ACT",
)
_LEVELS = ("SILENT", "BACKGROUND", "UI", "NOTIFICATION", "VOICE", "URGENT")
_MODES = ("more", "normal", "discreet", "silent")

_DEFAULT_MAX_PER_HOUR = {"more": 24, "normal": 12, "discreet": 4, "silent": 0}
_COOLDOWN_SEC = {"more": 20.0, "normal": 45.0, "discreet": 120.0, "silent": 9999.0}
_MIN_SCORE = {"more": 0.35, "normal": 0.5, "discreet": 0.7, "silent": 1.1}

_SENSITIVE_ACT = {
    "publish",
    "delete",
    "buy",
    "share",
    "send",
    "modify",
    "transfer",
    "purchase",
}
_BUSY_STATES = {"in_fusion", "in_live", "in_call", "in_conversation", "in_mission"}
_MAX_PENDING = 80
_MAX_HISTORY = 60


def _now() -> float:
    return time.time()


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _norm_type(raw: Any) -> str:
    return str(raw or "generic").strip().lower().replace(" ", "_")[:64]


def _fingerprint(ev: dict[str, Any]) -> str:
    key = "|".join(
        [
            _norm_type(ev.get("type") or ev.get("source")),
            str(ev.get("object") or ev.get("subject") or ""),
            str(ev.get("dedupeKey") or ev.get("eventId") or ""),
        ]
    )
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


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


class ProactiveIntelligenceCore:
    def __init__(
        self,
        *,
        situational: Any | None = None,
        predictive: Any | None = None,
        mission: Any | None = None,
        goals: Any | None = None,
        memory: Any | None = None,
        learning: Any | None = None,
        world_model: Any | None = None,
        trust: Any | None = None,
        alerts: Any | None = None,
        fusion: Any | None = None,
        creator: Any | None = None,
        social: Any | None = None,
        optimize: Any | None = None,
        health: Any | None = None,
    ) -> None:
        self._situational = situational
        self._predictive = predictive
        self._mission = mission
        self._goals = goals
        self._memory = memory
        self._learning = learning
        self._world_model = world_model
        self._trust = trust
        self._alerts = alerts
        self._fusion = fusion
        self._creator = creator
        self._social = social
        self._optimize = optimize
        self._health = health
        self._pending: dict[str, deque[dict[str, Any]]] = defaultdict(
            lambda: deque(maxlen=_MAX_PENDING)
        )
        self._history: dict[str, deque[dict[str, Any]]] = defaultdict(
            lambda: deque(maxlen=_MAX_HISTORY)
        )
        self._last_notify: dict[str, dict[str, float]] = defaultdict(dict)
        self._rate_window: dict[str, deque[float]] = defaultdict(
            lambda: deque(maxlen=64)
        )
        self._disabled_local: dict[str, set[str]] = defaultdict(set)
        self._explanations: dict[str, str] = {}

    def bind(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            attr = f"_{k}" if not k.startswith("_") else k
            if hasattr(self, attr):
                setattr(self, attr, v)

    # ── public API ──────────────────────────────────────────────

    def status(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        mode = self._mode(user_id)
        return _ok(
            message="Proactive Intelligence prêt.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "status",
                "userMode": mode,
                "notSecondNotificationEngine": True,
                "notSecondPredictionEngine": True,
                "notSecondMemory": True,
                "notSecondGoalEngine": True,
                "notSecondActionEngine": True,
                "notSecondLearningEngine": True,
                "notSurveillance": True,
                "neverAutoExecuteSensitive": True,
                "proactiveNeAutonomieTotale": True,
                "composes": [
                    "situational",
                    "predictive",
                    "mission",
                    "goals",
                    "memory",
                    "learning",
                    "world_model",
                    "trust",
                ],
                "decisions": list(_DECISIONS),
                "levels": list(_LEVELS),
                "legacyProactiveEngineUntouched": True,
                "pending": len(self._pending.get(user_id, ())),
            },
        )

    def evaluate(
        self,
        *,
        user_id: str,
        event: dict[str, Any] | None = None,
        events: list[Any] | None = None,
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not self._scope_ok(user_id, funet_state, scope):
            return _ok(
                message="Accès refusé — isolation utilisateur.",
                success=False,
                latency_ms=int((_now() - t0) * 1000),
                payload={"denied": True, "decision": "IGNORE"},
            )

        raw_list = list(events or [])
        if event:
            raw_list.insert(0, event)
        if not raw_list:
            return _ok(
                message="Aucun événement à évaluer.",
                latency_ms=int((_now() - t0) * 1000),
                payload={"decision": "IGNORE", "level": "SILENT", "items": []},
            )

        frame = self._frame(user_id, funet_state, context)
        norms = [self._normalize(e, scope=scope) for e in raw_list if e]
        # privacy: drop foreign user events
        norms = [n for n in norms if self._event_allowed(user_id, n, scope)]

        # batch similar
        batches = self._group_batches(norms)
        decisions: list[dict[str, Any]] = []
        for group in batches:
            decisions.append(self._decide_group(user_id, group, frame, scope))

        # smart silence: all IGNORE / BACKGROUND → silence
        actionable = [
            d
            for d in decisions
            if d.get("decision") not in {"IGNORE", "DEFER", "BATCH"}
            or d.get("level") in {"NOTIFICATION", "VOICE", "URGENT", "UI"}
        ]
        silenced = not actionable and len(norms) > 0

        top = max(decisions, key=lambda d: float(d.get("attentionScore") or 0), default=None)
        summary_decision = (top or {}).get("decision", "IGNORE")
        summary_level = (top or {}).get("level", "SILENT")
        if silenced:
            summary_decision = "IGNORE"
            summary_level = "SILENT"

        for d in decisions:
            if d.get("decision") == "BATCH":
                for pe in d.get("events") or []:
                    self._pending[user_id].append(pe)
            if d.get("decision") not in {"IGNORE"} and d.get("level") != "SILENT":
                self._history[user_id].append(d)
                if d.get("id"):
                    self._explanations[str(d["id"])] = str(d.get("explanation") or "")

        return _ok(
            message=(
                "Silence — aucun événement ne mérite une interruption."
                if silenced
                else f"Décision proactive : {summary_decision} / {summary_level}."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "evaluate",
                "decision": summary_decision,
                "level": summary_level,
                "silenced": silenced,
                "items": decisions,
                "attention": frame.get("attention"),
                "responseOptions": [
                    "Do it",
                    "Not now",
                    "Ignore",
                    "Never suggest this",
                    "Show details",
                ],
                "neverAutoExecute": True,
                "scope": scope,
            },
        )

    def decide(
        self,
        *,
        user_id: str,
        event: dict[str, Any] | None = None,
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        **kwargs: Any,
    ) -> dict[str, Any]:
        return self.evaluate(
            user_id=user_id,
            event=event,
            funet_state=funet_state,
            context=context,
            scope=scope,
            **kwargs,
        )

    def attention(
        self,
        *,
        user_id: str,
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        event: dict[str, Any] | None = None,
        scope: str = "private",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        frame = self._frame(user_id, funet_state, context)
        attn = frame["attention"]
        mode = self._mode(user_id)
        focus = self._focus(user_id, funet_state)
        score = 0.0
        if event:
            norm = self._normalize(event, scope=scope)
            score = self._attention_score(user_id, norm, frame)
        interrupt = self._may_interrupt(user_id, score, attn, focus, mode, event)
        return _ok(
            message="État d'attention évalué.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "attention",
                "attention": attn,
                "focusMode": focus,
                "userMode": mode,
                "attentionScore": score,
                "mayInterrupt": interrupt["ok"],
                "reason": interrupt["reason"],
                "levelHint": interrupt.get("levelHint", "SILENT"),
            },
        )

    def batch(
        self,
        *,
        user_id: str,
        events: list[Any] | None = None,
        funet_state: dict[str, Any] | None = None,
        scope: str = "private",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        norms = [self._normalize(e, scope=scope) for e in (events or []) if e]
        groups = self._group_batches(norms)
        summaries = []
        for g in groups:
            summaries.append(
                {
                    "type": g[0].get("type") if g else "unknown",
                    "count": len(g),
                    "message": self._batch_message(g),
                    "events": g,
                }
            )
        return _ok(
            message=f"{len(summaries)} groupe(s) regroupé(s).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "batch",
                "groups": summaries,
                "rawCount": len(norms),
                "groupCount": len(summaries),
            },
        )

    def digest(
        self,
        *,
        user_id: str,
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        sinceSec: float | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not self._scope_ok(user_id, funet_state, scope):
            return _ok(
                message="Digest refusé.",
                success=False,
                payload={"denied": True},
            )
        cutoff = _now() - float(sinceSec if sinceSec is not None else 3600)
        hist = [
            h
            for h in self._history.get(user_id, ())
            if float(h.get("ts") or 0) >= cutoff
            and self._payload_scope_ok(h, scope)
        ]
        pending = [
            p
            for p in self._pending.get(user_id, ())
            if float(p.get("ts") or 0) >= cutoff
        ]
        # enrich from situational snapshot (hints only)
        situational_bits: list[str] = []
        if self._situational is not None:
            try:
                snap = self._situational.snapshot(
                    user_id=user_id, scope=scope, funet_state=funet_state
                )
                cur = (snap.get("payload") or {}).get("current") or {}
                if cur.get("active_mission"):
                    situational_bits.append("Une mission est en cours.")
                if cur.get("active_fusion"):
                    situational_bits.append("Une Fusion est active.")
            except Exception as exc:  # noqa: BLE001
                logger.debug("situational digest: %s", exc)

        mission_bits = self._mission_hints(user_id)
        items = []
        for h in list(hist)[-5:]:
            items.append(
                {
                    "id": h.get("id"),
                    "decision": h.get("decision"),
                    "summary": h.get("userMessage") or h.get("explanation"),
                    "type": (h.get("events") or [{}])[0].get("type")
                    if h.get("events")
                    else h.get("type"),
                }
            )
        for p in list(pending)[-5:]:
            items.append(
                {
                    "id": p.get("id"),
                    "decision": "BATCH",
                    "summary": f"Événement en attente : {p.get('type')}",
                    "type": p.get("type"),
                }
            )
        for m in mission_bits:
            items.append(m)

        important = [i for i in items if i]
        n = len(important)
        if n == 0:
            msg = "Rien d'important pendant ton absence."
        elif n == 1:
            msg = "Pendant ton absence, une chose importante s'est produite."
        else:
            msg = f"Pendant ton absence, {n} choses importantes se sont produites."

        return _ok(
            message=msg,
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "digest",
                "summary": msg,
                "items": important[:12],
                "hints": situational_bits,
                "scope": scope,
                "privateDataExposed": False,
            },
        )

    def return_assist(
        self,
        *,
        user_id: str,
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        **kwargs: Any,
    ) -> dict[str, Any]:
        dig = self.digest(
            user_id=user_id,
            funet_state=funet_state,
            context=context,
            scope=scope,
            **kwargs,
        )
        dig["payload"]["mode"] = "return"
        dig["message"] = dig["payload"].get("summary") or dig["message"]
        return dig

    def prefs_get(self, *, user_id: str, **_: Any) -> dict[str, Any]:
        return _ok(
            message="Préférences proactives.",
            payload={
                "mode": "prefs_get",
                "prefs": self._prefs_snapshot(user_id),
            },
        )

    def prefs_set(
        self,
        *,
        user_id: str,
        prefs: dict[str, Any] | None = None,
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        prefs = dict(prefs or {})
        # voice shortcuts
        low = (text or "").strip().lower()
        if "silencieux" in low or "silence" in low or "ne me préviens plus" in low:
            prefs["mode"] = "silent"
        elif "discret" in low:
            prefs["mode"] = "discreet"
        elif "plus proactif" in low or "plus d'alertes" in low:
            prefs["mode"] = "more"
        elif "normal" in low:
            prefs["mode"] = "normal"
        if "ne me préviens plus pour" in low or "never suggest" in low:
            # extract type token after pour/for
            token = low.split("pour")[-1].strip() if "pour" in low else ""
            if token:
                self._disabled_local[user_id].add(_norm_type(token.split()[0]))

        mode = prefs.get("mode")
        if mode in _MODES:
            self._set_pref(user_id, _PREF_MODE, mode)
        if "voice" in prefs:
            self._set_pref(user_id, _PREF_VOICE, _as_bool(prefs["voice"], True))
        if "focusMode" in prefs or "focus_mode" in prefs:
            self._set_pref(
                user_id,
                _PREF_FOCUS,
                _as_bool(prefs.get("focusMode", prefs.get("focus_mode")), False),
            )
        if "doNotDisturb" in prefs or "do_not_disturb" in prefs:
            self._set_pref(
                user_id,
                _PREF_DND,
                _as_bool(
                    prefs.get("doNotDisturb", prefs.get("do_not_disturb")), False
                ),
            )
        if "maxPerHour" in prefs:
            try:
                self._set_pref(user_id, _PREF_MAX_PER_HOUR, int(prefs["maxPerHour"]))
            except (TypeError, ValueError):
                pass
        if "disableType" in prefs:
            self._disabled_local[user_id].add(_norm_type(prefs["disableType"]))
            self._persist_disabled(user_id)

        return _ok(
            message="Préférences proactives mises à jour.",
            payload={
                "mode": "prefs_set",
                "prefs": self._prefs_snapshot(user_id),
            },
        )

    def feedback(
        self,
        *,
        user_id: str,
        decision_id: str | None = None,
        suggestionId: str | None = None,
        feedback: str = "",
        accepted: bool | None = None,
        event_type: str | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        fb = (feedback or "").strip().lower()
        sid = decision_id or suggestionId
        if accepted is True or fb in {"accepted", "do it", "yes"}:
            label = "Accepted"
        elif fb in {"deferred", "not now"}:
            label = "Deferred"
        elif fb in {"disabled", "never", "never suggest this"}:
            label = "Disabled"
            if event_type:
                self._disabled_local[user_id].add(_norm_type(event_type))
                self._persist_disabled(user_id)
        elif accepted is False or fb in {"rejected", "ignore", "ignored"}:
            label = "Rejected" if "reject" in fb or accepted is False else "Ignored"
        else:
            label = "Ignored"

        # Soft local bias via Memory prefs (no brutal rewrite; Learning needs consent).
        et = _norm_type(event_type or "any")
        if label == "Accepted":
            key = f"behavior.proactive.accepted.{et}"
            cur = float(self._get_pref(user_id, key, 0) or 0)
            self._set_pref(user_id, key, cur + 1)
        elif label in {"Rejected", "Ignored", "Disabled"}:
            key = f"behavior.proactive.rejected.{et}"
            cur = float(self._get_pref(user_id, key, 0) or 0)
            self._set_pref(user_id, key, cur + 1)

        return _ok(
            message=f"Feedback enregistré : {label}.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "feedback",
                "feedback": label,
                "decisionId": sid,
                "learnedSoftly": True,
                "learningEngineUntouchedWithoutConsent": True,
            },
        )

    def explain(
        self,
        *,
        user_id: str,
        decision_id: str | None = None,
        suggestionId: str | None = None,
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        sid = decision_id or suggestionId
        reason = self._explanations.get(str(sid or ""), "")
        if not reason and text:
            # find last history reason
            for h in reversed(list(self._history.get(user_id, ()))):
                reason = str(h.get("explanation") or "")
                if reason:
                    sid = h.get("id")
                    break
        if not reason:
            reason = "Je te l'ai signalé parce que c'était pertinent dans ton contexte actuel."
        return _ok(
            message=reason,
            payload={
                "mode": "explain",
                "decisionId": sid,
                "explanation": reason,
                "voiceLine": reason,
            },
        )

    def assist(
        self,
        *,
        user_id: str,
        text: str = "",
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        event: dict[str, Any] | None = None,
        events: list[Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        low = (text or "").strip().lower()
        if any(
            x in low
            for x in ("pourquoi", "why did you", "pourquoi tu m'as", "explique")
        ):
            return self.explain(user_id=user_id, text=text)
        if any(
            x in low
            for x in (
                "ne me préviens plus",
                "silence",
                "silencieux",
                "discret",
                "plus proactif",
                "mode normal",
            )
        ):
            return self.prefs_set(user_id=user_id, text=text)
        if any(x in low for x in ("digest", "résumé", "resume", "absence", "retour")):
            return self.return_assist(
                user_id=user_id,
                funet_state=funet_state,
                context=context,
                scope=scope,
            )
        if event or events:
            return self.evaluate(
                user_id=user_id,
                event=event,
                events=events,
                funet_state=funet_state,
                context=context,
                scope=scope,
            )
        # default: attention + light suggest from predictive
        attn = self.attention(
            user_id=user_id,
            funet_state=funet_state,
            context=context,
            scope=scope,
        )
        suggestions: list[dict[str, Any]] = []
        if self._predictive is not None and self._mode(user_id) != "silent":
            try:
                pred = self._predictive.predict(
                    user_id=user_id,
                    funet_state=funet_state or {},
                    context=context or {},
                    session_scope=scope,
                )
                pl = pred.get("payload") or {}
                for s in (pl.get("suggestions") or pl.get("items") or [])[:3]:
                    if isinstance(s, dict):
                        suggestions.append(
                            {
                                "text": s.get("message") or s.get("text") or str(s),
                                "confidence": s.get("confidence"),
                                "epistemic": "predicted",
                                "decision": "SUGGEST",
                            }
                        )
            except Exception as exc:  # noqa: BLE001
                logger.debug("predictive assist: %s", exc)
        return _ok(
            message="Assistance proactive.",
            payload={
                "mode": "assist",
                "attention": (attn.get("payload") or {}).get("attention"),
                "suggestions": suggestions,
                "prefs": self._prefs_snapshot(user_id),
                "neverAutoExecute": True,
            },
        )

    # ── internals ───────────────────────────────────────────────

    def _scope_ok(
        self,
        user_id: str,
        funet_state: dict[str, Any] | None,
        scope: str,
    ) -> bool:
        if funet_state and funet_state.get("userId"):
            if str(funet_state["userId"]) != str(user_id):
                return False
        return True

    def _event_allowed(
        self, user_id: str, norm: dict[str, Any], scope: str
    ) -> bool:
        owner = norm.get("userId")
        if owner and str(owner) != str(user_id):
            return False
        ev_scope = str(norm.get("scope") or "private").lower()
        req = scope.lower()
        if req == "public" and ev_scope != "public":
            return False
        if req == "session_shared" and ev_scope == "private":
            return False
        return True

    def _payload_scope_ok(self, item: dict[str, Any], scope: str) -> bool:
        req = scope.lower()
        for e in item.get("events") or []:
            ev_scope = str(e.get("scope") or "private").lower()
            if req == "public" and ev_scope != "public":
                return False
            if req == "session_shared" and ev_scope == "private":
                return False
        return True

    def _normalize(self, raw: Any, *, scope: str) -> dict[str, Any]:
        if not isinstance(raw, dict):
            raw = {"type": "generic", "object": str(raw)}
        etype = _norm_type(raw.get("type") or raw.get("kind") or "generic")
        urgency = str(raw.get("urgency") or raw.get("priority") or "normal").lower()
        if urgency in {"critical", "urgent"}:
            urgency = "critical"
        elif urgency in {"high", "important"}:
            urgency = "high"
        elif urgency in {"low", "minor"}:
            urgency = "low"
        elif urgency in {"background"}:
            urgency = "background"
        else:
            urgency = "normal"
        conf = float(raw.get("confidence") if raw.get("confidence") is not None else 0.7)
        relevance = float(
            raw.get("relevance") if raw.get("relevance") is not None else 0.5
        )
        exp = raw.get("expiration") or raw.get("expiresAt")
        expires_at = None
        if exp is not None:
            try:
                expires_at = float(exp)
                if expires_at > 1e12:  # ms
                    expires_at /= 1000.0
            except (TypeError, ValueError):
                expires_at = None
        eid = str(raw.get("id") or raw.get("eventId") or uuid.uuid4())
        return {
            "id": eid,
            "source": str(raw.get("source") or "host"),
            "type": etype,
            "relevance": _clamp(relevance),
            "urgency": urgency,
            "confidence": _clamp(conf),
            "context": dict(raw.get("context") or {}),
            "recommended_response": raw.get("recommended_response")
            or raw.get("recommendedResponse"),
            "required_permission": raw.get("required_permission")
            or raw.get("requiredPermission"),
            "expiration": expires_at,
            "object": raw.get("object") or raw.get("subject"),
            "scope": str(raw.get("scope") or scope).lower(),
            "userId": raw.get("userId"),
            "actionHint": raw.get("actionHint") or raw.get("action"),
            "security": bool(raw.get("security") or etype in {"security_alert", "trust_alert"}),
            "ts": float(raw.get("ts") or _now()),
            "fingerprint": _fingerprint({**raw, "type": etype, "eventId": eid}),
        }

    def _frame(
        self,
        user_id: str,
        funet_state: dict[str, Any] | None,
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        fs = dict(funet_state or {})
        ctx = dict(context or {})
        # situational snapshot when available
        if self._situational is not None:
            try:
                snap = self._situational.snapshot(
                    user_id=user_id, funet_state=fs, window="immediate"
                )
                cur = (snap.get("payload") or {}).get("current") or {}
                for k, v in cur.items():
                    fs.setdefault(k, v)
            except Exception as exc:  # noqa: BLE001
                logger.debug("situational frame: %s", exc)

        screen = str(fs.get("screen") or fs.get("active_screen") or ctx.get("screen") or "home").lower()
        activity = str(fs.get("activity") or "").lower()
        if fs.get("fusionId") or fs.get("active_fusion") or screen == "fusion" or activity == "fusion":
            state = "in_fusion"
        elif fs.get("liveId") or fs.get("active_live") or screen == "live" or activity == "live":
            state = "in_live"
        elif activity == "call" or fs.get("inCall"):
            state = "in_call"
        elif fs.get("conversationId") or screen == "chat":
            state = "in_conversation"
        elif fs.get("missionId") or fs.get("active_mission"):
            state = "in_mission"
        else:
            state = "available"
        return {
            "screen": screen,
            "attention": {
                "state": state,
                "busy": state in _BUSY_STATES,
                "screen": screen,
            },
            "funetState": fs,
            "context": ctx,
        }

    def _group_batches(
        self, norms: list[dict[str, Any]]
    ) -> list[list[dict[str, Any]]]:
        # dedupe by fingerprint first
        seen: set[str] = set()
        unique: list[dict[str, Any]] = []
        for n in norms:
            fp = n["fingerprint"]
            if fp in seen:
                continue
            # also suppress identical type+object within window via last_notify later
            seen.add(fp)
            unique.append(n)

        buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for n in unique:
            if n.get("security") or n.get("urgency") == "critical":
                buckets[f"critical:{n['id']}"].append(n)
            else:
                buckets[n["type"]].append(n)
        return list(buckets.values())

    def _batch_message(self, group: list[dict[str, Any]]) -> str:
        if not group:
            return ""
        t = group[0].get("type", "événement")
        n = len(group)
        labels = {
            "new_notification": "notifications",
            "reaction": "réactions",
            "chat_message": "messages",
            "new_message": "messages",
        }
        label = labels.get(str(t), f"{t}")
        if n == 1:
            return f"1 {label.rstrip('s') if label.endswith('s') else label}"
        return f"{n} {label}"

    def _decide_group(
        self,
        user_id: str,
        group: list[dict[str, Any]],
        frame: dict[str, Any],
        scope: str,
    ) -> dict[str, Any]:
        # expiration filter
        alive = []
        for e in group:
            exp = e.get("expiration")
            if exp is not None and float(exp) < _now():
                continue
            alive.append(e)
        if not alive:
            return {
                "id": str(uuid.uuid4()),
                "decision": "IGNORE",
                "level": "SILENT",
                "attentionScore": 0.0,
                "explanation": "Événement expiré — plus pertinent.",
                "events": group,
                "ts": _now(),
            }

        if len(alive) >= 3 and not any(
            e.get("security") or e.get("urgency") == "critical" for e in alive
        ):
            # batch minor swarm
            score = max(self._attention_score(user_id, e, frame) for e in alive)
            mode = self._mode(user_id)
            if mode == "silent" and not any(e.get("security") for e in alive):
                return {
                    "id": str(uuid.uuid4()),
                    "decision": "IGNORE",
                    "level": "SILENT",
                    "attentionScore": score,
                    "explanation": "Mode silencieux — événements mineurs ignorés.",
                    "events": alive,
                    "userMessage": None,
                    "ts": _now(),
                }
            return {
                "id": str(uuid.uuid4()),
                "decision": "BATCH",
                "level": "BACKGROUND",
                "attentionScore": score,
                "explanation": f"Je te le signale parce que {self._batch_message(alive)} méritent un regroupement.",
                "userMessage": self._batch_message(alive),
                "events": alive,
                "ts": _now(),
            }

        top = max(alive, key=lambda e: self._attention_score(user_id, e, frame))
        return self._decide_one(user_id, top, frame, extra=alive)

    def _decide_one(
        self,
        user_id: str,
        ev: dict[str, Any],
        frame: dict[str, Any],
        *,
        extra: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        did = str(uuid.uuid4())
        score = self._attention_score(user_id, ev, frame)
        mode = self._mode(user_id)
        attn = frame["attention"]
        focus = self._focus(user_id, frame.get("funetState"))
        disabled = self._disabled_types(user_id)

        if ev.get("type") in disabled:
            return {
                "id": did,
                "decision": "IGNORE",
                "level": "SILENT",
                "attentionScore": score,
                "explanation": "Tu as demandé de ne plus être prévenu pour ce type.",
                "events": [ev],
                "ts": _now(),
            }

        # quality gate
        if not self._would_help(ev, score, mode):
            return {
                "id": did,
                "decision": "IGNORE",
                "level": "SILENT",
                "attentionScore": score,
                "explanation": "Suggestion sans valeur identifiable.",
                "events": [ev],
                "ts": _now(),
            }

        # security overrides silence
        security = bool(ev.get("security") or ev.get("type") in {"security_alert", "trust_alert"})
        if security:
            level = "URGENT"
            decision = "NOTIFY"
            msg = "Alerte de sécurité détectée."
            explanation = "Je te le signale parce qu'une alerte de sécurité l'exige."
            self._mark_notified(user_id, ev)
            return {
                "id": did,
                "decision": decision,
                "level": level,
                "attentionScore": max(score, 0.95),
                "userMessage": msg,
                "explanation": explanation,
                "confidencePhrase": "priorité sécurité",
                "events": extra or [ev],
                "responseOptions": ["Show details", "Ignore"],
                "ts": _now(),
                "securityOverride": True,
            }

        if mode == "silent":
            return {
                "id": did,
                "decision": "IGNORE",
                "level": "SILENT",
                "attentionScore": score,
                "explanation": "Mode silencieux actif.",
                "events": [ev],
                "ts": _now(),
            }

        # cooldown / rate
        if self._in_cooldown(user_id, ev) or not self._rate_ok(user_id, mode):
            return {
                "id": did,
                "decision": "DEFER",
                "level": "BACKGROUND",
                "attentionScore": score,
                "explanation": "Anti-spam : reporté (cooldown / rate limit).",
                "events": [ev],
                "ts": _now(),
            }

        gate = self._may_interrupt(user_id, score, attn, focus, mode, ev)
        action_hint = str(ev.get("actionHint") or ev.get("recommended_response") or "").lower()
        needs_confirm = bool(ev.get("required_permission")) or any(
            s in action_hint for s in _SENSITIVE_ACT
        )
        low_conf = float(ev.get("confidence") or 0) < 0.55

        if score < _MIN_SCORE.get(mode, 0.5):
            decision, level = "IGNORE", "SILENT"
            msg = None
            explanation = "Score d'attention insuffisant."
        elif needs_confirm:
            decision, level = "ASK_CONFIRMATION", "UI"
            msg = "Action sensible — confirmation requise."
            explanation = "Je te le signale parce qu'une action sensible nécessite ton accord."
        elif ev.get("type") in {"mission_blocked", "mission_awaiting_approval"} or (
            "mission" in ev.get("type", "") and ev.get("urgency") in {"high", "critical"}
        ):
            decision, level = "SUGGEST", "NOTIFICATION" if not attn["busy"] else "UI"
            msg = "Ta mission attend ton autorisation."
            explanation = "Je te le signale parce que ta mission est bloquée."
        elif gate["ok"] and score >= 0.75 and ev.get("urgency") in {"high", "critical"}:
            voice_ok = self._voice_ok(user_id) and not attn["busy"]
            decision = "NOTIFY"
            level = "VOICE" if voice_ok else "NOTIFICATION"
            msg = self._user_message(ev, frame)
            explanation = f"Je te le signale parce que {ev.get('type')} est important maintenant."
        elif gate["ok"] and score >= 0.55:
            decision, level = "SUGGEST", "UI"
            msg = self._user_message(ev, frame)
            if low_conf:
                msg = f"Je pense que tu pourrais vouloir : {msg}"
            explanation = f"Je te le propose parce que c'est pertinent sur {frame['screen']}."
        elif attn["busy"] and score >= 0.55:
            decision, level = "DEFER", "BACKGROUND"
            msg = None
            explanation = "Utilisateur occupé — reporté."
        else:
            decision, level = "IGNORE", "SILENT"
            msg = None
            explanation = "Pas assez pertinent pour interrompre."

        # ACT only for low-risk reversible without sensitive verbs
        if (
            decision == "SUGGEST"
            and action_hint
            and not needs_confirm
            and score >= 0.85
            and mode == "more"
            and not any(s in action_hint for s in _SENSITIVE_ACT)
        ):
            # still never auto-exec — mark as ACT suggestion for host
            decision = "ACT"
            level = "UI"
            explanation = (
                "Action proactive proposée (faible risque) — exécution host uniquement après accord."
            )

        if decision in {"NOTIFY", "SUGGEST", "ASK_CONFIRMATION", "ACT"}:
            self._mark_notified(user_id, ev)

        return {
            "id": did,
            "decision": decision,
            "level": level,
            "attentionScore": round(score, 3),
            "userMessage": msg,
            "explanation": explanation,
            "confidencePhrase": (
                "Je pense que…" if low_conf else "Suggestion pertinente"
            ),
            "events": extra or [ev],
            "responseOptions": [
                "Do it",
                "Not now",
                "Ignore",
                "Never suggest this",
                "Show details",
            ],
            "neverAutoExecute": True,
            "ts": _now(),
        }

    def _attention_score(
        self, user_id: str, ev: dict[str, Any], frame: dict[str, Any]
    ) -> float:
        urgency_w = {
            "critical": 1.0,
            "high": 0.8,
            "normal": 0.5,
            "low": 0.3,
            "background": 0.1,
        }.get(str(ev.get("urgency")), 0.5)
        importance = urgency_w
        relevance = float(ev.get("relevance") or 0.5)
        confidence = float(ev.get("confidence") or 0.7)
        # user activity: lower score when busy unless security
        activity_factor = 0.55 if frame["attention"]["busy"] else 1.0
        if ev.get("security"):
            activity_factor = 1.0
        # prefs
        mode = self._mode(user_id)
        pref_factor = {"more": 1.15, "normal": 1.0, "discreet": 0.75, "silent": 0.0}.get(
            mode, 1.0
        )
        # risk: higher risk → more careful (slightly lower proactive push unless security)
        risk = 0.2
        if ev.get("required_permission") or any(
            s in str(ev.get("actionHint") or "").lower() for s in _SENSITIVE_ACT
        ):
            risk = 0.7
        risk_factor = 1.0 if ev.get("security") else (1.0 - 0.25 * risk)
        # timing: screen affinity
        timing = 0.5
        screen = frame.get("screen") or ""
        et = str(ev.get("type") or "")
        if screen and screen in et:
            timing = 0.85
        if "fusion" in et and screen == "fusion":
            timing = 0.9
        if "mission" in et:
            timing = 0.85
        # learning soft bias
        learn_bias = self._learn_bias(user_id, et)

        score = (
            0.22 * importance
            + 0.22 * relevance
            + 0.18 * confidence
            + 0.12 * activity_factor
            + 0.10 * pref_factor
            + 0.08 * risk_factor
            + 0.08 * timing
        )
        score = _clamp(score + learn_bias)
        return score

    def _learn_bias(self, user_id: str, etype: str) -> float:
        # inspect recent feedback history counts in memory prefs if present
        try:
            prefs = self._get_all_prefs(user_id)
            key_pos = f"behavior.proactive.accepted.{etype}"
            key_neg = f"behavior.proactive.rejected.{etype}"
            pos = float(prefs.get(key_pos) or 0)
            neg = float(prefs.get(key_neg) or 0)
            if pos + neg < 1:
                return 0.0
            return _clamp((pos - neg) / (pos + neg + 1.0) * 0.15, -0.15, 0.15)
        except Exception:  # noqa: BLE001
            return 0.0

    def _would_help(self, ev: dict[str, Any], score: float, mode: str) -> bool:
        if ev.get("security"):
            return True
        if str(ev.get("type")) in {"heartbeat", "noise", "telemetry"}:
            return False
        if float(ev.get("relevance") or 0) < 0.15 and float(ev.get("confidence") or 0) < 0.4:
            return False
        if mode == "discreet" and score < 0.65:
            return False
        return True

    def _may_interrupt(
        self,
        user_id: str,
        score: float,
        attn: dict[str, Any],
        focus: bool,
        mode: str,
        event: Any,
    ) -> dict[str, Any]:
        ev = event if isinstance(event, dict) else {}
        security = bool(
            ev.get("security")
            or _norm_type(ev.get("type")) in {"security_alert", "trust_alert"}
        )
        if security:
            return {"ok": True, "reason": "Sécurité prime sur le silence.", "levelHint": "URGENT"}
        if mode == "silent":
            return {"ok": False, "reason": "Mode silencieux.", "levelHint": "SILENT"}
        if focus or self._dnd(user_id):
            if score >= 0.9 and str(ev.get("urgency")) == "critical":
                return {"ok": True, "reason": "Critique malgré focus.", "levelHint": "NOTIFICATION"}
            return {"ok": False, "reason": "Focus / DND actif.", "levelHint": "BACKGROUND"}
        if attn.get("busy") and str(ev.get("urgency")) not in {"critical", "high"}:
            return {
                "ok": False,
                "reason": f"Occupé ({attn.get('state')}) — pas d'interruption.",
                "levelHint": "BACKGROUND",
            }
        if score < _MIN_SCORE.get(mode, 0.5):
            return {"ok": False, "reason": "Score trop bas.", "levelHint": "SILENT"}
        return {"ok": True, "reason": "Interruption utile.", "levelHint": "UI"}

    def _user_message(self, ev: dict[str, Any], frame: dict[str, Any]) -> str:
        t = str(ev.get("type") or "")
        if "fusion" in t and "join" in t:
            return "Une personne importante vient de rejoindre ta Fusion."
        if "fusion" in t and ("soon" in t or "reminder" in t):
            return "Tu as une Fusion dans quelques minutes."
        if "mission" in t:
            return "Ta mission attend ton autorisation."
        if "deadline" in t or "reminder" in t:
            return "Tu avais prévu de terminer cette tâche aujourd'hui."
        if "live" in t:
            return "Événement important pendant ton Live."
        obj = ev.get("object")
        if obj:
            return f"Mise à jour : {t} — {obj}"
        return f"Mise à jour pertinente : {t}"

    def _mission_hints(self, user_id: str) -> list[dict[str, Any]]:
        if self._mission is None:
            return []
        out: list[dict[str, Any]] = []
        try:
            if hasattr(self._mission, "progress"):
                prog = self._mission.progress(user_id=user_id)
                pl = prog.get("payload") or {}
                missions = pl.get("missions") or pl.get("items") or []
                for m in missions[:3]:
                    if not isinstance(m, dict):
                        continue
                    st = str(m.get("status") or "").lower()
                    if st in {"awaiting_approval", "blocked", "paused"}:
                        out.append(
                            {
                                "id": m.get("id") or m.get("missionId"),
                                "decision": "SUGGEST",
                                "summary": "Ta mission attend ton autorisation.",
                                "type": "mission_blocked",
                            }
                        )
        except Exception as exc:  # noqa: BLE001
            logger.debug("mission hints: %s", exc)
        return out

    def _mode(self, user_id: str) -> str:
        raw = self._get_pref(user_id, _PREF_MODE, "normal")
        m = str(raw or "normal").lower()
        return m if m in _MODES else "normal"

    def _focus(self, user_id: str, funet_state: dict[str, Any] | None) -> bool:
        if funet_state and (
            _as_bool(funet_state.get("focusMode"))
            or _as_bool(funet_state.get("doNotDisturb"))
        ):
            return True
        return _as_bool(self._get_pref(user_id, _PREF_FOCUS, False))

    def _dnd(self, user_id: str) -> bool:
        return _as_bool(self._get_pref(user_id, _PREF_DND, False))

    def _voice_ok(self, user_id: str) -> bool:
        return _as_bool(self._get_pref(user_id, _PREF_VOICE, True), True)

    def _disabled_types(self, user_id: str) -> set[str]:
        local = set(self._disabled_local.get(user_id, set()))
        raw = self._get_pref(user_id, _PREF_DISABLED_TYPES, [])
        if isinstance(raw, list):
            local |= {_norm_type(x) for x in raw}
        elif isinstance(raw, str) and raw:
            local |= {_norm_type(x) for x in raw.split(",")}
        return local

    def _persist_disabled(self, user_id: str) -> None:
        self._set_pref(
            user_id, _PREF_DISABLED_TYPES, sorted(self._disabled_types(user_id))
        )

    def _prefs_snapshot(self, user_id: str) -> dict[str, Any]:
        mode = self._mode(user_id)
        max_h = self._get_pref(
            user_id, _PREF_MAX_PER_HOUR, _DEFAULT_MAX_PER_HOUR.get(mode, 12)
        )
        return {
            "mode": mode,
            "voice": self._voice_ok(user_id),
            "focusMode": _as_bool(self._get_pref(user_id, _PREF_FOCUS, False)),
            "doNotDisturb": self._dnd(user_id),
            "maxPerHour": int(max_h) if max_h is not None else 12,
            "disabledTypes": sorted(self._disabled_types(user_id)),
        }

    def _get_pref(self, user_id: str, key: str, default: Any = None) -> Any:
        prefs = self._get_all_prefs(user_id)
        return prefs.get(key, default)

    def _get_all_prefs(self, user_id: str) -> dict[str, Any]:
        if self._memory is None:
            return {}
        try:
            if hasattr(self._memory, "get_preferences"):
                return dict(self._memory.get_preferences(user_id) or {})
        except Exception as exc:  # noqa: BLE001
            logger.debug("prefs read: %s", exc)
        return {}

    def _set_pref(self, user_id: str, key: str, value: Any) -> None:
        if self._memory is None:
            return
        try:
            if hasattr(self._memory, "set_preference"):
                self._memory.set_preference(user_id, key, value)
            elif hasattr(self._memory, "update_preference"):
                self._memory.update_preference(user_id, key, value)
        except Exception as exc:  # noqa: BLE001
            logger.debug("prefs write: %s", exc)

    def _in_cooldown(self, user_id: str, ev: dict[str, Any]) -> bool:
        mode = self._mode(user_id)
        cd = _COOLDOWN_SEC.get(mode, 45.0)
        last = self._last_notify[user_id].get(ev["fingerprint"])
        if last is None:
            # also by type
            last = self._last_notify[user_id].get(f"type:{ev['type']}")
        if last is None:
            return False
        return (_now() - last) < cd

    def _mark_notified(self, user_id: str, ev: dict[str, Any]) -> None:
        now = _now()
        self._last_notify[user_id][ev["fingerprint"]] = now
        self._last_notify[user_id][f"type:{ev['type']}"] = now
        self._rate_window[user_id].append(now)

    def _rate_ok(self, user_id: str, mode: str) -> bool:
        max_h = self._get_pref(
            user_id, _PREF_MAX_PER_HOUR, _DEFAULT_MAX_PER_HOUR.get(mode, 12)
        )
        try:
            limit = int(max_h)
        except (TypeError, ValueError):
            limit = _DEFAULT_MAX_PER_HOUR.get(mode, 12)
        if limit <= 0:
            return False
        cutoff = _now() - 3600
        window = [t for t in self._rate_window[user_id] if t >= cutoff]
        self._rate_window[user_id] = deque(window, maxlen=64)
        return len(window) < limit
