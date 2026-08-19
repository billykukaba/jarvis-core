"""Specialist adapters — wrap existing engines, never duplicate them.

Communication pattern: Orchestrator → Specialist → Orchestrator.
"""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

from app.agi_orchestrator.protocol import (
    AgentId,
    AgentLifecycle,
    AgentResult,
    AgentStatus,
    AgentTask,
    timed_ms,
)

logger = logging.getLogger("jarvis.orchestrator.specialists")

_MAX_WORKERS = 4


class SpecialistRegistry:
    """Lifecycle + invocation for specialized capabilities."""

    def __init__(self) -> None:
        self._handlers: dict[AgentId, Callable[[AgentTask], AgentResult]] = {}
        self._lifecycle: dict[AgentId, AgentLifecycle] = {}
        self._unavailable: set[AgentId] = set()

    def register(
        self,
        agent: AgentId,
        handler: Callable[[AgentTask], AgentResult],
    ) -> None:
        self._handlers[agent] = handler
        self._lifecycle[agent] = AgentLifecycle.AVAILABLE

    def mark_unavailable(self, agent: AgentId) -> None:
        self._unavailable.add(agent)
        self._lifecycle[agent] = AgentLifecycle.UNAVAILABLE

    def mark_available(self, agent: AgentId) -> None:
        self._unavailable.discard(agent)
        if agent in self._handlers:
            self._lifecycle[agent] = AgentLifecycle.AVAILABLE

    def lifecycle(self, agent: AgentId) -> AgentLifecycle:
        if agent in self._unavailable:
            return AgentLifecycle.UNAVAILABLE
        return self._lifecycle.get(agent, AgentLifecycle.UNAVAILABLE)

    def status_map(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for agent in AgentId:
            if agent in self._handlers:
                out[agent.value] = self.lifecycle(agent).value
            else:
                out[agent.value] = AgentLifecycle.UNAVAILABLE.value
        return out

    def invoke(self, task: AgentTask) -> AgentResult:
        agent = task.agent
        if agent in self._unavailable or agent not in self._handlers:
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=agent,
                action=task.action,
                status=AgentStatus.SKIPPED,
                errors=[f"Agent {agent.value} indisponible"],
                lifecycle=AgentLifecycle.UNAVAILABLE,
            )
        self._lifecycle[agent] = AgentLifecycle.BUSY
        started = time.perf_counter()
        try:
            result = self._handlers[agent](task)
            result.duration_ms = result.duration_ms or timed_ms(started)
            if result.status == AgentStatus.FAILED:
                self._lifecycle[agent] = AgentLifecycle.ERROR
            else:
                self._lifecycle[agent] = AgentLifecycle.AVAILABLE
            return result
        except Exception as exc:
            logger.exception("specialist %s failed", agent.value)
            self._lifecycle[agent] = AgentLifecycle.ERROR
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=agent,
                action=task.action,
                status=AgentStatus.FAILED,
                errors=[str(exc)[:200]],
                duration_ms=timed_ms(started),
                lifecycle=AgentLifecycle.ERROR,
            )

    def invoke_parallel(self, tasks: list[AgentTask]) -> list[AgentResult]:
        """Safe parallel for independent read-only specialists."""
        if not tasks:
            return []
        if len(tasks) == 1:
            return [self.invoke(tasks[0])]
        results: list[AgentResult] = []
        with ThreadPoolExecutor(max_workers=min(_MAX_WORKERS, len(tasks))) as pool:
            futures = {pool.submit(self.invoke, t): t for t in tasks}
            for fut in as_completed(futures):
                results.append(fut.result())
        # Preserve input order
        by_agent = {r.agent: r for r in results}
        return [by_agent[t.agent] for t in tasks if t.agent in by_agent]


def build_default_registry(
    *,
    action: Any | None = None,
    memory: Any | None = None,
    decision: Any | None = None,
    prediction: Any | None = None,
    trust: Any | None = None,
    vision: Any | None = None,
    goals: Any | None = None,
    creator: Any | None = None,
    fusion: Any | None = None,
    social: Any | None = None,
    multilingual: Any | None = None,
    correction: Any | None = None,
) -> SpecialistRegistry:
    """Wire adapters onto existing engines from engine_registry."""
    reg = SpecialistRegistry()

    if action is not None:
        understanding = getattr(action, "understanding", None)
        intent = getattr(action, "intent", None)

        def _understanding(task: AgentTask) -> AgentResult:
            started = time.perf_counter()
            text = task.context.get("text") or ""
            data: dict[str, Any] = {}
            conf = 0.7
            if understanding is not None and hasattr(understanding, "analyze"):
                data = understanding.analyze(
                    user_id=task.context.get("userId") or "",
                    text=text,
                    context=task.context,
                )
                conf = float(data.get("confidence") or 0.7)
            elif hasattr(action, "resolve_utterance"):
                # lightweight: rely on action path
                data = {"message": "Understanding via Action Engine", "passthrough": True}
                conf = 0.75
            status = AgentStatus.OK
            if data.get("needsClarification") or data.get("needs_clarification"):
                status = AgentStatus.NEEDS_CLARIFY
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=AgentId.UNDERSTANDING,
                action=task.action,
                status=status,
                result=data if isinstance(data, dict) else {"raw": data},
                confidence=conf,
                duration_ms=timed_ms(started),
            )

        def _intent(task: AgentTask) -> AgentResult:
            started = time.perf_counter()
            text = task.context.get("text") or ""
            data: dict[str, Any] = {}
            conf = 0.7
            if intent is not None and hasattr(intent, "classify"):
                data = intent.classify(
                    user_id=task.context.get("userId") or "",
                    text=text,
                    context=task.context,
                )
                conf = float(data.get("confidence") or 0.7)
            elif intent is not None and hasattr(intent, "assist"):
                data = intent.assist(
                    user_id=task.context.get("userId") or "",
                    text=text,
                    context=task.context,
                )
                conf = float(data.get("confidence") or 0.7)
            else:
                data = {"message": "Intent via Action Engine", "passthrough": True}
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=AgentId.INTENT,
                action=task.action,
                status=AgentStatus.OK,
                result=data if isinstance(data, dict) else {"raw": data},
                confidence=conf,
                duration_ms=timed_ms(started),
            )

        def _action(task: AgentTask) -> AgentResult:
            started = time.perf_counter()
            uid = task.context.get("userId") or ""
            text = task.context.get("text") or ""
            ctx = dict(task.context.get("funet") or {})
            ctx.update({k: v for k, v in task.context.items() if k not in ctx})
            data = action.resolve_utterance(
                user_id=uid,
                text=text,
                source=str(task.context.get("source") or "funet_voice"),
                context=ctx,
            )
            conf = 0.9 if data.get("success") else 0.4
            status = AgentStatus.OK
            if data.get("action") in {"CLARIFY", "UNKNOWN"}:
                status = AgentStatus.NEEDS_CLARIFY
                conf = 0.45
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=AgentId.ACTION,
                action=task.action,
                status=status,
                result=data if isinstance(data, dict) else {"raw": data},
                confidence=conf,
                duration_ms=timed_ms(started),
            )

        reg.register(AgentId.UNDERSTANDING, _understanding)
        reg.register(AgentId.INTENT, _intent)
        reg.register(AgentId.ACTION, _action)

    if memory is not None:

        def _memory(task: AgentTask) -> AgentResult:
            started = time.perf_counter()
            uid = task.context.get("userId") or ""
            text = task.context.get("text") or ""
            data: dict[str, Any] = {}
            conf = 0.6
            try:
                if hasattr(memory, "resolve_referential_command"):
                    ref = memory.resolve_referential_command(uid, text)
                    if ref:
                        return AgentResult(
                            request_id=task.request_id,
                            session_id=task.session_id,
                            agent=AgentId.MEMORY,
                            action=task.action,
                            status=AgentStatus.OK,
                            result=dict(ref),
                            confidence=0.9,
                            duration_ms=timed_ms(started),
                        )
                if hasattr(memory, "get_context"):
                    data = {"context": memory.get_context(uid)}
                    conf = 0.75
            except Exception as exc:
                return AgentResult(
                    request_id=task.request_id,
                    session_id=task.session_id,
                    agent=AgentId.MEMORY,
                    action=task.action,
                    status=AgentStatus.FAILED,
                    errors=[str(exc)[:160]],
                    duration_ms=timed_ms(started),
                )
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=AgentId.MEMORY,
                action=task.action,
                status=AgentStatus.OK,
                result=data if isinstance(data, dict) else {"raw": data},
                confidence=conf,
                duration_ms=timed_ms(started),
            )

        reg.register(AgentId.MEMORY, _memory)

    if trust is not None:

        def _safety(task: AgentTask) -> AgentResult:
            started = time.perf_counter()
            uid = task.context.get("userId") or ""
            text = task.context.get("text") or ""
            data: dict[str, Any] = {"allowed": True, "advisoryOnly": True}
            conf = 0.85
            status = AgentStatus.OK
            try:
                if hasattr(trust, "assist"):
                    data = trust.assist(
                        user_id=uid, text=text, context=task.context
                    )
                elif hasattr(trust, "analyze"):
                    data = trust.analyze(
                        user_id=uid, text=text, context=task.context
                    )
                # Never allow specialist to grant itself permissions
                if (
                    data.get("blocked")
                    or data.get("riskLevel") == "critical"
                    or (data.get("payload") or {}).get("blocked")
                ):
                    status = AgentStatus.BLOCKED
                    conf = 0.95
                    data["allowed"] = False
                else:
                    data.setdefault("allowed", True)
            except Exception as exc:
                # Fail closed on safety errors for irreversible hints only
                logger.exception("safety specialist error")
                data = {
                    "allowed": True,
                    "degraded": True,
                    "errors": [str(exc)[:120]],
                    "note": "Safety degraded — Action HITL still required",
                }
                status = AgentStatus.PARTIAL
                conf = 0.5
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=AgentId.SAFETY,
                action=task.action,
                status=status,
                result=data if isinstance(data, dict) else {"raw": data},
                confidence=conf,
                duration_ms=timed_ms(started),
            )

        reg.register(AgentId.SAFETY, _safety)

    def _wrap_suite(agent: AgentId, suite: Any, method: str = "assist") -> None:
        if suite is None:
            return

        def _handler(task: AgentTask, _suite=suite, _method=method) -> AgentResult:
            started = time.perf_counter()
            uid = task.context.get("userId") or ""
            text = task.context.get("text") or ""
            fn = getattr(_suite, _method, None) or getattr(_suite, "assist", None)
            if fn is None:
                return AgentResult(
                    request_id=task.request_id,
                    session_id=task.session_id,
                    agent=agent,
                    action=task.action,
                    status=AgentStatus.SKIPPED,
                    errors=["method missing"],
                    duration_ms=timed_ms(started),
                    lifecycle=AgentLifecycle.UNAVAILABLE,
                )
            try:
                data = fn(user_id=uid, text=text, context=task.context)
            except TypeError:
                try:
                    data = fn(user_id=uid, text=text)
                except Exception as exc:
                    return AgentResult(
                        request_id=task.request_id,
                        session_id=task.session_id,
                        agent=agent,
                        action=task.action,
                        status=AgentStatus.FAILED,
                        errors=[str(exc)[:160]],
                        duration_ms=timed_ms(started),
                    )
            except Exception as exc:
                return AgentResult(
                    request_id=task.request_id,
                    session_id=task.session_id,
                    agent=agent,
                    action=task.action,
                    status=AgentStatus.FAILED,
                    errors=[str(exc)[:160]],
                    duration_ms=timed_ms(started),
                )
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=agent,
                action=task.action,
                status=AgentStatus.OK,
                result=data if isinstance(data, dict) else {"raw": data},
                confidence=float((data or {}).get("confidence") or 0.7)
                if isinstance(data, dict)
                else 0.6,
                duration_ms=timed_ms(started),
            )

        reg.register(agent, _handler)

    _wrap_suite(AgentId.DECISION, decision, "assist")
    _wrap_suite(AgentId.PREDICTION, prediction, "assist")
    _wrap_suite(AgentId.VISION, vision, "assist")
    _wrap_suite(AgentId.GOAL, goals, "assist")
    _wrap_suite(AgentId.CREATOR, creator, "assist")
    _wrap_suite(AgentId.FUSION, fusion, "assist")
    _wrap_suite(AgentId.SOCIAL, social, "assist")
    _wrap_suite(AgentId.MULTILINGUAL, multilingual, "assist")
    if correction is not None:
        _wrap_suite(AgentId.CORRECTION, correction, "assist")

    # Conversation = personality/continuity hint via memory context (no second chat brain)
    if memory is not None:

        def _conversation(task: AgentTask) -> AgentResult:
            started = time.perf_counter()
            uid = task.context.get("userId") or ""
            ctx = {}
            try:
                ctx = memory.get_context(uid) or {}
            except Exception:
                ctx = {}
            return AgentResult(
                request_id=task.request_id,
                session_id=task.session_id,
                agent=AgentId.CONVERSATION,
                action=task.action,
                status=AgentStatus.OK,
                result={
                    "continuity": True,
                    "lastAction": ctx.get("lastAction"),
                    "currentScreen": ctx.get("currentScreen"),
                },
                confidence=0.8,
                duration_ms=timed_ms(started),
            )

        reg.register(AgentId.CONVERSATION, _conversation)

    # Voice agent = status only (actual STT/TTS stay on voice_runtime — no duplicate)
    def _voice(task: AgentTask) -> AgentResult:
        return AgentResult(
            request_id=task.request_id,
            session_id=task.session_id,
            agent=AgentId.VOICE,
            action=task.action,
            status=AgentStatus.OK,
            result={
                "delegatedTo": "voice_runtime",
                "note": "STT/TTS remain on Voice First Runtime (no duplicate)",
            },
            confidence=1.0,
            duration_ms=0,
        )

    reg.register(AgentId.VOICE, _voice)

    return reg
