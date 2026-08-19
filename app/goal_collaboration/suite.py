"""Goal & Collaboration Suite orchestrator."""

from __future__ import annotations

import logging
import time
from typing import Any

from app.goal_collaboration.collaboration import CollaborationEngine
from app.goal_collaboration.goal_assistant import GoalAssistant
from app.goal_collaboration.goal_context import GoalContextEngine
from app.goal_collaboration.goal_store import GoalStore
from app.goal_collaboration.plan_runtime import PlanRuntime
from app.goal_collaboration.progress_engine import ProgressEngine
from app.goal_collaboration.reminder_intel import ReminderIntelligence
from app.goal_collaboration.smart_suggestions import SmartSuggestions
from app.goal_collaboration.task_planning import TaskPlanningEngine

logger = logging.getLogger("jarvis.goals")

_PREF_TONE = "goals.assist.tone"
_PREF_QUIET = "goals.reminders.quiet"
_PREF_TITLES = "goals.recent_titles"


class GoalCollaborationSuite:
    def __init__(self, *, memory: Any | None = None) -> None:
        self._memory = memory
        self.store = GoalStore()
        self.context_engine = GoalContextEngine()
        self.planning = TaskPlanningEngine()
        self.progress = ProgressEngine()
        self.reminders = ReminderIntelligence()
        self.collaboration = CollaborationEngine()
        self.smart = SmartSuggestions()
        self.assistant = GoalAssistant()
        self.runtime = PlanRuntime(planning=self.planning)
        self._decision: Any | None = None

    def bind(
        self,
        *,
        memory: Any | None = None,
        correction: Any | None = None,
        orchestrator: Any | None = None,
        decision: Any | None = None,
    ) -> None:
        if memory is not None:
            self._memory = memory
        if decision is not None:
            self._decision = decision
        self.runtime.bind(
            planning=self.planning,
            correction=correction,
            orchestrator=orchestrator,
        )

    def _prefs(self, user_id: str) -> dict[str, Any]:
        if self._memory is None:
            return {}
        try:
            return dict(self._memory.get_preferences(user_id) or {})
        except Exception:
            return {}

    def _steps(self, steps: list[Any]) -> list[dict[str, Any]]:
        out = []
        for s in steps or []:
            if hasattr(s, "model_dump"):
                out.append(s.model_dump())
            elif isinstance(s, dict):
                out.append(s)
        return out

    def _participants(self, parts: list[Any]) -> list[dict[str, Any]]:
        out = []
        for p in parts or []:
            if hasattr(p, "model_dump"):
                out.append(p.model_dump())
            elif isinstance(p, dict):
                out.append(p)
        return out

    def goal_context(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        uid = kwargs["user_id"]
        goals = self.store.list_for(uid)
        active = None
        if kwargs.get("goal_id"):
            active = self.store.get(kwargs["goal_id"])
            if active and not self.store.can_access(uid, active):
                active = None
        elif goals:
            active = goals[0]
        ctx = self.context_engine.build(
            user_id=uid,
            surface=kwargs.get("surface") or "me",
            prefs=self._prefs(uid),
            active_goal=active,
        )
        return self._envelope(
            message="Contexte objectifs prêt.",
            goals=goals,
            goal=active or {},
            latency=int((time.perf_counter() - started) * 1000),
            payload={"mode": "context", "context": ctx},
        )

    def upsert(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        if not kwargs.get("consent_store"):
            return self._envelope(
                message="Stockage refusé : consentStore requis.",
                warnings=["consentStore manquant"],
                latency=0,
                payload={"mode": "upsert", "stored": False},
            )
        try:
            goal = self.store.upsert(
                user_id=kwargs["user_id"],
                goal_id=kwargs.get("goal_id"),
                title=str(kwargs.get("title") or ""),
                description=str(kwargs.get("description") or ""),
                status=str(kwargs.get("status") or "active"),
                priority=str(kwargs.get("priority") or "medium"),
                progress=kwargs.get("progress"),
                steps=self._steps(kwargs.get("steps") or []),
                participants=self._participants(kwargs.get("participants") or []),
                visibility=str(kwargs.get("visibility") or "private"),
            )
        except PermissionError as exc:
            return self._envelope(
                message=str(exc),
                warnings=["permission_denied"],
                latency=0,
                payload={"mode": "upsert", "stored": False},
            )
        return self._envelope(
            message="Objectif enregistré (sous votre contrôle).",
            goal=goal,
            steps=list(goal.get("steps") or []),
            progress_percent=float(goal.get("progress") or 0),
            latency=int((time.perf_counter() - started) * 1000),
            payload={"mode": "upsert", "stored": True},
            ephemeral=False,
        )

    def list_goals(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        goals = self.store.list_for(kwargs["user_id"])
        return self._envelope(
            message=f"{len(goals)} objectif(s) accessible(s).",
            goals=goals,
            latency=int((time.perf_counter() - started) * 1000),
            payload={"mode": "list"},
        )

    def delete_goal(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        gid = kwargs.get("goal_id")
        if not gid:
            return self._envelope(
                message="goalId requis pour suppression.",
                warnings=["missing_goal_id"],
                latency=0,
                payload={"mode": "delete"},
            )
        try:
            ok = self.store.delete(user_id=kwargs["user_id"], goal_id=gid)
        except PermissionError as exc:
            return self._envelope(
                message=str(exc),
                warnings=["permission_denied"],
                latency=0,
                payload={"mode": "delete", "deleted": False},
            )
        return self._envelope(
            message="Objectif supprimé." if ok else "Objectif introuvable.",
            latency=int((time.perf_counter() - started) * 1000),
            payload={"mode": "delete", "deleted": ok},
            ephemeral=False,
        )

    def track_progress(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        uid = kwargs["user_id"]
        gid = kwargs.get("goal_id")
        goal = self.store.get(gid) if gid else None
        if goal is None:
            goals = self.store.list_for(uid)
            goal = goals[0] if goals else None
        if goal is None:
            return self._envelope(
                message="Aucun objectif à suivre.",
                suggestions=["Créer un objectif"],
                latency=0,
                payload={"mode": "progress"},
            )
        if not self.store.can_access(uid, goal):
            return self._envelope(
                message="Accès refusé à cet objectif.",
                warnings=["permission_denied"],
                latency=0,
                payload={"mode": "progress"},
            )
        # Optional progress update
        if kwargs.get("consent_store") and (
            kwargs.get("progress") is not None or kwargs.get("steps")
        ):
            try:
                goal = self.store.upsert(
                    user_id=uid,
                    goal_id=goal["id"],
                    title=goal.get("title") or "",
                    description=goal.get("description") or "",
                    status=str(kwargs.get("status") or goal.get("status") or "active"),
                    priority=goal.get("priority") or "medium",
                    progress=kwargs.get("progress"),
                    steps=self._steps(kwargs.get("steps") or goal.get("steps") or []),
                    participants=list(goal.get("participants") or []),
                    visibility=goal.get("visibility") or "private",
                )
            except PermissionError as exc:
                return self._envelope(
                    message=str(exc),
                    warnings=["permission_denied"],
                    latency=0,
                    payload={"mode": "progress"},
                )
        result = self.progress.track(goal)
        return self._from_module(result, started, mode="progress")

    def plan(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        result = self.planning.plan(
            title=str(kwargs.get("title") or "Objectif"),
            description=str(kwargs.get("description") or ""),
            existing_steps=self._steps(kwargs.get("steps") or []),
            context=dict(kwargs.get("context") or {}),
        )
        out = self._from_module(result, started, mode="plan")
        out["payload"] = {
            **dict(out.get("payload") or {}),
            "goalUnderstanding": result.get("goalUnderstanding"),
            "needsClarification": result.get("needsClarification"),
            "clarification": result.get("clarification"),
        }
        return out

    def understand_goal(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        result = self.planning.understand(
            title=str(kwargs.get("title") or kwargs.get("question") or ""),
            description=str(kwargs.get("description") or ""),
            context=dict(kwargs.get("context") or {}),
        )
        return self._from_module(result, started, mode="understand")

    def validate_plan(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        steps = self._steps(kwargs.get("steps") or [])
        if not steps and kwargs.get("title"):
            planned = self.planning.plan(
                title=str(kwargs.get("title") or ""),
                description=str(kwargs.get("description") or ""),
                context=dict(kwargs.get("context") or {}),
            )
            steps = list(planned.get("steps") or [])
        result = self.planning.validate(
            steps=steps,
            goal_understanding=kwargs.get("goal_understanding"),
        )
        return self._from_module(result, started, mode="validate")

    def start_run(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        title = str(kwargs.get("title") or "Objectif")
        description = str(kwargs.get("description") or "")
        steps = self._steps(kwargs.get("steps") or [])
        if not steps:
            planned = self.planning.plan(
                title=title,
                description=description,
                context=dict(kwargs.get("context") or {}),
            )
            if planned.get("needsClarification") and not kwargs.get("force"):
                out = self._from_module(planned, started, mode="start")
                out["needsUserChoice"] = True
                out["payload"]["blocked"] = True
                return out
            steps = list(planned.get("steps") or [])
        validated = self.planning.validate(steps=steps)
        data = self.runtime.start(
            user_id=kwargs["user_id"],
            goal_id=kwargs.get("goal_id"),
            title=title,
            description=description,
            steps=steps,
            validated=bool(validated.get("valid")),
        )
        data["latencyMs"] = int((time.perf_counter() - started) * 1000)
        return data

    def run_status(self, **kwargs: Any) -> dict[str, Any]:
        return self.runtime.status(
            user_id=kwargs["user_id"], run_id=kwargs.get("run_id")
        )

    def pause_run(self, **kwargs: Any) -> dict[str, Any]:
        return self.runtime.pause(
            user_id=kwargs["user_id"], run_id=kwargs.get("run_id")
        )

    def resume_run(self, **kwargs: Any) -> dict[str, Any]:
        return self.runtime.resume(
            user_id=kwargs["user_id"], run_id=kwargs.get("run_id")
        )

    def interrupt_run(self, **kwargs: Any) -> dict[str, Any]:
        return self.runtime.interrupt(
            user_id=kwargs["user_id"], run_id=kwargs.get("run_id")
        )

    def advance_run(self, **kwargs: Any) -> dict[str, Any]:
        return self.runtime.advance(
            user_id=kwargs["user_id"],
            run_id=kwargs.get("run_id"),
            confirm=bool(kwargs.get("confirm")),
            force_fail=bool(kwargs.get("force_fail")),
            host_result=kwargs.get("host_result"),
        )

    def recover_run(self, **kwargs: Any) -> dict[str, Any]:
        return self.runtime.recover_or_replan(
            user_id=kwargs["user_id"],
            run_id=kwargs.get("run_id"),
            confirm_replan=bool(kwargs.get("confirm_replan")),
        )

    def conflicts(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        goals = self.store.list_for(kwargs["user_id"])
        result = self.planning.detect_conflicts(goals)
        # Optional Decision Assistant for options
        if result.get("conflicts") and self._decision is not None:
            try:
                rec = self._decision.assist(
                    user_id=kwargs["user_id"],
                    text="Quel choix est préférable pour résoudre le conflit d'objectifs ?",
                    context=dict(kwargs.get("context") or {}),
                )
                result["decisionOptions"] = rec.get("options") or []
                result["message"] = (
                    f"{result['message']} "
                    f"{rec.get('message') or 'Choisissez une option.'}"
                )
            except Exception:
                logger.exception("decision assist on conflict failed")
        return self._from_module(result, started, mode="conflicts")

    def remind(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        goals = self.store.list_for(kwargs["user_id"])
        result = self.reminders.suggest(goals=goals, prefs=self._prefs(kwargs["user_id"]))
        return self._from_module(result, started, mode="remind")

    def collaborate(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        uid = kwargs["user_id"]
        goal = self.store.get(kwargs["goal_id"]) if kwargs.get("goal_id") else None
        if goal and not self.store.can_access(uid, goal):
            return self._envelope(
                message="Accès refusé.",
                warnings=["permission_denied"],
                latency=0,
                payload={"mode": "collaborate"},
            )
        result = self.collaboration.match(
            goal=goal,
            participants=self._participants(kwargs.get("participants") or []),
            user_id=uid,
        )
        return self._from_module(result, started, mode="collaborate")

    def suggest(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        goals = self.store.list_for(kwargs["user_id"])
        result = self.smart.suggest(goals=goals, prefs=self._prefs(kwargs["user_id"]))
        return self._from_module(result, started, mode="suggest")

    def assist(self, **kwargs: Any) -> dict[str, Any]:
        started = time.perf_counter()
        uid = kwargs["user_id"]
        q = str(kwargs.get("question") or kwargs.get("title") or "").lower()
        # Runtime NL shortcuts
        if any(w in q for w in ("arrête", "arrete", "stop", "annule le plan")):
            return self.interrupt_run(user_id=uid, run_id=kwargs.get("run_id"))
        if any(w in q for w in ("pause", "mets ça en pause", "mets ca en pause")):
            return self.pause_run(user_id=uid, run_id=kwargs.get("run_id"))
        if any(w in q for w in ("reprends", "reprendre", "continue")):
            st = self.runtime.status(user_id=uid, run_id=kwargs.get("run_id"))
            if (st.get("payload") or {}).get("state") == "paused":
                return self.resume_run(user_id=uid, run_id=kwargs.get("run_id"))
        if any(w in q for w in ("où en es", "ou en es", "avancement", "où en est")):
            return self.run_status(user_id=uid, run_id=kwargs.get("run_id"))

        goals = self.store.list_for(uid)
        active = self.store.get(kwargs["goal_id"]) if kwargs.get("goal_id") else (
            goals[0] if goals else None
        )
        if active and not self.store.can_access(uid, active):
            active = None
        result = self.assistant.answer(
            question=str(kwargs.get("question") or ""),
            goals=goals,
            prefs=self._prefs(uid),
            active=active,
        )
        return self._from_module(result, started, mode="assist")

    def record_feedback(
        self,
        *,
        user_id: str,
        kind: str,
        accepted: bool,
        suggestion: str | None = None,
        goal_id: str | None = None,
        consent_personalize: bool = False,
    ) -> dict[str, Any]:
        if accepted and consent_personalize and self._memory is not None:
            try:
                self._memory.set_preference(user_id, _PREF_TONE, "utile")
                if kind == "reminder":
                    self._memory.set_preference(user_id, _PREF_QUIET, False)
                if suggestion:
                    prefs = self._prefs(user_id)
                    titles = list(prefs.get(_PREF_TITLES) or [])
                    titles.append(suggestion[:80])
                    self._memory.set_preference(user_id, _PREF_TITLES, titles[-8:])
            except Exception:
                logger.exception("goals feedback failed")
        return self._envelope(
            message="Préférence enregistrée."
            if accepted and consent_personalize
            else "Suggestion ignorée.",
            latency=0,
            payload={"accepted": accepted, "kind": kind, "goalId": goal_id},
        )

    def _from_module(
        self, result: dict[str, Any], started: float, *, mode: str
    ) -> dict[str, Any]:
        payload = {"mode": mode, "autoApplied": False}
        for key in (
            "goalUnderstanding",
            "needsClarification",
            "clarification",
            "valid",
            "issues",
            "conflicts",
            "decisionOptions",
            "significantChange",
            "runId",
            "needsUserChoice",
        ):
            if key in result:
                payload[key] = result[key]
        if isinstance(result.get("payload"), dict):
            payload.update(result["payload"])
        return self._envelope(
            message=str(result.get("message") or ""),
            goal=dict(result.get("goal") or {}),
            goals=list(result.get("goals") or []),
            steps=list(result.get("steps") or []),
            suggestions=list(result.get("suggestions") or []),
            reminders=list(result.get("reminders") or []),
            warnings=list(result.get("warnings") or []),
            explain=list(result.get("explain") or []),
            progress_percent=result.get("progressPercent"),
            latency=int((time.perf_counter() - started) * 1000),
            payload=payload,
        )

    def _envelope(
        self,
        *,
        message: str,
        goal: dict[str, Any] | None = None,
        goals: list[dict[str, Any]] | None = None,
        steps: list[dict[str, Any]] | None = None,
        suggestions: list[str] | None = None,
        reminders: list[str] | None = None,
        warnings: list[str] | None = None,
        explain: list[str] | None = None,
        progress_percent: float | None = None,
        latency: int = 0,
        payload: dict[str, Any] | None = None,
        ephemeral: bool = True,
    ) -> dict[str, Any]:
        return {
            "success": True,
            "message": message,
            "goal": goal or {},
            "goals": goals or [],
            "steps": steps or [],
            "suggestions": suggestions or [],
            "reminders": reminders or [],
            "warnings": warnings or [],
            "explain": explain or [],
            "progressPercent": progress_percent,
            "autoApplied": False,
            "ephemeral": ephemeral,
            "latencyMs": latency,
            "payload": payload or {},
        }
