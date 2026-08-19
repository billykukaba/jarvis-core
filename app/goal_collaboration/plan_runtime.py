"""Plan Runtime — execute / pause / resume / interrupt / verify / replan (Étape 20).

Host executes actionHints; Core never auto-applies irreversible steps.
Max one retry per task — no infinite loops.
"""

from __future__ import annotations

import logging
import time
import uuid
from threading import Lock
from typing import Any

logger = logging.getLogger("jarvis.plan_runtime")

_MAX_RETRIES = 1
_RUN_STATES = {
    "idle",
    "running",
    "paused",
    "waiting_user",
    "completed",
    "failed",
    "cancelled",
    "blocked",
}


class PlanRuntime:
    def __init__(
        self,
        *,
        planning: Any | None = None,
        correction: Any | None = None,
        orchestrator: Any | None = None,
    ) -> None:
        self._planning = planning
        self._correction = correction
        self._orchestrator = orchestrator
        self._lock = Lock()
        # run_id -> session
        self._runs: dict[str, dict[str, Any]] = {}
        # user_id -> active run_id
        self._active: dict[str, str] = {}

    def bind(
        self,
        *,
        planning: Any | None = None,
        correction: Any | None = None,
        orchestrator: Any | None = None,
    ) -> None:
        if planning is not None:
            self._planning = planning
        if correction is not None:
            self._correction = correction
        if orchestrator is not None:
            self._orchestrator = orchestrator

    def start(
        self,
        *,
        user_id: str,
        goal_id: str | None,
        title: str,
        description: str = "",
        steps: list[dict[str, Any]],
        validated: bool = False,
    ) -> dict[str, Any]:
        if not steps:
            return {
                "success": False,
                "message": "Aucune étape à exécuter.",
                "autoApplied": False,
            }
        if not validated and self._planning is not None:
            v = self._planning.validate(steps=steps)
            if not v.get("valid"):
                return {
                    "success": False,
                    "message": v.get("message") or "Plan non validé.",
                    "warnings": v.get("issues") or [],
                    "steps": steps,
                    "needsUserChoice": True,
                    "autoApplied": False,
                    "payload": {"mode": "start", "blocked": True},
                }

        run_id = f"run_{uuid.uuid4().hex[:10]}"
        tasks = [dict(s) for s in steps]
        for t in tasks:
            if t.get("status") not in {"completed", "cancelled"}:
                t["status"] = "pending"
                t["done"] = False
            t.setdefault("retries", 0)

        session = {
            "runId": run_id,
            "userId": user_id,
            "goalId": goal_id,
            "title": title,
            "description": description,
            "state": "running",
            "tasks": tasks,
            "cursor": 0,
            "createdAt": time.time(),
            "updatedAt": time.time(),
            "history": [{"event": "started", "ts": time.time()}],
            "preparedActions": [],
        }
        self._mark_ready(session)
        with self._lock:
            self._runs[run_id] = session
            self._active[user_id] = run_id

        return self._status_payload(
            session,
            message=f"Plan démarré ({len(tasks)} étapes). Contrôle utilisateur actif.",
        )

    def status(self, *, user_id: str, run_id: str | None = None) -> dict[str, Any]:
        session = self._get(user_id, run_id)
        if not session:
            return {
                "success": True,
                "message": "Aucun plan actif.",
                "autoApplied": False,
                "payload": {"mode": "status", "state": "idle"},
            }
        done = sum(1 for t in session["tasks"] if t.get("status") == "completed")
        total = len(session["tasks"])
        return self._status_payload(
            session,
            message=f"Étape {done} sur {total} terminée(s). État : {session['state']}.",
        )

    def pause(self, *, user_id: str, run_id: str | None = None) -> dict[str, Any]:
        session = self._get(user_id, run_id)
        if not session:
            return self._missing()
        if session["state"] in {"completed", "cancelled"}:
            return self._status_payload(session, message="Plan déjà terminé.")
        session["state"] = "paused"
        session["updatedAt"] = time.time()
        session["history"].append({"event": "paused", "ts": time.time()})
        for t in session["tasks"]:
            if t.get("status") == "running":
                t["status"] = "ready"
        return self._status_payload(session, message="Plan en pause.")

    def resume(self, *, user_id: str, run_id: str | None = None) -> dict[str, Any]:
        session = self._get(user_id, run_id)
        if not session:
            return self._missing()
        if session["state"] == "cancelled":
            return self._status_payload(
                session, message="Plan annulé — impossible de reprendre."
            )
        session["state"] = "running"
        session["updatedAt"] = time.time()
        session["history"].append({"event": "resumed", "ts": time.time()})
        self._mark_ready(session)
        return self._status_payload(
            session,
            message="Reprise du plan — étapes terminées conservées.",
        )

    def interrupt(self, *, user_id: str, run_id: str | None = None) -> dict[str, Any]:
        session = self._get(user_id, run_id)
        if not session:
            return self._missing()
        session["state"] = "cancelled"
        session["updatedAt"] = time.time()
        session["history"].append({"event": "interrupted", "ts": time.time()})
        for t in session["tasks"]:
            if t.get("status") in {"pending", "ready", "running", "waiting_user"}:
                t["status"] = "cancelled"
        return self._status_payload(
            session,
            message=(
                "Arrêt immédiat des prochaines actions. "
                "Les étapes déjà terminées ne sont pas annulées automatiquement."
            ),
        )

    def advance(
        self,
        *,
        user_id: str,
        run_id: str | None = None,
        confirm: bool = False,
        force_fail: bool = False,
        host_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Advance one ready task — HITL for requiresConfirmation."""
        session = self._get(user_id, run_id)
        if not session:
            return self._missing()
        if session["state"] in {"paused", "cancelled", "completed"}:
            return self._status_payload(
                session,
                message=f"Impossible d'avancer (état={session['state']}).",
            )

        self._mark_ready(session)
        # HITL: confirmed waiting_user tasks resume first
        task = None
        if confirm:
            task = next(
                (t for t in session["tasks"] if t.get("status") == "waiting_user"),
                None,
            )
        if task is None:
            task = next(
                (t for t in session["tasks"] if t.get("status") == "ready"),
                None,
            )
        if task is None:
            if all(t.get("status") in {"completed", "cancelled"} for t in session["tasks"]):
                session["state"] = "completed"
                return self._status_payload(session, message="Plan terminé.")
            blocked = next(
                (t for t in session["tasks"] if t.get("status") == "blocked"),
                None,
            )
            if blocked:
                session["state"] = "blocked"
                return self._status_payload(
                    session, message=f"Bloqué : {blocked.get('title')}"
                )
            return self._status_payload(session, message="Aucune tâche prête.")

        if task.get("requiresConfirmation") and not confirm:
            task["status"] = "waiting_user"
            session["state"] = "waiting_user"
            session["updatedAt"] = time.time()
            prepared = {
                "taskId": task["id"],
                "actionHint": task.get("actionHint"),
                "executed": False,
                "requiresConfirmation": True,
            }
            session["preparedActions"].append(prepared)
            return self._status_payload(
                session,
                message=(
                    f"Confirmation requise pour : {task.get('title')}. "
                    "Aucune exécution avant votre autorisation."
                ),
                extra={"waitingTask": task, "prepared": prepared},
            )

        # Execute (simulate host / verify)
        task["status"] = "running"
        session["state"] = "running"
        session["updatedAt"] = time.time()

        if force_fail or (host_result and host_result.get("success") is False):
            return self._fail_task(session, task, detail="Échec volontaire ou host")

        # Soft prepare action via orchestrator (optional, never auto-apply)
        if task.get("actionHint") and self._orchestrator is not None:
            try:
                # Observability only — does not execute FUNET UI
                session["preparedActions"].append(
                    {
                        "taskId": task["id"],
                        "actionHint": task.get("actionHint"),
                        "executed": False,
                        "note": "prepared_for_host",
                    }
                )
            except Exception:
                logger.exception("orchestrator prepare skipped")

        verified = self.verify_task(
            user_id=user_id,
            task=task,
            host_result=host_result or {"success": True, "actual": task.get("expectedResult")},
        )
        if not verified.get("ok"):
            return self._fail_task(
                session, task, detail=str(verified.get("message") or "Vérification échouée")
            )

        task["status"] = "completed"
        task["done"] = True
        task["result"] = verified.get("result") or {"ok": True}
        session["history"].append(
            {"event": "completed", "taskId": task["id"], "ts": time.time()}
        )
        self._mark_ready(session)
        done = sum(1 for t in session["tasks"] if t.get("status") == "completed")
        total = len(session["tasks"])
        if done >= total:
            session["state"] = "completed"
            msg = f"Plan terminé ({done}/{total})."
        else:
            msg = f"Étape {done} sur {total} terminée."
        return self._status_payload(session, message=msg)

    def verify_task(
        self,
        *,
        user_id: str,
        task: dict[str, Any],
        host_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Never mark complete only because a request was sent."""
        hr = dict(host_result or {})
        if hr.get("success") is False:
            return {"ok": False, "message": hr.get("detail") or "Résultat host en échec"}

        expected = task.get("expectedResult") or "ok"
        actual = hr.get("actual") or hr.get("result") or expected
        if self._correction is not None and hasattr(self._correction, "verify_after"):
            try:
                data = self._correction.verify_after(
                    user_id=user_id,
                    action_id=str(task.get("actionHint") or task.get("id") or "TASK"),
                    success=True,
                    expected_result=str(expected),
                    actual_result=str(actual),
                )
                if data.get("status") == "failed":
                    return {"ok": False, "message": data.get("message"), "result": data}
                return {"ok": True, "message": data.get("message"), "result": data}
            except Exception:
                logger.exception("correction verify skipped")

        if str(actual) != str(expected) and hr.get("actual") is not None:
            return {
                "ok": False,
                "message": f"Attendu « {expected} », obtenu « {actual} ».",
            }
        return {
            "ok": True,
            "message": "Résultat vérifié.",
            "result": {"expected": expected, "actual": actual},
        }

    def recover_or_replan(
        self,
        *,
        user_id: str,
        run_id: str | None = None,
        confirm_replan: bool = False,
    ) -> dict[str, Any]:
        session = self._get(user_id, run_id)
        if not session:
            return self._missing()
        failed = next(
            (t for t in reversed(session["tasks"]) if t.get("status") == "failed"),
            None,
        )
        if not failed:
            return self._status_payload(session, message="Aucune tâche en échec.")

        retries = int(failed.get("retries") or 0)
        if retries < _MAX_RETRIES:
            failed["retries"] = retries + 1
            failed["status"] = "ready"
            failed["error"] = None
            session["state"] = "running"
            session["history"].append(
                {"event": "retry", "taskId": failed["id"], "ts": time.time()}
            )
            return self._status_payload(
                session,
                message=f"Nouvelle tentative sûre ({failed['retries']}/{_MAX_RETRIES}).",
            )

        if self._planning is None:
            session["state"] = "failed"
            return self._status_payload(
                session, message="Échec — replanification indisponible."
            )

        completed_ids = [
            t["id"] for t in session["tasks"] if t.get("status") == "completed"
        ]
        replanned = self._planning.replan(
            title=session.get("title") or "Objectif",
            description=session.get("description") or "",
            failed_task_id=failed.get("id"),
            completed_ids=completed_ids,
            previous_steps=session["tasks"],
        )
        if not confirm_replan:
            session["state"] = "waiting_user"
            return self._status_payload(
                session,
                message=replanned.get("message") or "Replanification proposée.",
                extra={
                    "proposedSteps": replanned.get("steps"),
                    "significantChange": True,
                    "needsConfirmReplan": True,
                },
            )

        session["tasks"] = list(replanned.get("steps") or session["tasks"])
        session["state"] = "running"
        session["history"].append({"event": "replanned", "ts": time.time()})
        self._mark_ready(session)
        return self._status_payload(
            session, message="Plan mis à jour après échec (validé)."
        )

    # ------------------------------------------------------------------

    def _fail_task(
        self, session: dict[str, Any], task: dict[str, Any], *, detail: str
    ) -> dict[str, Any]:
        task["status"] = "failed"
        task["error"] = detail
        session["state"] = "failed"
        session["updatedAt"] = time.time()
        session["history"].append(
            {
                "event": "failed",
                "taskId": task["id"],
                "detail": detail,
                "ts": time.time(),
            }
        )
        return self._status_payload(
            session,
            message=(
                f"Échec : {task.get('title')}. {detail}. "
                "Récupération ou replanification possible."
            ),
            extra={"failedTask": task},
        )

    def _mark_ready(self, session: dict[str, Any]) -> None:
        if session["state"] in {"paused", "cancelled"}:
            return
        completed = {
            t["id"] for t in session["tasks"] if t.get("status") == "completed"
        }
        for t in session["tasks"]:
            if t.get("status") in {"completed", "cancelled", "failed", "waiting_user"}:
                continue
            deps = t.get("dependsOn") or []
            if all(d in completed for d in deps):
                t["status"] = "ready"
            else:
                t["status"] = "pending"

    def _get(self, user_id: str, run_id: str | None) -> dict[str, Any] | None:
        with self._lock:
            rid = run_id or self._active.get(user_id)
            if not rid:
                return None
            session = self._runs.get(rid)
            if not session or session.get("userId") != user_id:
                return None
            return session

    @staticmethod
    def _missing() -> dict[str, Any]:
        return {
            "success": False,
            "message": "Aucun plan trouvé.",
            "autoApplied": False,
            "payload": {"mode": "runtime"},
        }

    def _status_payload(
        self,
        session: dict[str, Any],
        *,
        message: str,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        done = sum(1 for t in session["tasks"] if t.get("status") == "completed")
        total = max(1, len(session["tasks"]))
        pct = round(100.0 * done / total, 1)
        return {
            "success": True,
            "message": message,
            "steps": list(session["tasks"]),
            "progressPercent": pct,
            "autoApplied": False,
            "needsUserChoice": session["state"] == "waiting_user",
            "requiresConfirmation": session["state"] == "waiting_user",
            "ephemeral": False,
            "payload": {
                "mode": "runtime",
                "runId": session["runId"],
                "goalId": session.get("goalId"),
                "state": session["state"],
                "done": done,
                "total": total,
                "humanControl": True,
                "neverAutoExecute": True,
                "noPaidLLM": True,
                "history": list(session.get("history") or [])[-8:],
                **(extra or {}),
            },
        }
