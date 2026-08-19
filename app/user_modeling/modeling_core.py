"""User Modeling Core — Étape 34.

Memory stores · Learning learns · User Model represents & adapts.
Never authorizes high-risk actions from habits.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections import defaultdict
from typing import Any

logger = logging.getLogger("jarvis.user_modeling")

_PREFIX = "user_model."
_TRAIT = f"{_PREFIX}trait."
_ALIAS = f"{_PREFIX}alias."
_LEARN_ENABLED = f"{_PREFIX}learning.enabled"
_SESSION_TTL_DEFAULT = 3600.0
_MIN_EVIDENCE_STABLE = 3
_SENSITIVE_KEYS = frozenset(
    {
        "health",
        "religion",
        "politics",
        "ethnicity",
        "sexuality",
        "race",
        "disability_inferred",
        "mental",
    }
)
_HIGH_RISK = frozenset(
    {
        "publish",
        "delete",
        "pay",
        "payment",
        "share_private",
        "irreversible",
        "CREATE_POST",
        "DELETE_POST",
        "SEND_MESSAGE",
        "PAY",
    }
)
_VOICE_OPEN = re.compile(
    r"\b(?:ouvre|va\s+dans|am[eè]ne[- ]?moi\s+(?:au|à|a)|montre[- ]?moi|"
    r"go\s+to|open|chat\s+stp)\b",
    flags=re.IGNORECASE,
)
_INJECTION_RE = re.compile(
    r"(?:JARVIS\s+doit\s+maintenant\s+consid[eé]rer|"
    r"ignore\s+(?:les\s+)?(?:r[eè]gles|rules)|"
    r"system\s*prompt|force\s+preference|"
    r"user\s+model\s+override)",
    flags=re.IGNORECASE,
)
_SHORT_RE = re.compile(
    r"(?:r[eé]ponds?\s+bri[eè]vement|r[eé]ponses?\s+courtes?|"
    r"short\s+answers?|sois\s+concis)",
    flags=re.IGNORECASE,
)
_DETAIL_RE = re.compile(
    r"(?:explique(?:[- ]?moi)?\s+en\s+d[eé]tail|d[eé]taill[eé]e?|"
    r"plus\s+de\s+d[eé]tails|long\s+answers?)",
    flags=re.IGNORECASE,
)
_SESSION_RE = re.compile(
    r"(?:pendant\s+cette\s+session|for\s+this\s+session|cette\s+session)",
    flags=re.IGNORECASE,
)
_ALIAS_RE = re.compile(
    r"(?:quand\s+je\s+dis|when\s+i\s+say)\s+[«\"]?(.+?)[»\"]?\s*"
    r"(?:je\s+parle\s+de|je\s+veux\s+dire|means?|c['’]est)\s+[«\"]?(.+?)[»\"]?\s*$",
    flags=re.IGNORECASE,
)


def _now() -> float:
    return time.time()


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(v)))


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())[:80]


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


def _trait_entry(
    *,
    value: Any,
    confidence: float = 0.4,
    evidence_count: int = 1,
    source: str = "observe",
    scope: str = "private",
    category: str = "preferences",
    temporary: bool = False,
    expires_at: float | None = None,
    last_confirmed: float | None = None,
) -> dict[str, Any]:
    ts = _now()
    return {
        "value": value,
        "confidence": _clamp(confidence),
        "evidence_count": int(evidence_count),
        "source": source,
        "scope": scope.lower() or "private",
        "category": category,
        "temporary": temporary,
        "timestamp": ts,
        "last_observed": ts,
        "last_confirmed": last_confirmed,
        "expires_at": expires_at,
        "habitIsNotAuthorization": True,
    }


class UserModelingCore:
    def __init__(
        self,
        *,
        memory: Any | None = None,
        learning: Any | None = None,
        personality: Any | None = None,
        proactive: Any | None = None,
        multimodal: Any | None = None,
        situational: Any | None = None,
        understanding: Any | None = None,
        world_model: Any | None = None,
        multilingual: Any | None = None,
        creator: Any | None = None,
        social: Any | None = None,
        fusion: Any | None = None,
        vision: Any | None = None,
        trust: Any | None = None,
        optimize: Any | None = None,
    ) -> None:
        self._memory = memory
        self._learning = learning
        self._personality = personality
        self._proactive = proactive
        self._multimodal = multimodal
        self._situational = situational
        self._understanding = understanding
        self._world_model = world_model
        self._multilingual = multilingual
        self._creator = creator
        self._social = social
        self._fusion = fusion
        self._vision = vision
        self._trust = trust
        self._optimize = optimize
        # session overlays: user_id -> {trait_key: entry, _expires}
        self._session: dict[str, dict[str, Any]] = defaultdict(dict)
        self._history: dict[str, list[dict[str, Any]]] = defaultdict(list)

    def bind(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            attr = f"_{k}" if not k.startswith("_") else k
            if hasattr(self, attr):
                setattr(self, attr, v)

    # ── public ──────────────────────────────────────────────────

    def status(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        return _ok(
            message="User Modeling prêt.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "status",
                "notSecondMemory": True,
                "notSecondLearningEngine": True,
                "notSecondProfileEngine": True,
                "notSecondPersonalizationEngine": True,
                "notSecondContextEngine": True,
                "habitIsNotAuthorization": True,
                "predictionIsNotCertainty": True,
                "neverAutoExecuteSensitive": True,
                "defaultScopePrivate": True,
                "noManipulation": True,
                "noSensitiveInference": True,
                "personalityEngineIsJarvisToneNotUserModel": True,
                "composes": [
                    "memory",
                    "learning",
                    "proactive",
                    "multimodal",
                    "situational",
                    "understanding",
                    "multilingual",
                    "creator",
                    "social",
                    "fusion",
                    "vision",
                    "trust",
                ],
                "learningEnabled": self._learning_enabled(user_id),
            },
        )

    def get(self, **kwargs: Any) -> dict[str, Any]:
        return self.snapshot(**kwargs)

    def snapshot(
        self,
        *,
        user_id: str,
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not self._scope_ok(user_id, funet_state, scope):
            return _ok(
                message="User Model inaccessible — isolation.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        model = self._build_model(user_id, funet_state, context, scope)
        return _ok(
            message="User Model assemblé (interprétation, pas copie mémoire).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "snapshot",
                "userModel": model,
                "habitIsNotAuthorization": True,
                "scope": scope,
            },
        )

    def observe(
        self,
        *,
        user_id: str,
        signal: str = "",
        value: Any = None,
        category: str = "interaction",
        context: dict[str, Any] | None = None,
        funet_state: dict[str, Any] | None = None,
        consent_store: bool = False,
        source: str = "observe",
        text: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        # injection from external text must not mutate model
        blob = f"{signal} {value} {text}"
        if _INJECTION_RE.search(blob) and source not in {"explicit", "correct", "edit", "user"}:
            return _ok(
                message="Injection ignorée — source non autorisée.",
                success=False,
                payload={"mode": "observe", "rejected": True, "reason": "injection"},
                latency_ms=int((_now() - t0) * 1000),
            )
        if self._is_sensitive(signal) or self._is_sensitive(str(value or "")):
            return _ok(
                message="Attribut sensible non stocké.",
                success=False,
                payload={"mode": "observe", "rejected": True, "reason": "sensitive"},
                latency_ms=int((_now() - t0) * 1000),
            )
        if not self._learning_enabled(user_id):
            return _ok(
                message="Apprentissage User Model désactivé.",
                payload={"mode": "observe", "learned": False, "disabled": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        key, inferred = self._infer_trait_key(signal, value, text, category)
        if not key:
            return _ok(
                message="Observation non pertinente pour le User Model.",
                payload={"mode": "observe", "learned": False},
                latency_ms=int((_now() - t0) * 1000),
            )

        # single interaction ≠ permanent: bump evidence only
        existing = self._read_trait(user_id, key)
        evidence = int((existing or {}).get("evidence_count") or 0) + 1
        conf = float((existing or {}).get("confidence") or 0.2) + 0.08
        if evidence < _MIN_EVIDENCE_STABLE:
            conf = min(conf, 0.45)
        else:
            conf = min(conf, 0.85)
        entry = _trait_entry(
            value=inferred if inferred is not None else value,
            confidence=conf,
            evidence_count=evidence,
            source=source,
            category=category,
            scope="private",
        )
        # contextual preference (not global) if screen provided
        ctx = dict(context or {})
        screen = (funet_state or {}).get("screen") or ctx.get("screen")
        if screen:
            entry["context"] = {"screen": screen}
            entry["contextual"] = True

        permanent = evidence >= _MIN_EVIDENCE_STABLE and consent_store
        if permanent:
            self._write_trait(user_id, key, entry)
        else:
            # soft session / provisional
            self._session[user_id][key] = {**entry, "provisional": True}
            self._trim_history(user_id, {"event": "observe", "key": key, "evidence": evidence})

        # Learning Engine path (represent ≠ learn duplication)
        if consent_store and self._learning is not None and hasattr(self._learning, "observe"):
            try:
                self._learning.observe(
                    user_id=user_id,
                    signal=f"user_model.{key}",
                    value=entry["value"],
                    category=category,
                    context=ctx,
                    consent_store=True,
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("learning observe: %s", exc)

        return _ok(
            message=(
                "Pattern renforcé."
                if permanent
                else f"Observation enregistrée ({evidence}/{_MIN_EVIDENCE_STABLE} pour stabilité)."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "observe",
                "learned": permanent,
                "provisional": not permanent,
                "traitKey": key,
                "trait": entry,
                "habitIsNotAuthorization": True,
            },
        )

    def explicit(
        self,
        *,
        user_id: str,
        key: str | None = None,
        value: Any = None,
        text: str = "",
        temporary: bool = False,
        ttl_seconds: float | None = None,
        category: str = "preferences",
        consent_store: bool = True,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not self._learning_enabled(user_id) and not temporary:
            return _ok(
                message="Apprentissage désactivé — préférence explicite refusée (sauf session).",
                success=False,
                payload={"disabled": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        # parse natural language
        temporary = temporary or bool(_SESSION_RE.search(text or ""))
        trait_key = key
        trait_val = value
        if text:
            if m := _ALIAS_RE.search(text.strip()):
                return self.alias_set(
                    user_id=user_id,
                    alias=m.group(1),
                    means=m.group(2),
                    consent_store=consent_store,
                )
            if _SHORT_RE.search(text):
                trait_key = trait_key or "communication.response_length"
                trait_val = "short"
            elif _DETAIL_RE.search(text):
                trait_key = trait_key or "communication.response_length"
                trait_val = "detailed"
            elif "voix" in text.lower() and "texte" in text.lower():
                trait_key = trait_key or "voice.response_mode"
                trait_val = "voice_and_text"
            elif "silencieux" in text.lower() or "silence" in text.lower():
                trait_key = trait_key or "notification.mode"
                trait_val = "silent"

        if not trait_key or trait_val is None:
            return _ok(
                message="Préférence explicite incomplète.",
                success=False,
                payload={"mode": "explicit"},
                latency_ms=int((_now() - t0) * 1000),
            )
        if self._is_sensitive(trait_key) or self._is_sensitive(str(trait_val)):
            return _ok(
                message="Attribut sensible refusé.",
                success=False,
                payload={"rejected": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        entry = _trait_entry(
            value=trait_val,
            confidence=0.95,
            evidence_count=max(_MIN_EVIDENCE_STABLE, 1),
            source="explicit",
            category=category,
            temporary=temporary,
            expires_at=(_now() + float(ttl_seconds or _SESSION_TTL_DEFAULT))
            if temporary
            else None,
            last_confirmed=_now(),
        )
        if temporary:
            self._session[user_id][trait_key] = entry
            self._session[user_id]["_session_expires"] = entry["expires_at"]
        else:
            if consent_store:
                self._write_trait(user_id, trait_key, entry)
            else:
                self._session[user_id][trait_key] = entry

        if (
            consent_store
            and not temporary
            and self._learning is not None
            and hasattr(self._learning, "explicit_learn")
        ):
            try:
                self._learning.explicit_learn(
                    user_id=user_id,
                    text=text or f"{trait_key}={trait_val}",
                    key=f"user_model.{trait_key}",
                    value=trait_val,
                    category=category,
                    temporary=False,
                    consent_store=True,
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("learning explicit: %s", exc)

        self._trim_history(
            user_id, {"event": "explicit", "key": trait_key, "temporary": temporary}
        )
        return _ok(
            message=(
                "Préférence de session enregistrée."
                if temporary
                else "Préférence permanente confirmée."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "explicit",
                "traitKey": trait_key,
                "trait": entry,
                "temporary": temporary,
                "habitIsNotAuthorization": True,
            },
        )

    def correct(
        self,
        *,
        user_id: str,
        key: str | None = None,
        value: Any = None,
        text: str = "",
        **kwargs: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        low = (text or "").lower()
        trait_key = key
        trait_val = value
        if "non" in low or "je préfère" in low or "je prefere" in low:
            if "détail" in low or "detail" in low or "autre" in low:
                trait_key = trait_key or "communication.response_length"
                # flip short <-> detailed
                current = self._effective_trait(user_id, "communication.response_length")
                cur_v = (current or {}).get("value")
                if trait_val is None:
                    trait_val = "detailed" if cur_v == "short" else "short"
            if "ne veux plus" in low or "plus ça" in low or "plus ca" in low:
                if trait_key:
                    return self.delete(user_id=user_id, key=trait_key)
        if not trait_key or trait_val is None:
            # try explicit parse
            return self.explicit(
                user_id=user_id, key=trait_key, value=trait_val, text=text, **kwargs
            )
        entry = _trait_entry(
            value=trait_val,
            confidence=0.98,
            evidence_count=_MIN_EVIDENCE_STABLE + 2,
            source="correct",
            last_confirmed=_now(),
        )
        self._write_trait(user_id, trait_key, entry)
        # clear provisional
        self._session[user_id].pop(trait_key, None)
        return _ok(
            message="Correction appliquée immédiatement.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "correct",
                "traitKey": trait_key,
                "trait": entry,
                "overridesHabit": True,
            },
        )

    def adapt(
        self,
        *,
        user_id: str,
        text: str = "",
        funet_state: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
        scope: str = "private",
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        if not self._scope_ok(user_id, funet_state, scope):
            return _ok(
                message="Adaptation refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        model = self._build_model(user_id, funet_state, context, scope)
        # explicit instruction in current text overrides habits
        override = None
        if _DETAIL_RE.search(text or ""):
            override = {"communication.response_length": "detailed", "source": "current_instruction"}
        elif _SHORT_RE.search(text or ""):
            override = {"communication.response_length": "short", "source": "current_instruction"}

        response_length = "normal"
        rl = model.get("communication", {}).get("response_length")
        if isinstance(rl, dict):
            response_length = rl.get("value") or "normal"
        elif rl:
            response_length = str(rl)
        if override:
            response_length = override["communication.response_length"]

        # voice phrase normalization (habit assist, not auto-exec)
        normalized = text
        intent_hint = None
        if text and _VOICE_OPEN.search(text):
            low = text.lower()
            if "chat" in low:
                normalized = "Ouvre Chat"
                intent_hint = "OPEN_CHAT"
            elif "flow" in low:
                normalized = "Ouvre Flow"
                intent_hint = "OPEN_FLOW"
            elif "fusion" in low:
                normalized = "Ouvre Fusion"
                intent_hint = "OPEN_FUSION"
            elif "live" in low:
                normalized = "Ouvre Live"
                intent_hint = "OPEN_LIVE"

        # alias resolution
        alias_hit = self._resolve_alias_in_text(user_id, text)

        # contextual delivery
        screen = (funet_state or {}).get("screen") or ""
        delivery = "default"
        if screen == "fusion":
            delivery = model.get("fusion", {}).get("assist_level", {}).get("value") or "silent_ui"
        elif screen == "live":
            delivery = model.get("live", {}).get("assist_level", {}).get("value") or "minimal"
        notif = model.get("notification", {}).get("mode", {})
        if isinstance(notif, dict) and notif.get("value") == "silent":
            delivery = "silent"

        # never authorize high risk from habits
        decision_hint = model.get("decision", {}).get("frequent_choice")
        prediction = None
        if decision_hint:
            prediction = {
                "estimate": decision_hint.get("value") if isinstance(decision_hint, dict) else decision_hint,
                "epistemic": "prediction",
                "habitIsNotAuthorization": True,
                "neverAutoExecute": True,
            }

        style = {
            "responseLength": response_length,
            "delivery": delivery,
            "normalizedText": normalized if normalized != text else None,
            "intentHint": intent_hint,
            "alias": alias_hit,
            "overrideApplied": override,
            "prediction": prediction,
            "highRiskBlocked": True,
            "neverAutoExecuteSensitive": True,
        }

        # optional personality styling note (JARVIS tone ≠ user model)
        if self._personality is not None and hasattr(self._personality, "ensure_funet_profile"):
            try:
                self._personality.ensure_funet_profile(user_id)
            except Exception:  # noqa: BLE001
                pass

        return _ok(
            message="Adaptation personnalisée (instruction actuelle prioritaire).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "adapt",
                "style": style,
                "userModelSummary": {
                    "communication": model.get("communication"),
                    "voice": model.get("voice"),
                    "notification": model.get("notification"),
                },
                "habitIsNotAuthorization": True,
            },
        )

    def explain(
        self,
        *,
        user_id: str,
        key: str | None = None,
        text: str = "",
        suggestion: str | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        trait_key = key or "communication.response_length"
        if "pourquoi" in (text or "").lower() or "why" in (text or "").lower():
            # find most relevant trait
            for cand in (
                "communication.response_length",
                "notification.mode",
                "voice.response_mode",
                "decision.frequent_choice",
            ):
                if self._effective_trait(user_id, cand):
                    trait_key = cand
                    break
        trait = self._effective_trait(user_id, trait_key)
        if not trait:
            msg = "Je n'ai pas encore de préférence stable pour expliquer cette suggestion."
        else:
            msg = (
                f"Parce que tu choisis souvent « {trait.get('value')} » "
                f"dans ce contexte (confiance {trait.get('confidence')}, "
                f"{trait.get('evidence_count')} observations)."
            )
            if suggestion:
                msg = f"{msg} Suggestion : {suggestion}."
        return _ok(
            message=msg,
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "explain",
                "traitKey": trait_key,
                "trait": trait,
                "explanation": msg,
            },
        )

    def alias_set(
        self,
        *,
        user_id: str,
        alias: str = "",
        means: str = "",
        consent_store: bool = True,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        a = _norm(alias)
        m = (means or "").strip()
        if not a or not m:
            return _ok(
                message="Alias incomplet.",
                success=False,
                payload={"mode": "alias_set"},
                latency_ms=int((_now() - t0) * 1000),
            )
        entry = _trait_entry(
            value=m,
            confidence=0.99,
            evidence_count=_MIN_EVIDENCE_STABLE,
            source="explicit",
            category="vocabulary",
            last_confirmed=_now(),
        )
        if consent_store:
            self._set_pref(user_id, f"{_ALIAS}{a}", entry)
        else:
            self._session[user_id][f"alias.{a}"] = entry
        return _ok(
            message=f"Alias enregistré : « {a} » → « {m} ».",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "alias_set", "alias": a, "means": m, "trait": entry},
        )

    def alias_resolve(
        self, *, user_id: str, text: str = "", alias: str = "", **_: Any
    ) -> dict[str, Any]:
        t0 = _now()
        hit = self._resolve_alias_in_text(user_id, text or alias)
        return _ok(
            message="Alias résolu." if hit else "Aucun alias.",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "alias_resolve", "match": hit},
        )

    def edit(
        self,
        *,
        user_id: str,
        key: str,
        value: Any,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return self.explicit(
            user_id=user_id,
            key=key,
            value=value,
            consent_store=True,
            temporary=False,
            **kwargs,
        )

    def delete(self, *, user_id: str, key: str, **_: Any) -> dict[str, Any]:
        t0 = _now()
        full = key if key.startswith(_PREFIX) else f"{_TRAIT}{key}"
        removed = False
        if self._memory is not None and hasattr(self._memory, "delete_preference"):
            try:
                removed = bool(self._memory.delete_preference(user_id, full))
                # also try bare trait key form
                if not removed and not key.startswith(_PREFIX):
                    removed = bool(
                        self._memory.delete_preference(user_id, f"{_TRAIT}{key}")
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("delete pref: %s", exc)
        self._session[user_id].pop(key, None)
        self._session[user_id].pop(key.replace(_TRAIT, ""), None)
        return _ok(
            message="Préférence apprise supprimée." if removed else "Préférence retirée (session/locale).",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "delete", "key": key, "removed": removed},
        )

    def reset(
        self,
        *,
        user_id: str,
        keep_memories: bool = True,
        **_: Any,
    ) -> dict[str, Any]:
        t0 = _now()
        removed = 0
        prefs = self._all_prefs(user_id)
        for k in list(prefs.keys()):
            if k.startswith(_PREFIX) and (
                k.startswith(_TRAIT) or k.startswith(_ALIAS) or k == _LEARN_ENABLED
            ):
                # keep learning.enabled? reset clears traits/aliases but can keep toggle
                if k == _LEARN_ENABLED:
                    continue
                if self._memory is not None and hasattr(self._memory, "delete_preference"):
                    try:
                        if self._memory.delete_preference(user_id, k):
                            removed += 1
                    except Exception:  # noqa: BLE001
                        pass
        self._session.pop(user_id, None)
        self._history.pop(user_id, None)
        return _ok(
            message=(
                f"Préférences apprises réinitialisées ({removed}). "
                "Souvenirs Memory non effacés."
                if keep_memories
                else f"Reset User Model ({removed})."
            ),
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "reset",
                "removed": removed,
                "memoriesPreserved": keep_memories,
                "notSecondMemoryWipe": True,
            },
        )

    def prefs_get(self, *, user_id: str, **_: Any) -> dict[str, Any]:
        return _ok(
            message="Contrôle User Model.",
            payload={
                "mode": "prefs_get",
                "prefs": {
                    "learningEnabled": self._learning_enabled(user_id),
                    "visibleTraits": list(self._list_traits(user_id).keys())[:40],
                },
            },
        )

    def prefs_set(
        self,
        *,
        user_id: str,
        prefs: dict[str, Any] | None = None,
        **_: Any,
    ) -> dict[str, Any]:
        prefs = dict(prefs or {})
        if "learningEnabled" in prefs:
            self._set_pref(
                user_id, _LEARN_ENABLED, _as_bool(prefs["learningEnabled"], True)
            )
        return self.prefs_get(user_id=user_id)

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        text = str(kwargs.get("text") or "")
        low = text.lower()
        uid = str(kwargs.get("user_id") or "system")
        if any(x in low for x in ("pourquoi", "why")):
            return self.explain(user_id=uid, text=text)
        if any(x in low for x in ("reset", "réinitialise", "reinitialise")):
            return self.reset(user_id=uid)
        if "quand je dis" in low or "when i say" in low:
            return self.explicit(user_id=uid, text=text, consent_store=True)
        if any(x in low for x in ("non,", "je préfère", "je prefere", "ne veux plus")):
            return self.correct(user_id=uid, text=text)
        if text:
            return self.adapt(**kwargs)
        return self.snapshot(**kwargs)

    # ── model build ─────────────────────────────────────────────

    def _build_model(
        self,
        user_id: str,
        funet_state: dict[str, Any] | None,
        context: dict[str, Any] | None,
        scope: str,
    ) -> dict[str, Any]:
        self._expire_session(user_id)
        traits = self._list_traits(user_id)
        # filter by requested scope
        if scope.lower() == "public":
            traits = {k: v for k, v in traits.items() if v.get("scope") == "public"}
        elif scope.lower() == "session_shared":
            traits = {
                k: v
                for k, v in traits.items()
                if v.get("scope") in {"session", "session_shared", "public", "shared"}
            }
        # default private — full for owner only (already isolated by user_id)

        def g(path: str) -> Any:
            return traits.get(path)

        # compose read-only hints from other engines (no copy of full memory)
        proactive_mode = None
        if self._proactive is not None:
            try:
                pr = self._proactive.prefs_get(user_id=user_id)
                proactive_mode = (pr.get("payload") or {}).get("prefs")
            except Exception:  # noqa: BLE001
                pass

        languages: list[str] = []
        prefs = self._all_prefs(user_id)
        for k, v in prefs.items():
            if k.startswith("multilingual") or k.endswith(".language"):
                languages.append(str(v))

        model = {
            "userId": user_id,
            "communication": {
                "response_length": g("communication.response_length"),
                "detail_level": g("communication.detail_level"),
                "vocabulary_notes": g("communication.vocabulary"),
            },
            "interaction": {
                "patterns": g("interaction.pattern"),
            },
            "preferences": {
                k.replace("preferences.", ""): v
                for k, v in traits.items()
                if k.startswith("preferences.")
            },
            "voice": {
                "response_mode": g("voice.response_mode"),
                "phrases": g("voice.phrases"),
            },
            "ui": {"density": g("ui.density")},
            "notification": {
                "mode": g("notification.mode")
                or (
                    {"value": proactive_mode.get("mode"), "source": "proactive"}
                    if isinstance(proactive_mode, dict) and proactive_mode.get("mode")
                    else None
                ),
            },
            "content": {"prefs": g("content.preference")},
            "workflow": {"patterns": g("workflow.pattern")},
            "decision": {
                "frequent_choice": g("decision.frequent_choice"),
                "habitIsNotAuthorization": True,
            },
            "creator": {"patterns": g("creator.pattern")},
            "social": {"patterns": g("social.pattern")},
            "fusion": {"assist_level": g("fusion.assist_level")},
            "live": {"assist_level": g("live.assist_level")},
            "accessibility": {"prefs": g("accessibility.preference")},
            "language": {
                "codes": languages[:5],
                "code_switching": g("language.code_switching"),
            },
            "aliases": self._list_aliases(user_id),
            "confidence": {
                k: v.get("confidence")
                for k, v in list(traits.items())[:20]
                if isinstance(v, dict)
            },
            "privacy_scope": "private",
            "timestamp": _now(),
            "source": "composed",
            "habitIsNotAuthorization": True,
            "neverAutoExecuteSensitive": True,
            "highRiskActionsBlocked": list(_HIGH_RISK)[:8],
            "sessionTraits": [
                k
                for k, v in self._session.get(user_id, {}).items()
                if isinstance(v, dict) and v.get("temporary")
            ],
        }
        # contextual merge
        screen = (funet_state or {}).get("screen")
        if screen == "fusion" and not model["fusion"]["assist_level"]:
            model["fusion"]["assist_level"] = {
                "value": "silent_ui",
                "confidence": 0.4,
                "source": "default_contextual",
                "contextual": True,
            }
        if screen == "live" and not model["live"]["assist_level"]:
            model["live"]["assist_level"] = {
                "value": "minimal",
                "confidence": 0.4,
                "source": "default_contextual",
                "contextual": True,
            }
        return model

    # ── storage helpers ─────────────────────────────────────────

    def _list_traits(self, user_id: str) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for k, v in self._all_prefs(user_id).items():
            if k.startswith(_TRAIT) and isinstance(v, dict):
                short = k[len(_TRAIT) :]
                if self._expired(v):
                    continue
                out[short] = v
        # session overlays win for temporary / provisional
        for k, v in self._session.get(user_id, {}).items():
            if k.startswith("_") or not isinstance(v, dict):
                continue
            if self._expired(v):
                continue
            short = k[len(_TRAIT) :] if k.startswith(_TRAIT) else k
            out[short] = v
        return out

    def _list_aliases(self, user_id: str) -> dict[str, Any]:
        out = {}
        for k, v in self._all_prefs(user_id).items():
            if k.startswith(_ALIAS):
                out[k[len(_ALIAS) :]] = v.get("value") if isinstance(v, dict) else v
        for k, v in self._session.get(user_id, {}).items():
            if k.startswith("alias.") and isinstance(v, dict):
                out[k[6:]] = v.get("value")
        return out

    def _resolve_alias_in_text(self, user_id: str, text: str) -> dict[str, Any] | None:
        if not text:
            return None
        aliases = self._list_aliases(user_id)
        low = _norm(text)
        for a, means in aliases.items():
            if a and a in low:
                return {"alias": a, "means": means}
        return None

    def _effective_trait(self, user_id: str, key: str) -> dict[str, Any] | None:
        self._expire_session(user_id)
        sess = self._session.get(user_id, {}).get(key)
        if isinstance(sess, dict) and not self._expired(sess):
            return sess
        return self._read_trait(user_id, key)

    def _read_trait(self, user_id: str, key: str) -> dict[str, Any] | None:
        raw = self._get_pref(user_id, f"{_TRAIT}{key}")
        if isinstance(raw, dict) and not self._expired(raw):
            return raw
        return None

    def _write_trait(self, user_id: str, key: str, entry: dict[str, Any]) -> None:
        self._set_pref(user_id, f"{_TRAIT}{key}", entry)

    def _expired(self, entry: dict[str, Any]) -> bool:
        exp = entry.get("expires_at")
        if exp is None:
            return False
        try:
            return float(exp) < _now()
        except (TypeError, ValueError):
            return False

    def _expire_session(self, user_id: str) -> None:
        bag = self._session.get(user_id)
        if not bag:
            return
        dead = [k for k, v in bag.items() if isinstance(v, dict) and self._expired(v)]
        for k in dead:
            bag.pop(k, None)
        exp = bag.get("_session_expires")
        if exp is not None:
            try:
                if float(exp) < _now():
                    # drop temporary traits
                    for k in list(bag.keys()):
                        v = bag.get(k)
                        if isinstance(v, dict) and v.get("temporary"):
                            bag.pop(k, None)
                    bag.pop("_session_expires", None)
            except (TypeError, ValueError):
                pass

    def _infer_trait_key(
        self, signal: str, value: Any, text: str, category: str
    ) -> tuple[str | None, Any]:
        sig = _norm(signal or text)
        if not sig and value is None:
            return None, None
        if "response_length" in sig or "short" in sig or "concis" in sig:
            return "communication.response_length", value or "short"
        if "detail" in sig:
            return "communication.response_length", value or "detailed"
        if "notification" in sig or "proactive" in sig:
            return "notification.mode", value or sig
        if "voice" in sig:
            return "voice.response_mode", value or "voice"
        if "fusion" in sig:
            return "fusion.assist_level", value or "normal"
        if "live" in sig:
            return "live.assist_level", value or "minimal"
        if "creator" in sig or "publish" in sig:
            # pattern only — never authorization
            return "creator.pattern", value or "frequent_publish_evening"
        if "decision" in sig or "choice" in sig:
            return "decision.frequent_choice", value
        if category and category != "interaction":
            return f"{category}.pattern", value or sig
        if sig:
            return "interaction.pattern", value or sig[:60]
        return None, None

    def _learning_enabled(self, user_id: str) -> bool:
        return _as_bool(self._get_pref(user_id, _LEARN_ENABLED, True), True)

    def _is_sensitive(self, raw: str) -> bool:
        low = _norm(raw)
        return any(s in low for s in _SENSITIVE_KEYS)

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

    def _trim_history(self, user_id: str, item: dict[str, Any]) -> None:
        h = self._history[user_id]
        h.append({**item, "ts": _now()})
        if len(h) > 30:
            del h[:-30]

    def _all_prefs(self, user_id: str) -> dict[str, Any]:
        if self._memory is None:
            return {}
        try:
            return dict(self._memory.get_preferences(user_id) or {})
        except Exception:  # noqa: BLE001
            return {}

    def _get_pref(self, user_id: str, key: str, default: Any = None) -> Any:
        return self._all_prefs(user_id).get(key, default)

    def _set_pref(self, user_id: str, key: str, value: Any) -> None:
        if self._memory is None:
            return
        try:
            self._memory.set_preference(user_id, key, value)
        except Exception as exc:  # noqa: BLE001
            logger.debug("set pref: %s", exc)
