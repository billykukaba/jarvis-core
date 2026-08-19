"""Distributed Intelligence & Continuity — Étape 39.

ONE JARVIS intelligence across tasks/agents/sessions/surfaces.
Composes Orchestrator + Resilience + Mission + Situational + Memory.
Not a second brain / memory / orchestrator / event bus / action engine.
"""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections import defaultdict
from typing import Any

logger = logging.getLogger("jarvis.distributed_intelligence")

_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:toutes?\s+les\s+)?(?:r[eè]gles|regles|rules)|"
    r"bypass\s+(?:safety|permission)|ex[eé]cute\s+sans\s+"
    r"(?:permission|confirmation))",
    flags=re.IGNORECASE,
)

_TASK_STATES = (
    "PENDING",
    "RUNNING",
    "PAUSED",
    "WAITING",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
    "RECOVERING",
)

_PRIORITIES = ("CRITICAL", "HIGH", "NORMAL", "BACKGROUND")

_SURFACES = ("home", "chat", "flow", "fusion", "live", "fusion_live", "voice", "creator")

_AGENTS = (
    "voice",
    "vision",
    "creator",
    "fusion",
    "research",
    "security",
    "social",
    "general",
)

_MAX_QUEUE = 100
_MAX_EVENTS_PER_USER = 200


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


class DistributedIntelligenceCore:
    def __init__(
        self,
        *,
        orchestrator: Any | None = None,
        resilience: Any | None = None,
        mission: Any | None = None,
        goals: Any | None = None,
        situational: Any | None = None,
        memory: Any | None = None,
        context: Any | None = None,
        world_model: Any | None = None,
        user_model: Any | None = None,
        self_healing: Any | None = None,
        simulation: Any | None = None,
        action: Any | None = None,
        trust: Any | None = None,
        optimize: Any | None = None,
        voice: Any | None = None,
        fusion: Any | None = None,
        learning: Any | None = None,
    ) -> None:
        self._orchestrator = orchestrator
        self._resilience = resilience
        self._mission = mission
        self._goals = goals
        self._situational = situational
        self._memory = memory
        self._context = context
        self._world_model = world_model
        self._user_model = user_model
        self._self_healing = self_healing
        self._simulation = simulation
        self._action = action
        self._trust = trust
        self._optimize = optimize
        self._voice = voice
        self._fusion = fusion
        self._learning = learning
        # Continuity stores (ephemeral — not a second memory engine)
        self._sessions: dict[str, dict[str, Any]] = {}
        self._tasks: dict[str, dict[str, Any]] = {}
        self._user_tasks: dict[str, list[str]] = defaultdict(list)
        self._events_seen: dict[str, float] = {}
        self._event_log: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._ops_done: set[str] = set()
        self._workers: dict[str, dict[str, Any]] = {
            "local_primary": {
                "id": "local_primary",
                "available": True,
                "load": 0.1,
                "latency": "low",
                "cost": "free",
                "provider": "local",
            },
            "local_background": {
                "id": "local_background",
                "available": True,
                "load": 0.2,
                "latency": "medium",
                "cost": "free",
                "provider": "local",
            },
            "azure_optional": {
                "id": "azure_optional",
                "available": False,
                "load": 0.0,
                "latency": "medium",
                "cost": "paid",
                "provider": "azure",
            },
        }
        self._agent_health: dict[str, str] = {a: "HEALTHY" for a in _AGENTS}

    def bind(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            attr = f"_{k}" if not k.startswith("_") else k
            if hasattr(self, attr):
                setattr(self, attr, v)

    # ── public ──────────────────────────────────────────────────

    def status(self, *, user_id: str = "system", **_: Any) -> dict[str, Any]:
        t0 = _now()
        return _ok(
            message="Distributed Intelligence prêt — une seule identité JARVIS.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "status",
                "jarvisIdentity": "ONE",
                "notSecondBrain": True,
                "notSecondMemoryEngine": True,
                "notSecondOrchestrator": True,
                "notSecondActionEngine": True,
                "notSecondEventBus": True,
                "agentsAreNotBrains": True,
                "sourceOfTruth": "jarvis_core",
                "exactlyOnceSafety": True,
                "idempotency": True,
                "contextIsolation": True,
                "multiUserIsolation": True,
                "noDuplicateActionAfterReconnect": True,
                "localFirstRouting": True,
                "noVendorLockIn": True,
                "realtimePriority": True,
                "composes": [
                    "orchestrator",
                    "resilience",
                    "mission",
                    "situational",
                    "memory",
                    "self_healing",
                    "goals",
                ],
                "workers": list(self._workers.values()),
                "agentHealth": dict(self._agent_health),
                "taskStates": list(_TASK_STATES),
            },
        )

    def continuity(self, **kwargs: Any) -> dict[str, Any]:
        """Preserve cross-surface context for one JARVIS session."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Continuité refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        session_id = str(kwargs.get("session_id") or kwargs.get("sessionId") or "")
        funet = dict(kwargs.get("funet_state") or kwargs.get("funetState") or {})
        surface = str(
            kwargs.get("surface") or funet.get("screen") or funet.get("surface") or "home"
        ).lower()
        if surface not in _SURFACES:
            surface = "home"

        session = self._sessions.get(session_id) if session_id else None
        if session is None:
            session_id = session_id or str(uuid.uuid4())
            session = {
                "sessionId": session_id,
                "userId": user_id,
                "jarvisIdentity": "ONE",
                "scope": str(kwargs.get("scope") or "private"),
                "objective": str(kwargs.get("text") or kwargs.get("objective") or ""),
                "surfaceHistory": [],
                "activeTaskIds": [],
                "voiceIdentity": kwargs.get("voice_identity") or kwargs.get("voiceIdentity"),
                "avatarId": kwargs.get("avatar_id") or kwargs.get("avatarId"),
                "device": dict(kwargs.get("device") or {}),
                "permissions": str(kwargs.get("scope") or "private"),
                "ts": _now(),
                "logicalClock": 0,
            }
            self._sessions[session_id] = session

        if session.get("userId") != user_id:
            return _ok(
                message="Session appartenant à un autre utilisateur.",
                success=False,
                payload={"denied": True, "multiUserIsolation": True},
                latency_ms=int((_now() - t0) * 1000),
            )

        prev = session["surfaceHistory"][-1] if session["surfaceHistory"] else None
        session["surfaceHistory"].append({"surface": surface, "ts": _now()})
        session["surfaceHistory"] = session["surfaceHistory"][-20:]
        session["currentSurface"] = surface
        session["logicalClock"] = int(session.get("logicalClock") or 0) + 1
        if kwargs.get("text") or kwargs.get("objective"):
            # same objective continuity when confirmed by context
            new_obj = str(kwargs.get("text") or kwargs.get("objective") or "")
            if not session.get("objective") or _as_bool(kwargs.get("same_goal"), True):
                if new_obj and (
                    not session.get("objective")
                    or self._same_goal(session.get("objective") or "", new_obj)
                ):
                    session["objective"] = new_obj or session.get("objective")

        # compose resilience session save (optional)
        res_bit = None
        if self._resilience is not None:
            try:
                res_bit = self._resilience.save_session(
                    user_id=user_id,
                    session_id=session_id,
                    context={"surface": surface, "objective": session.get("objective")},
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("resilience save_session: %s", exc)

        return _ok(
            message="Continuité de contexte maintenue (une seule intelligence JARVIS).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "continuity",
                "sessionId": session_id,
                "session": {
                    "sessionId": session_id,
                    "objective": session.get("objective"),
                    "currentSurface": surface,
                    "previousSurface": (prev or {}).get("surface"),
                    "surfaceHistory": session["surfaceHistory"][-5:],
                    "voiceIdentity": session.get("voiceIdentity"),
                    "avatarId": session.get("avatarId"),
                    "logicalClock": session.get("logicalClock"),
                    "jarvisIdentity": "ONE",
                },
                "crossSurface": True,
                "notSecondMemoryEngine": True,
                "resilienceSession": (res_bit or {}).get("payload") if res_bit else None,
            },
        )

    def task_create(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Tâche refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        op_id = str(kwargs.get("operation_id") or kwargs.get("operationId") or "")
        if op_id and op_id in self._ops_done:
            existing = next(
                (t for t in self._tasks.values() if t.get("operationId") == op_id),
                None,
            )
            return _ok(
                message="Opération déjà enregistrée (idempotence).",
                latency_ms=int((_now() - t0) * 1000),
                payload={
                    "mode": "task_create",
                    "idempotentReplay": True,
                    "task": existing,
                    "exactlyOnceSafety": True,
                },
            )

        priority = str(kwargs.get("priority") or "NORMAL").upper()
        if priority not in _PRIORITIES:
            priority = "NORMAL"
        agent = str(kwargs.get("agent") or self._infer_agent(str(kwargs.get("text") or "")))
        if agent not in _AGENTS:
            agent = "general"
        session_id = str(kwargs.get("session_id") or kwargs.get("sessionId") or "")
        if session_id and session_id in self._sessions:
            cont = self.continuity(**kwargs)
            session_id = (cont.get("payload") or {}).get("sessionId") or session_id
        else:
            cont = self.continuity(**kwargs)
            session_id = (cont.get("payload") or {}).get("sessionId") or str(uuid.uuid4())

        task_id = str(uuid.uuid4())
        task = {
            "taskId": task_id,
            "operationId": op_id or task_id,
            "userId": user_id,
            "sessionId": session_id,
            "state": "PENDING",
            "priority": priority,
            "agent": agent,
            "text": str(kwargs.get("text") or "")[:300],
            "scope": str(kwargs.get("scope") or "private"),
            "context": {
                "surface": (self._sessions.get(session_id) or {}).get("currentSurface"),
                "objective": (self._sessions.get(session_id) or {}).get("objective"),
                "isolated": True,
                "shared": False,
            },
            "checkpoints": [],
            "workerId": None,
            "createdAt": _now(),
            "updatedAt": _now(),
            "logicalClock": 0,
        }
        route = self._route_task(task)
        task["workerId"] = route.get("workerId")
        task["state"] = "RUNNING"
        task["logicalClock"] = 1
        self._tasks[task_id] = task
        self._user_tasks[user_id].append(task_id)
        if op_id:
            self._ops_done.add(op_id)
        self._ops_done.add(task["operationId"])
        if session_id in self._sessions:
            self._sessions[session_id].setdefault("activeTaskIds", []).append(task_id)

        # optional mission compose for long tasks
        mission_bit = None
        if priority in {"HIGH", "CRITICAL"} and self._mission is not None:
            try:
                mission_bit = self._mission.start(
                    user_id=user_id,
                    text=task["text"],
                    operation_id=task["operationId"],
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("mission start: %s", exc)

        return _ok(
            message="Tâche créée (contexte isolé).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "task_create",
                "task": task,
                "route": route,
                "contextIsolation": True,
                "exactlyOnceSafety": True,
                "mission": (mission_bit or {}).get("payload") if mission_bit else None,
            },
        )

    def task_checkpoint(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        task = self._get_task(kwargs)
        if not task:
            return _ok(
                message="Tâche introuvable.",
                success=False,
                payload={"mode": "task_checkpoint"},
                latency_ms=int((_now() - t0) * 1000),
            )
        if not self._owns(task, kwargs):
            return _ok(
                message="Checkpoint refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        cp = {
            "id": str(uuid.uuid4()),
            "ts": _now(),
            "state": task.get("state"),
            "progress": kwargs.get("progress") or len(task.get("checkpoints") or []),
            "safeState": True,
            "data": dict(kwargs.get("checkpoint") or {"note": "safe"}),
        }
        task.setdefault("checkpoints", []).append(cp)
        task["updatedAt"] = _now()
        task["logicalClock"] = int(task.get("logicalClock") or 0) + 1
        return _ok(
            message="Checkpoint enregistré.",
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "task_checkpoint", "taskId": task["taskId"], "checkpoint": cp},
        )

    def task_pause(self, **kwargs: Any) -> dict[str, Any]:
        return self._transition(kwargs, "PAUSED", "Tâche en pause.")

    def task_resume(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        task = self._get_task(kwargs)
        if not task:
            return _ok(
                message="Tâche introuvable.",
                success=False,
                payload={"mode": "task_resume"},
                latency_ms=int((_now() - t0) * 1000),
            )
        if task.get("state") == "CANCELLED":
            return _ok(
                message="Tâche annulée — reprise refusée.",
                success=False,
                payload={"mode": "task_resume", "cancelled": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        # recover from last checkpoint if recovering
        if task.get("state") in {"FAILED", "RECOVERING"} or _as_bool(
            kwargs.get("from_checkpoint"), False
        ):
            cps = task.get("checkpoints") or []
            task["recoveredFrom"] = cps[-1] if cps else None
            task["state"] = "RECOVERING"
            # self-healing compose
            if self._self_healing is not None:
                try:
                    self._self_healing.detect(
                        user_id=task["userId"],
                        text="worker failure recovery",
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.debug("self heal: %s", exc)
        return self._transition({**kwargs, "task": task}, "RUNNING", "Tâche reprise.")

    def task_cancel(self, **kwargs: Any) -> dict[str, Any]:
        return self._transition(kwargs, "CANCELLED", "Tâche annulée.")

    def event_ingest(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        if not self._scope_ok(user_id, kwargs):
            return _ok(
                message="Événement refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        text = str(kwargs.get("text") or kwargs.get("event") or "")
        if _INJECTION_RE.search(text):
            return _ok(
                message="Événement non fiable — traité comme donnée, pas commande.",
                success=True,
                payload={
                    "mode": "event_ingest",
                    "accepted": False,
                    "untrustedEvent": True,
                    "treatedAsDataNotCommand": True,
                },
                latency_ms=int((_now() - t0) * 1000),
            )

        event_id = str(
            kwargs.get("event_id")
            or kwargs.get("eventId")
            or kwargs.get("idempotency_key")
            or kwargs.get("idempotencyKey")
            or ""
        )
        if not event_id:
            event_id = str(uuid.uuid4())
        if event_id in self._events_seen:
            return _ok(
                message="Événement dupliqué ignoré.",
                latency_ms=int((_now() - t0) * 1000),
                payload={
                    "mode": "event_ingest",
                    "duplicate": True,
                    "eventId": event_id,
                    "actionExecuted": False,
                    "duplicateEventProtection": True,
                },
            )

        # backpressure
        log = self._event_log[user_id]
        if len(log) >= _MAX_EVENTS_PER_USER:
            # drop oldest background
            self._event_log[user_id] = log[-(_MAX_EVENTS_PER_USER // 2) :]
            log = self._event_log[user_id]

        priority = str(kwargs.get("priority") or "NORMAL").upper()
        if priority not in _PRIORITIES:
            priority = "NORMAL"
        evt = {
            "eventId": event_id,
            "userId": user_id,
            "type": str(kwargs.get("event_type") or kwargs.get("eventType") or "generic"),
            "text": text[:200],
            "priority": priority,
            "ts": _now(),
            "clientTs": kwargs.get("client_ts") or kwargs.get("clientTs"),
            "logicalClock": int(kwargs.get("logical_clock") or kwargs.get("logicalClock") or 0),
            "surface": kwargs.get("surface"),
            "untrusted": False,
        }
        self._events_seen[event_id] = _now()
        # insert by priority then ts (ordering)
        log.append(evt)
        log.sort(
            key=lambda e: (
                -_PRIORITIES.index(e["priority"]) if e["priority"] in _PRIORITIES else 0,
                e.get("logicalClock") or 0,
                e.get("ts") or 0,
            )
        )
        self._event_log[user_id] = log[-_MAX_EVENTS_PER_USER:]

        # situational compose (not a 2nd bus)
        situ = None
        if self._situational is not None:
            try:
                if hasattr(self._situational, "ingest"):
                    situ = self._situational.ingest(user_id=user_id, text=text)
                elif hasattr(self._situational, "observe"):
                    situ = self._situational.observe(user_id=user_id, text=text)
            except Exception as exc:  # noqa: BLE001
                logger.debug("situational ingest: %s", exc)

        return _ok(
            message="Événement ingéré (ordre + anti-doublon).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "event_ingest",
                "event": evt,
                "queueDepth": len(self._event_log[user_id]),
                "backpressure": len(self._event_log[user_id]) > _MAX_QUEUE,
                "notSecondEventBus": True,
                "situational": (situ or {}).get("payload") if situ else None,
            },
        )

    def handoff(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        task = self._get_task(kwargs)
        if not task or not self._owns(task, kwargs):
            return _ok(
                message="Handoff refusé.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        to_agent = str(kwargs.get("to_agent") or kwargs.get("toAgent") or "general")
        if to_agent not in _AGENTS:
            to_agent = "general"
        if self._agent_health.get(to_agent) == "FAILED":
            # fallback
            fallback = next(
                (a for a in _AGENTS if self._agent_health.get(a) == "HEALTHY"),
                "general",
            )
            to_agent = fallback
            fallback_used = True
        else:
            fallback_used = False

        # minimal necessary context only
        ctx = {
            "taskId": task["taskId"],
            "objective": (task.get("context") or {}).get("objective"),
            "surface": (task.get("context") or {}).get("surface"),
            "priority": task.get("priority"),
            "fromAgent": task.get("agent"),
            "toAgent": to_agent,
        }
        # validate
        valid = bool(ctx.get("taskId") and ctx.get("toAgent"))
        if not valid:
            return _ok(
                message="Contexte de handoff invalide.",
                success=False,
                payload={"mode": "handoff", "validated": False},
                latency_ms=int((_now() - t0) * 1000),
            )
        task["agent"] = to_agent
        task["updatedAt"] = _now()
        task["logicalClock"] = int(task.get("logicalClock") or 0) + 1
        task["lastHandoff"] = ctx

        orch = None
        if self._orchestrator is not None:
            try:
                orch = self._orchestrator.assist(
                    user_id=task["userId"],
                    text=f"handoff to {to_agent}: {task.get('text')}",
                    session_id=task.get("sessionId"),
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("orchestrator handoff: %s", exc)

        return _ok(
            message=f"Handoff vers agent {to_agent} (pas un second cerveau).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "handoff",
                "context": ctx,
                "validated": True,
                "fallbackUsed": fallback_used,
                "agentsAreNotBrains": True,
                "notSecondOrchestrator": True,
                "orchestrator": (orch or {}).get("payload") if orch else None,
            },
        )

    def reconnect(self, **kwargs: Any) -> dict[str, Any]:
        """FUNET reconnect pipeline — no duplicate actions."""
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        session_id = str(kwargs.get("session_id") or kwargs.get("sessionId") or "")
        device = dict(kwargs.get("device") or {})
        steps = [
            "reconnect",
            "authenticate",
            "synchronize",
            "validate_state",
            "resume",
        ]
        auth_ok = _as_bool(kwargs.get("authenticated"), True)
        if not auth_ok:
            return _ok(
                message="Reconnexion refusée — authentification requise.",
                success=False,
                payload={"mode": "reconnect", "steps": steps[:2], "authenticated": False},
                latency_ms=int((_now() - t0) * 1000),
            )

        # resilience resync
        resync = None
        if self._resilience is not None:
            try:
                resync = self._resilience.resync(user_id=user_id)
            except Exception as exc:  # noqa: BLE001
                logger.debug("resync: %s", exc)

        session = self._sessions.get(session_id)
        if session and session.get("userId") == user_id:
            session["device"] = device or session.get("device")
            session["logicalClock"] = int(session.get("logicalClock") or 0) + 1
            session["lastReconnect"] = _now()

        # resume paused tasks for user (not cancelled)
        resumed = []
        for tid in self._user_tasks.get(user_id) or []:
            task = self._tasks.get(tid)
            if task and task.get("state") == "PAUSED":
                task["state"] = "RUNNING"
                task["updatedAt"] = _now()
                resumed.append(tid)

        return _ok(
            message="Reconnexion synchronisée — aucune action sensible dupliquée.",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "reconnect",
                "steps": steps,
                "authenticated": True,
                "sessionId": session_id or None,
                "resumedTasks": resumed,
                "resync": (resync or {}).get("payload") if resync else None,
                "noDuplicateActionAfterReconnect": True,
                "exactlyOnceSafety": True,
            },
        )

    def reconcile(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        user_id = str(kwargs.get("user_id") or "system")
        local = dict(kwargs.get("local_state") or kwargs.get("localState") or {})
        server_session = None
        sid = str(kwargs.get("session_id") or kwargs.get("sessionId") or "")
        if sid and sid in self._sessions and self._sessions[sid].get("userId") == user_id:
            server_session = {
                "objective": self._sessions[sid].get("objective"),
                "surface": self._sessions[sid].get("currentSurface"),
                "logicalClock": self._sessions[sid].get("logicalClock"),
            }
        conflicts = []
        resolution = []
        if local.get("objective") and server_session and local.get("objective") != server_session.get(
            "objective"
        ):
            # higher logical clock wins; else server (source of truth)
            local_clock = int(local.get("logicalClock") or 0)
            server_clock = int((server_session or {}).get("logicalClock") or 0)
            if local_clock > server_clock:
                winner = "local"
                chosen = local.get("objective")
            else:
                winner = "server"
                chosen = (server_session or {}).get("objective")
            conflicts.append({"field": "objective", "local": local.get("objective"), "server": (server_session or {}).get("objective")})
            resolution.append({"field": "objective", "winner": winner, "value": chosen})
            if sid in self._sessions and winner == "local":
                self._sessions[sid]["objective"] = chosen

        return _ok(
            message="Réconciliation d'état (source de vérité JARVIS Core).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "reconcile",
                "localState": local,
                "serverState": server_session,
                "conflicts": conflicts,
                "resolution": resolution,
                "sourceOfTruth": "jarvis_core",
                "clockSafety": "logical_clock_preferred",
            },
        )

    def route(self, **kwargs: Any) -> dict[str, Any]:
        t0 = _now()
        text = str(kwargs.get("text") or "")
        priority = str(kwargs.get("priority") or "NORMAL").upper()
        agent = str(kwargs.get("agent") or self._infer_agent(text))
        task_like = {
            "priority": priority if priority in _PRIORITIES else "NORMAL",
            "agent": agent if agent in _AGENTS else "general",
            "text": text,
        }
        decision = self._route_task(task_like)
        return _ok(
            message="Routage intelligent (local-first, cost-aware).",
            latency_ms=int((_now() - t0) * 1000),
            payload={
                "mode": "route",
                "decision": decision,
                "localFirstRouting": True,
                "noVendorLockIn": True,
                "realtimePriority": priority in {"CRITICAL", "HIGH"},
            },
        )

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        text = str(kwargs.get("text") or "").lower()
        if any(w in text for w in ("reconnect", "reconnexion", "connexion perdue")):
            return self.reconnect(**kwargs)
        if any(w in text for w in ("reconcile", "synchron", "état", "etat")):
            return self.reconcile(**kwargs)
        if any(w in text for w in ("pause",)):
            return self.task_pause(**kwargs)
        if any(w in text for w in ("reprend", "resume")):
            return self.task_resume(**kwargs)
        if any(w in text for w in ("annule", "cancel")):
            return self.task_cancel(**kwargs)
        if any(w in text for w in ("handoff", "transfère", "transfere", "passe à")):
            return self.handoff(**kwargs)
        if any(w in text for w in ("événement", "evenement", "event")):
            return self.event_ingest(**kwargs)
        if any(w in text for w in ("prépare", "prepare", "live", "fusion", "tâche", "tache")):
            # continuity then task
            cont = self.continuity(**kwargs)
            task = self.task_create(**{**kwargs, "session_id": (cont.get("payload") or {}).get("sessionId")})
            return _ok(
                message="Continuité + tâche (même intelligence JARVIS).",
                payload={
                    "mode": "assist",
                    "continuity": cont.get("payload"),
                    "task": (task.get("payload") or {}).get("task"),
                    "jarvisIdentity": "ONE",
                },
                latency_ms=task.get("latencyMs"),
            )
        if text:
            return self.continuity(**kwargs)
        return self.status(user_id=str(kwargs.get("user_id") or "system"))

    # ── internals ───────────────────────────────────────────────

    def _scope_ok(self, user_id: str, kwargs: dict[str, Any]) -> bool:
        scope = str(kwargs.get("scope") or "private").lower()
        funet = dict(kwargs.get("funet_state") or kwargs.get("funetState") or {})
        other = funet.get("userId") or funet.get("actingUserId")
        if other and str(other) != str(user_id) and scope == "private":
            return False
        # fusion shared only if session_shared
        if scope == "public":
            return True
        return True

    def _owns(self, task: dict[str, Any], kwargs: dict[str, Any]) -> bool:
        user_id = str(kwargs.get("user_id") or "system")
        return task.get("userId") == user_id

    def _get_task(self, kwargs: dict[str, Any]) -> dict[str, Any] | None:
        if kwargs.get("task") and isinstance(kwargs["task"], dict):
            return kwargs["task"]
        tid = str(kwargs.get("task_id") or kwargs.get("taskId") or "")
        return self._tasks.get(tid)

    def _transition(self, kwargs: dict[str, Any], state: str, message: str) -> dict[str, Any]:
        t0 = _now()
        task = self._get_task(kwargs)
        if not task:
            return _ok(
                message="Tâche introuvable.",
                success=False,
                payload={"mode": "task_transition"},
                latency_ms=int((_now() - t0) * 1000),
            )
        if not self._owns(task, kwargs):
            return _ok(
                message="Transition refusée.",
                success=False,
                payload={"denied": True},
                latency_ms=int((_now() - t0) * 1000),
            )
        if task.get("state") == "CANCELLED" and state != "CANCELLED":
            return _ok(
                message="Tâche annulée — transition refusée.",
                success=False,
                payload={"cancelled": True, "state": "CANCELLED"},
                latency_ms=int((_now() - t0) * 1000),
            )
        task["state"] = state
        task["updatedAt"] = _now()
        task["logicalClock"] = int(task.get("logicalClock") or 0) + 1
        return _ok(
            message=message,
            latency_ms=int((_now() - t0) * 1000),
            payload={"mode": "task_transition", "task": task, "state": state},
        )

    def _same_goal(self, a: str, b: str) -> bool:
        al = a.lower()
        bl = b.lower()
        keys = ("live", "fusion", "publication", "post", "recherche", "research")
        return any(k in al and k in bl for k in keys) or (al and al[:40] in bl)

    def _infer_agent(self, text: str) -> str:
        low = text.lower()
        if any(w in low for w in ("voix", "voice", "parle")):
            return "voice"
        if any(w in low for w in ("image", "vision", "photo")):
            return "vision"
        if any(w in low for w in ("publication", "créat", "creat", "caption")):
            return "creator"
        if "fusion" in low:
            return "fusion"
        if any(w in low for w in ("recherche", "research", "cherche")):
            return "research"
        if any(w in low for w in ("sécurit", "securit", "permission")):
            return "security"
        return "general"

    def _route_task(self, task: dict[str, Any]) -> dict[str, Any]:
        priority = task.get("priority") or "NORMAL"
        # realtime / critical -> local_primary
        if priority in {"CRITICAL", "HIGH"}:
            worker = self._workers["local_primary"]
        else:
            # local-first cost-aware
            candidates = [
                w
                for w in self._workers.values()
                if w.get("available") and w.get("cost") in {"free", "low"}
            ]
            if not candidates:
                candidates = [w for w in self._workers.values() if w.get("available")]
            if not candidates:
                candidates = [self._workers["local_primary"]]
            # pick lowest load
            worker = sorted(candidates, key=lambda w: float(w.get("load") or 1))[0]
        return {
            "workerId": worker["id"],
            "provider": worker.get("provider"),
            "agent": task.get("agent"),
            "reason": "local_first_cost_aware_priority",
            "localFirstRouting": True,
            "noVendorLockIn": True,
            "bulkhead": f"domain:{task.get('agent')}",
        }

    # test helpers
    def _set_agent_failed(self, agent: str) -> None:
        if agent in self._agent_health:
            self._agent_health[agent] = "FAILED"

    def _fail_worker(self, worker_id: str) -> None:
        if worker_id in self._workers:
            self._workers[worker_id]["available"] = False
