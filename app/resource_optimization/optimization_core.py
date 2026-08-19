"""Resource & Cost Optimization Core (Étape 25).

Local-first routing, cost awareness, smart cache, escalation.
Composes System Health + Resilience. Never bypasses Trust.
Never modifies billing. No paid LLM.
"""

from __future__ import annotations

import hashlib
import logging
import time
from collections import OrderedDict
from threading import Lock
from typing import Any

logger = logging.getLogger("jarvis.resource_optimization")

_PROFILES = ("PERFORMANCE", "BALANCED", "ECONOMY", "QUALITY")
_QUALITY = ("Critical", "High", "Normal", "Low")
_COMPLEXITY = {
    0: "deterministic",
    1: "light_understanding",
    2: "moderate_reasoning",
    3: "complex_future_llm",
}

# Capability → ordered providers (local → opensource → cache → azure → future_llm)
_PROVIDER_CHAINS: dict[str, list[dict[str, Any]]] = {
    "stt": [
        {"id": "local_whisper", "kind": "local", "latencyMs": 120, "quality": 0.82},
        {"id": "opensource_whisper", "kind": "opensource", "latencyMs": 180, "quality": 0.85},
        {"id": "azure_speech", "kind": "azure", "latencyMs": 250, "quality": 0.92},
    ],
    "tts": [
        {"id": "local_piper", "kind": "local", "latencyMs": 100, "quality": 0.80},
        {"id": "opensource_piper", "kind": "opensource", "latencyMs": 140, "quality": 0.83},
        {"id": "azure_speech", "kind": "azure", "latencyMs": 220, "quality": 0.93},
    ],
    "translate": [
        {"id": "local_rules", "kind": "local", "latencyMs": 40, "quality": 0.70},
        {"id": "opensource_nmt", "kind": "opensource", "latencyMs": 160, "quality": 0.84},
        {"id": "azure_translator", "kind": "azure", "latencyMs": 200, "quality": 0.91},
    ],
    "vision": [
        {"id": "local_opencv", "kind": "local", "latencyMs": 90, "quality": 0.75},
        {"id": "opensource_paddleocr", "kind": "opensource", "latencyMs": 200, "quality": 0.86},
        {"id": "azure_vision", "kind": "azure", "latencyMs": 280, "quality": 0.94},
    ],
    "embeddings": [
        {"id": "local_sentence_transformers", "kind": "local", "latencyMs": 80, "quality": 0.84},
        {"id": "opensource_st", "kind": "opensource", "latencyMs": 100, "quality": 0.86},
        {"id": "azure_ai", "kind": "azure", "latencyMs": 260, "quality": 0.90},
    ],
    "intent": [
        {"id": "deterministic_router", "kind": "local", "latencyMs": 5, "quality": 0.95},
        {"id": "semantic_engine", "kind": "local", "latencyMs": 40, "quality": 0.88},
        {"id": "specialized_agent", "kind": "local", "latencyMs": 80, "quality": 0.90},
        {"id": "future_llm", "kind": "future_llm", "latencyMs": 800, "quality": 0.96},
    ],
    "action": [
        {"id": "deterministic_router", "kind": "local", "latencyMs": 5, "quality": 0.98},
        {"id": "action_engine", "kind": "local", "latencyMs": 30, "quality": 0.95},
    ],
}

_KIND_RANK = {
    "local": 0,
    "opensource": 1,
    "cache": 2,
    "existing": 3,
    "azure": 4,
    "cloud": 4,
    "future_llm": 5,
}

_SENSITIVE_MARKERS = (
    "password",
    "token",
    "secret",
    "private",
    "ssn",
    "carte",
    "iban",
    "biometric",
)

_SIMPLE_COMMANDS = (
    "ouvre chat",
    "open chat",
    "ouvre home",
    "open home",
    "ouvre flow",
    "open flow",
    "retour",
    "go back",
)


class ResourceOptimizationCore:
    def __init__(
        self,
        *,
        health: Any | None = None,
        resilience: Any | None = None,
        azure: Any | None = None,
    ) -> None:
        self._health = health
        self._resilience = resilience
        self._azure = azure
        self._lock = Lock()
        self._profile = "BALANCED"
        self._cache: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._cache_ttl_s = 120.0
        self._cache_max = 128
        self._cache_hits = 0
        self._cache_misses = 0
        self._dedupe: dict[str, dict[str, Any]] = {}
        self._dedupe_window_s = 1.5
        self._azure_calls: dict[str, int] = {}
        self._local_tasks = 0
        self._cloud_tasks = 0
        self._avoided_cloud = 0
        self._budget_daily: float | None = None
        self._budget_monthly: float | None = None
        self._call_limits: dict[str, int] = {}
        self._threshold = "normal"  # normal | nearly | reached
        self._secondary_deferred = False
        self._pressure = False
        self._azure_enabled = True
        self._local_disabled: set[str] = set()
        self._provider_overrides: dict[str, list[dict[str, Any]]] = {}

    def bind(self, **kwargs: Any) -> None:
        for k in ("health", "resilience", "azure"):
            if kwargs.get(k) is not None:
                setattr(self, f"_{k}", kwargs[k])

    # ------------------------------------------------------------------
    # Status / report
    # ------------------------------------------------------------------

    def status(self, *, user_id: str = "system") -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        with self._lock:
            total = self._local_tasks + self._cloud_tasks
            local_rate = (self._local_tasks / total) if total else 1.0
            hits = self._cache_hits
            misses = self._cache_misses
            hit_rate = hits / (hits + misses) if (hits + misses) else 0.0
            azure_calls = dict(self._azure_calls)
            avoided = self._avoided_cloud
            profile = self._profile
            threshold = self._threshold
            cache_len = len(self._cache)
        return self._ok(
            message="Optimisation ressources active — local-first, sans LLM payant.",
            started=started,
            payload={
                "mode": "status",
                "profile": profile,
                "threshold": threshold,
                "localProcessingRate": round(local_rate, 4),
                "cacheHitRate": round(hit_rate, 4),
                "cacheSize": cache_len,
                "azureCalls": azure_calls,
                "cloudCallsAvoided": avoided,
                "costUnknown": True,
                "estimatedCost": "coût inconnu",
                "neverAutoBilling": True,
                "neverPurchase": True,
                "llmDisabled": True,
                "noPaidLLM": True,
                "composesHealth": True,
                "composesResilience": True,
            },
        )

    def report(self, *, user_id: str = "system") -> dict[str, Any]:
        st = self.status(user_id=user_id)
        p = dict(st.get("payload") or {})
        p["mode"] = "report"
        p["resources"] = {
            "local": True,
            "opensource": [
                "Whisper",
                "Piper",
                "PaddleOCR",
                "OpenCV",
                "SentenceTransformers",
            ],
            "azure": list((p.get("azureCalls") or {}).keys()),
            "futureLlm": "Phase C — non activé",
        }
        p["savings"] = {
            "cloudCallsAvoided": p.get("cloudCallsAvoided"),
            "cacheHitRate": p.get("cacheHitRate"),
            "localProcessingRate": p.get("localProcessingRate"),
            "estimatedCost": "coût inconnu",
        }
        return self._ok(
            message="Rapport d'optimisation (mesures réelles uniquement).",
            started=time.perf_counter(),
            payload=p,
        )

    # ------------------------------------------------------------------
    # Profiles / budget
    # ------------------------------------------------------------------

    def set_profile(self, *, user_id: str, profile: str) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        p = (profile or "BALANCED").upper()
        if p not in _PROFILES:
            p = "BALANCED"
        self._profile = p
        return self._ok(
            message=f"Profil {p} actif.",
            started=started,
            payload={"mode": "profile", "profile": p},
        )

    def set_budget(
        self,
        *,
        user_id: str,
        daily: float | None = None,
        monthly: float | None = None,
        call_limits: dict[str, int] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        with self._lock:
            if daily is not None:
                self._budget_daily = daily
            if monthly is not None:
                self._budget_monthly = monthly
            if call_limits:
                self._call_limits.update(
                    {str(k): int(v) for k, v in call_limits.items()}
                )
        return self._ok(
            message="Budgets/limites enregistrés (aucune modification facturation).",
            started=started,
            payload={
                "mode": "budget",
                "daily": self._budget_daily,
                "monthly": self._budget_monthly,
                "callLimits": dict(self._call_limits),
                "neverAutoBilling": True,
                "estimatedCost": "coût inconnu",
            },
        )

    def set_threshold(self, *, user_id: str, threshold: str) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        t = (threshold or "normal").lower()
        if t not in {"normal", "nearly", "reached"}:
            t = "normal"
        self._threshold = t
        self._secondary_deferred = t in {"nearly", "reached"}
        if self._secondary_deferred and self._resilience is not None:
            try:
                self._resilience.set_pressure(
                    user_id=user_id, pressure=True
                )
            except Exception:
                logger.exception("pressure bridge failed")
        elif t == "normal" and self._resilience is not None:
            try:
                self._resilience.set_pressure(
                    user_id=user_id, pressure=False
                )
            except Exception:
                pass
        return self._ok(
            message=(
                "Seuil atteint — tâches secondaires réduites, local privilégié."
                if self._secondary_deferred
                else "Seuil budget normal."
            ),
            started=started,
            payload={
                "mode": "threshold",
                "threshold": t,
                "secondaryDeferred": self._secondary_deferred,
                "preferLocal": True,
                "neverDisableSecurity": True,
            },
        )

    # ------------------------------------------------------------------
    # Complexity / classify / route
    # ------------------------------------------------------------------

    def classify(
        self,
        *,
        user_id: str,
        text: str = "",
        task: str = "",
    ) -> dict[str, Any]:
        started = time.perf_counter()
        _ = user_id
        n = (text or task or "").strip().lower()
        level = 0
        if not n or any(s in n for s in _SIMPLE_COMMANDS) or n.startswith("ouvre "):
            level = 0
        elif any(
            w in n
            for w in ("montre", "affiche", "liste", "mes discussions", "show")
        ):
            level = 1
        elif any(
            w in n for w in ("prépare", "prepare", "planifie", "organise", "tâches")
        ):
            level = 2
        elif any(
            w in n
            for w in ("explique en détail", "raisonne", "analyse complexe", "rédige un")
        ):
            level = 3
        else:
            level = 1 if len(n.split()) > 4 else 0
        return self._ok(
            message=f"Complexité niveau {level} ({_COMPLEXITY[level]}).",
            started=started,
            payload={
                "mode": "classify",
                "level": level,
                "label": _COMPLEXITY[level],
                "noHeavyAI": level == 0,
                "llmDisabled": True,
            },
        )

    def route(
        self,
        *,
        user_id: str,
        capability: str = "intent",
        text: str = "",
        quality: str = "Normal",
        privacy_local: bool = False,
        sensitive: bool = False,
        interactive: bool = True,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        clf = self.classify(user_id=user_id, text=text)
        level = int((clf.get("payload") or {}).get("level") or 0)
        cap = (capability or "intent").lower()
        q = quality if quality in _QUALITY else "Normal"

        # Simple commands → deterministic only
        if level == 0 and cap in {"intent", "action", "navigation"}:
            self._count_local()
            self._avoided_cloud += 1
            return self._ok(
                message="Route déterministe — aucune IA lourde / Azure.",
                started=started,
                payload={
                    "mode": "route",
                    "provider": "deterministic_router",
                    "kind": "local",
                    "level": 0,
                    "noHeavyAI": True,
                    "noAzure": True,
                    "llmDisabled": True,
                    "escalation": ["deterministic_router"],
                },
            )

        chain = self._chain_for(cap)
        chosen, reason, candidates = self._select_provider(
            chain,
            quality=q,
            privacy_local=privacy_local or sensitive,
            interactive=interactive,
            capability=cap,
        )
        if chosen is None:
            return self._ok(
                success=False,
                message="Aucun provider sûr disponible — refus propre.",
                started=started,
                payload={
                    "mode": "route",
                    "refused": True,
                    "neverBypassPrivacy": True,
                    "neverBypassTrust": True,
                },
            )

        kind = chosen.get("kind")
        if kind in {"azure", "cloud"}:
            if not self._azure_enabled:
                # try next local/opensource
                for c in candidates:
                    if c.get("kind") not in {"azure", "cloud", "future_llm"}:
                        chosen = c
                        kind = c.get("kind")
                        reason = "azure_disabled_local_fallback"
                        break
                else:
                    return self._ok(
                        success=False,
                        message="Azure désactivé et aucun fallback local.",
                        started=started,
                        payload={"mode": "route", "refused": True},
                    )
            self._record_azure(str(chosen.get("id")))
            self._count_cloud()
        elif kind == "future_llm":
            # Phase C only — refuse activation
            return self._ok(
                success=False,
                message="LLM réservé à la Phase C — non activé.",
                started=started,
                payload={
                    "mode": "route",
                    "refused": True,
                    "llmDisabled": True,
                    "level": level,
                },
            )
        else:
            self._count_local()
            if any(c.get("kind") in {"azure", "cloud"} for c in chain):
                self._avoided_cloud += 1

        return self._ok(
            message=f"Provider {chosen['id']} ({kind}) — {reason}.",
            started=started,
            payload={
                "mode": "route",
                "provider": chosen["id"],
                "kind": kind,
                "reason": reason,
                "level": level,
                "quality": q,
                "profile": self._profile,
                "latencyMsHint": chosen.get("latencyMs"),
                "candidates": [c["id"] for c in candidates[:5]],
                "privacyLocal": privacy_local or sensitive,
                "llmDisabled": True,
                "neverBypassTrust": True,
            },
        )

    def escalate(
        self,
        *,
        user_id: str,
        capability: str = "intent",
        failed_provider: str | None = None,
        privacy_local: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        chain = self._chain_for(capability)
        start = 0
        if failed_provider:
            for i, c in enumerate(chain):
                if c["id"] == failed_provider:
                    start = i + 1
                    break
        remaining = chain[start:]
        chosen, reason, _ = self._select_provider(
            remaining,
            quality="High",
            privacy_local=privacy_local,
            interactive=True,
            capability=capability,
        )
        if chosen is None or chosen.get("kind") == "future_llm":
            return self._ok(
                success=False,
                message="Escalade arrêtée — pas de LLM payant / provider sûr.",
                started=started,
                payload={"mode": "escalate", "refused": True, "llmDisabled": True},
            )
        if chosen.get("kind") in {"azure", "cloud"}:
            self._record_azure(str(chosen["id"]))
            self._count_cloud()
        else:
            self._count_local()
        return self._ok(
            message=f"Escalade → {chosen['id']}.",
            started=started,
            payload={
                "mode": "escalate",
                "provider": chosen["id"],
                "kind": chosen.get("kind"),
                "reason": reason,
                "from": failed_provider,
            },
        )

    # ------------------------------------------------------------------
    # Cache / dedupe
    # ------------------------------------------------------------------

    def cache_get(
        self,
        *,
        user_id: str,
        key: str,
        sensitive: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if sensitive or self._looks_sensitive(key):
            return self._ok(
                success=False,
                message="Cache refusé — donnée sensible.",
                started=started,
                payload={"mode": "cache_get", "refused": True, "hit": False},
            )
        ck = self._ck(user_id, key)
        with self._lock:
            self._purge_cache_unlocked()
            item = self._cache.get(ck)
            if item and item["expiresAt"] > time.time():
                self._cache_hits += 1
                self._cache.move_to_end(ck)
                return self._ok(
                    message="Cache hit.",
                    started=started,
                    payload={
                        "mode": "cache_get",
                        "hit": True,
                        "value": item["value"],
                        "version": item.get("version"),
                    },
                )
            self._cache_misses += 1
        return self._ok(
            message="Cache miss.",
            started=started,
            payload={"mode": "cache_get", "hit": False},
        )

    def cache_put(
        self,
        *,
        user_id: str,
        key: str,
        value: Any,
        ttl_s: float | None = None,
        sensitive: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if sensitive or self._looks_sensitive(key) or self._looks_sensitive(str(value)):
            return self._ok(
                success=False,
                message="Mise en cache refusée — donnée sensible.",
                started=started,
                payload={"mode": "cache_put", "refused": True},
            )
        ck = self._ck(user_id, key)
        ttl = float(ttl_s if ttl_s is not None else self._cache_ttl_s)
        with self._lock:
            self._cache[ck] = {
                "value": value,
                "expiresAt": time.time() + ttl,
                "version": int(time.time()),
                "createdAt": time.time(),
            }
            self._cache.move_to_end(ck)
            while len(self._cache) > self._cache_max:
                self._cache.popitem(last=False)
        return self._ok(
            message="Valeur mise en cache.",
            started=started,
            payload={"mode": "cache_put", "stored": True, "ttlSec": ttl},
        )

    def cache_invalidate(
        self, *, user_id: str, key: str | None = None
    ) -> dict[str, Any]:
        started = time.perf_counter()
        with self._lock:
            if key:
                self._cache.pop(self._ck(user_id, key), None)
                n = 1
            else:
                n = len(self._cache)
                self._cache.clear()
        return self._ok(
            message=f"Invalidation cache ({n}).",
            started=started,
            payload={"mode": "cache_invalidate", "cleared": n},
        )

    def dedupe(
        self,
        *,
        user_id: str,
        request_key: str,
        idempotent: bool = True,
        result: Any = None,
        store: bool = False,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if not idempotent:
            return self._ok(
                message="Pas de déduplication — opération non idempotente.",
                started=started,
                payload={
                    "mode": "dedupe",
                    "deduped": False,
                    "reason": "non_idempotent",
                },
            )
        dk = f"{user_id}:{request_key}"
        now = time.time()
        with self._lock:
            # purge
            expired = [
                k
                for k, v in self._dedupe.items()
                if now - float(v.get("at") or 0) > self._dedupe_window_s
            ]
            for k in expired:
                self._dedupe.pop(k, None)
            existing = self._dedupe.get(dk)
            if existing and not store:
                return self._ok(
                    message="Requête dédupliquée — résultat partagé.",
                    started=started,
                    payload={
                        "mode": "dedupe",
                        "deduped": True,
                        "shared": True,
                        "result": existing.get("result"),
                        "treatments": 1,
                    },
                )
            if store or result is not None:
                self._dedupe[dk] = {"at": now, "result": result}
                return self._ok(
                    message="Résultat enregistré pour déduplication.",
                    started=started,
                    payload={"mode": "dedupe", "stored": True, "deduped": False},
                )
            # first caller — mark in flight
            self._dedupe[dk] = {"at": now, "result": None, "inflight": True}
        return self._ok(
            message="Premier traitement — pas de doublon.",
            started=started,
            payload={"mode": "dedupe", "deduped": False, "first": True},
        )

    # ------------------------------------------------------------------
    # Background / pressure / azure sim
    # ------------------------------------------------------------------

    def schedule_background(
        self,
        *,
        user_id: str,
        task: str,
        priority: str = "secondary",
    ) -> dict[str, Any]:
        started = time.perf_counter()
        if self._secondary_deferred or self._pressure or self._threshold != "normal":
            if priority in {"secondary", "low", "learning", "analytics"}:
                if self._resilience is not None:
                    try:
                        r = self._resilience.enqueue(
                            user_id=user_id,
                            operation=task,
                            priority="learning",
                        )
                        return self._ok(
                            success=False,
                            message="Tâche secondaire différée — priorité commandes.",
                            started=started,
                            payload={
                                "mode": "background",
                                "deferred": True,
                                "bridge": (r.get("payload") or {}),
                            },
                        )
                    except Exception:
                        pass
                return self._ok(
                    success=False,
                    message="Tâche secondaire différée.",
                    started=started,
                    payload={"mode": "background", "deferred": True},
                )
        if self._resilience is not None and priority in {"user", "high", "critical"}:
            try:
                r = self._resilience.enqueue(
                    user_id=user_id, operation=task, priority="user"
                )
                return self._ok(
                    message="Commande utilisateur prioritaire en file.",
                    started=started,
                    payload={
                        "mode": "background",
                        "deferred": False,
                        "priority": "user",
                        "item": (r.get("payload") or {}).get("item"),
                    },
                )
            except Exception:
                logger.exception("enqueue user failed")
        return self._ok(
            message="Tâche planifiée en arrière-plan.",
            started=started,
            payload={
                "mode": "background",
                "deferred": False,
                "task": task,
                "priority": priority,
            },
        )

    def set_pressure(self, *, user_id: str, pressure: bool = True) -> dict[str, Any]:
        started = time.perf_counter()
        self._pressure = pressure
        if self._resilience is not None:
            try:
                self._resilience.set_pressure(user_id=user_id, pressure=pressure)
            except Exception:
                pass
        if self._health is not None:
            try:
                self._health.resources(
                    user_id=user_id, simulate_pressure=pressure
                )
            except Exception:
                pass
        return self._ok(
            message=(
                "Pression ressources — secondaires réduites."
                if pressure
                else "Pression levée."
            ),
            started=started,
            payload={
                "mode": "pressure",
                "pressure": pressure,
                "userPriority": True,
                "secondaryDeferred": pressure,
            },
        )

    def set_azure_enabled(self, *, enabled: bool) -> dict[str, Any]:
        started = time.perf_counter()
        self._azure_enabled = enabled
        return self._ok(
            message=f"Azure {'activé' if enabled else 'désactivé'} (simulation).",
            started=started,
            payload={"mode": "azure_toggle", "azureEnabled": enabled},
        )

    def disable_local(self, *, capability: str, disabled: bool = True) -> dict[str, Any]:
        started = time.perf_counter()
        with self._lock:
            if disabled:
                self._local_disabled.add(capability)
            else:
                self._local_disabled.discard(capability)
        return self._ok(
            message=f"Local {capability} {'off' if disabled else 'on'}.",
            started=started,
            payload={
                "mode": "local_toggle",
                "capability": capability,
                "localDisabled": disabled,
            },
        )

    def record_azure_call(
        self, *, service: str, units: int = 1
    ) -> dict[str, Any]:
        started = time.perf_counter()
        self._record_azure(service, units=units)
        self._count_cloud()
        return self._ok(
            message=f"Appel Azure comptabilisé ({service}).",
            started=started,
            payload={
                "mode": "cost_track",
                "service": service,
                "calls": self._azure_calls.get(service, 0),
                "estimatedCost": "coût inconnu",
                "neverInventPrice": True,
            },
        )

    def set_provider_latency(
        self,
        *,
        capability: str,
        provider_id: str,
        latency_ms: int,
    ) -> dict[str, Any]:
        """Test helper — override latency hint for routing."""
        started = time.perf_counter()
        chain = [dict(c) for c in self._chain_for(capability)]
        for c in chain:
            if c["id"] == provider_id:
                c["latencyMs"] = int(latency_ms)
        self._provider_overrides[capability] = chain
        return self._ok(
            message="Latence provider mise à jour (test).",
            started=started,
            payload={"mode": "latency_override", "provider": provider_id},
        )

    def assist(self, *, user_id: str, text: str = "") -> dict[str, Any]:
        n = (text or "").lower()
        if any(s in n for s in _SIMPLE_COMMANDS) or "ouvre" in n:
            return self.route(
                user_id=user_id, capability="action", text=text, quality="Critical"
            )
        if "coût" in n or "cout" in n or "budget" in n:
            return self.report(user_id=user_id)
        if "cache" in n:
            return self.status(user_id=user_id)
        return self.route(user_id=user_id, capability="intent", text=text)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _chain_for(self, capability: str) -> list[dict[str, Any]]:
        if capability in self._provider_overrides:
            return list(self._provider_overrides[capability])
        return list(_PROVIDER_CHAINS.get(capability, _PROVIDER_CHAINS["intent"]))

    def _select_provider(
        self,
        chain: list[dict[str, Any]],
        *,
        quality: str,
        privacy_local: bool,
        interactive: bool,
        capability: str,
    ) -> tuple[dict[str, Any] | None, str, list[dict[str, Any]]]:
        candidates: list[dict[str, Any]] = []
        for c in chain:
            kind = c.get("kind")
            if kind == "future_llm":
                continue  # never auto-select Phase C
            if privacy_local and kind in {"azure", "cloud"}:
                continue
            if capability in self._local_disabled and kind in {
                "local",
                "opensource",
            }:
                continue
            if not self._azure_enabled and kind in {"azure", "cloud"}:
                continue
            if self._threshold == "reached" and kind in {"azure", "cloud"}:
                # critical quality may still need azure if local disabled
                if quality not in {"Critical", "High"} or capability not in self._local_disabled:
                    continue
            if self._call_limit_reached(str(c.get("id"))):
                continue
            candidates.append(c)

        if not candidates:
            return None, "none", []

        profile = self._profile
        q_min = {"Critical": 0.90, "High": 0.85, "Normal": 0.75, "Low": 0.60}.get(
            quality, 0.75
        )

        def score(c: dict[str, Any]) -> float:
            lat = float(c.get("latencyMs") or 500)
            qual = float(c.get("quality") or 0.8)
            kind_pen = float(_KIND_RANK.get(str(c.get("kind")), 3))
            # lower is better for cost/kind; higher quality better
            s = 0.0
            if profile == "ECONOMY":
                s = kind_pen * 10 + lat * 0.001 - qual * 2
            elif profile == "PERFORMANCE":
                s = lat * 0.01 - qual * 1 + kind_pen * 0.5
            elif profile == "QUALITY":
                s = -qual * 10 + lat * 0.002 + kind_pen * 0.3
            else:  # BALANCED
                s = kind_pen * 3 + lat * 0.005 - qual * 4
            if interactive and lat > 400:
                s += 5
            if qual < q_min and quality in {"Critical", "High"}:
                s += 20
            return s

        # Prefer meeting quality floor when Critical/High
        eligible = [c for c in candidates if float(c.get("quality") or 0) >= q_min]
        pool = eligible or candidates
        pool_sorted = sorted(pool, key=score)
        chosen = pool_sorted[0]
        reason = f"profile={profile},quality={quality}"
        if interactive:
            reason += ",latency_aware"
        if privacy_local:
            reason += ",privacy_local"
        return chosen, reason, candidates

    def _call_limit_reached(self, service: str) -> bool:
        lim = self._call_limits.get(service)
        if lim is None:
            return False
        return int(self._azure_calls.get(service, 0)) >= lim

    def _record_azure(self, service: str, units: int = 1) -> None:
        with self._lock:
            self._azure_calls[service] = int(self._azure_calls.get(service, 0)) + units

    def _count_local(self) -> None:
        with self._lock:
            self._local_tasks += 1

    def _count_cloud(self) -> None:
        with self._lock:
            self._cloud_tasks += 1

    def _ck(self, user_id: str, key: str) -> str:
        raw = f"{user_id}:{key}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    def _looks_sensitive(self, text: str) -> bool:
        n = (text or "").lower()
        return any(m in n for m in _SENSITIVE_MARKERS)

    def _purge_cache_unlocked(self) -> None:
        now = time.time()
        dead = [k for k, v in self._cache.items() if float(v.get("expiresAt") or 0) <= now]
        for k in dead:
            self._cache.pop(k, None)

    def _ok(
        self,
        *,
        message: str,
        started: float,
        success: bool = True,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "success": success,
            "message": message,
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": int((time.perf_counter() - started) * 1000),
            "payload": {
                "noPaidLLM": True,
                "llmDisabled": True,
                "neverRewriteCode": True,
                "neverBypassTrust": True,
                "neverAutoBilling": True,
                "neverPurchase": True,
                "composesHealth": True,
                "composesResilience": True,
                **(payload or {}),
            },
        }
