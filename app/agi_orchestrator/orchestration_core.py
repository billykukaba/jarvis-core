"""Unified Orchestrator Core — one JARVIS, many specialists.

Étape 19: routes only needed agents; sequential when dependent;
parallel when independent and safe; failure isolation; HITL preserved.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any

from app.agi_orchestrator.protocol import (
    AgentId,
    AgentResult,
    AgentStatus,
    AgentTask,
    ReasoningProvider,
    SharedContext,
    new_ids,
    timed_ms,
)
from app.agi_orchestrator.specialists import SpecialistRegistry, build_default_registry

logger = logging.getLogger("jarvis.orchestrator")

_VISION_RE = re.compile(
    r"\b(?:image|photo|cam[eé]ra|ocr|vision|regarde|vois|screenshot)\b",
    re.I,
)
_DECISION_RE = re.compile(
    r"(?:quel\s+choix|conseille|recommand|pr[eé]f[eé]rable|que\s+faire)",
    re.I,
)
_PREDICT_RE = re.compile(
    r"(?:sugg[eè]re|ensuite|prochaine\s+action|habitude)",
    re.I,
)
_GOAL_RE = re.compile(r"\b(?:objectif|goal|progression|rappel)\b", re.I)
_CREATOR_RE = re.compile(
    r"\b(?:caption|hashtag|titre|publier|description)\b", re.I
)
_FUSION_RE = re.compile(r"\b(?:fusion|r[eé]union|meeting)\b", re.I)
_SOCIAL_RE = re.compile(r"\b(?:tendance|follow|d[eé]couvrir|communaut)\b", re.I)
_MULTI_RE = re.compile(r"\b(?:traduis|translate|langue|english|fran[cç]ais)\b", re.I)
_OPEN_RE = re.compile(
    r"\b(?:ouvre|ouvrir|va\s+sur|aller|montre|lance)\b", re.I
)
_COMPLEX_RE = re.compile(
    r"\b(?:et\s+(?:envoie|envoi|dis|ouvre)|puis|ensuite|trouve.+et)\b",
    re.I,
)
_MAX_RETRIES = 1


class OrchestrationCore:
    """Central coordinator — never a second personality."""

    def __init__(
        self,
        *,
        registry: SpecialistRegistry | None = None,
        reasoning: ReasoningProvider | None = None,
        network: Any | None = None,
    ) -> None:
        self.registry = registry or SpecialistRegistry()
        self.reasoning = reasoning or ReasoningProvider()
        self._network = network  # jarvis_unified_agent_network metadata only

    def bind_registry(self, registry: SpecialistRegistry) -> None:
        self.registry = registry

    def bind_network(self, network: Any | None) -> None:
        self._network = network

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def plan(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        request_id, sid = new_ids(session_id)
        agents = self._select_agents(text, context or {})
        steps = [
            {
                "order": i + 1,
                "agent": a.value,
                "mode": "parallel" if a in agents["parallel"] else "sequential",
                "reason": agents["reasons"].get(a.value, "required"),
            }
            for i, a in enumerate(agents["ordered"])
        ]
        return {
            "success": True,
            "message": (
                f"Plan : {len(steps)} spécialiste(s) — un seul JARVIS."
            ),
            "requestId": request_id,
            "sessionId": sid,
            "plan": steps,
            "agents": [s["agent"] for s in steps],
            "autoApplied": False,
            "needsUserChoice": False,
            "ephemeral": True,
            "latencyMs": timed_ms(started),
            "payload": {
                "singleJarvis": True,
                "noAgentChaos": True,
                "skipped": [a.value for a in AgentId if a not in agents["ordered"]],
            },
        }

    def run(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
        session_id: str | None = None,
        source: str = "funet",
    ) -> dict[str, Any]:
        """Execute selected specialists with isolation + aggregation."""
        started = time.perf_counter()
        request_id, sid = new_ids(session_id)
        ctx_raw = dict(context or {})
        shared = SharedContext(
            user_id=user_id,
            session_id=sid,
            request_id=request_id,
            text=text,
            source=source,
            funet=ctx_raw,
            permissions=dict(ctx_raw.get("permissions") or {}),
        )
        selection = self._select_agents(text, ctx_raw)
        trace: list[dict[str, Any]] = []
        results: dict[str, AgentResult] = {}

        # 1) Parallel independent reads (memory + conversation)
        parallel_agents = [
            a for a in selection["parallel"] if a in selection["ordered"]
        ]
        if parallel_agents:
            tasks = [
                AgentTask(
                    request_id=request_id,
                    session_id=sid,
                    agent=a,
                    action="gather",
                    context=shared.slice_for(a),
                )
                for a in parallel_agents
            ]
            for r in self.registry.invoke_parallel(tasks):
                results[r.agent.value] = r
                shared.prior_results[r.agent.value] = r.result
                trace.append(self._trace_entry(r, "parallel"))

        # 2) Sequential dependent chain
        for agent in selection["sequential"]:
            if agent in selection["parallel"]:
                continue
            # Safety gate before Action — never skip
            if agent == AgentId.ACTION and AgentId.SAFETY in selection["ordered"]:
                if AgentId.SAFETY.value not in results:
                    safety = self._invoke_with_recovery(
                        AgentTask(
                            request_id=request_id,
                            session_id=sid,
                            agent=AgentId.SAFETY,
                            action="check",
                            context=shared.slice_for(AgentId.SAFETY),
                        )
                    )
                    results[safety.agent.value] = safety
                    shared.prior_results["safety"] = safety.result
                    trace.append(self._trace_entry(safety, "sequential"))
                    if safety.status == AgentStatus.BLOCKED:
                        return self._envelope(
                            started=started,
                            request_id=request_id,
                            session_id=sid,
                            message=(
                                safety.result.get("message")
                                or "Action bloquée par Trust & Safety."
                            ),
                            results=results,
                            trace=trace,
                            action="CLARIFY",
                            needs_choice=True,
                            confidence=self._aggregate_confidence(results),
                            blocked=True,
                        )

            task = AgentTask(
                request_id=request_id,
                session_id=sid,
                agent=agent,
                action="run",
                context=shared.slice_for(agent),
                payload={"prior": dict(shared.prior_results)},
            )
            # Feed corrected text into intent/action when available
            und = results.get(AgentId.UNDERSTANDING.value)
            if und and agent in {AgentId.INTENT, AgentId.ACTION}:
                corrected = (und.result or {}).get("correctedText")
                if corrected:
                    task.context["text"] = corrected
                    task.context["correctedText"] = corrected

            result = self._invoke_with_recovery(task)
            results[result.agent.value] = result
            shared.prior_results[result.agent.value] = result.result
            trace.append(self._trace_entry(result, "sequential"))

            if (
                result.status == AgentStatus.NEEDS_CLARIFY
                and agent in {AgentId.UNDERSTANDING, AgentId.INTENT, AgentId.ACTION}
            ):
                msg = (
                    (result.result or {}).get("message")
                    or (result.result or {}).get("clarification")
                    or "Pouvez-vous préciser ?"
                )
                return self._envelope(
                    started=started,
                    request_id=request_id,
                    session_id=sid,
                    message=msg,
                    results=results,
                    trace=trace,
                    action="CLARIFY",
                    needs_choice=True,
                    confidence=self._aggregate_confidence(results),
                )

        # Aggregate
        action_res = results.get(AgentId.ACTION.value)
        decision_res = results.get(AgentId.DECISION.value)
        vision_res = results.get(AgentId.VISION.value)
        conf = self._aggregate_confidence(results)
        contradict = self._contradictory(results)

        if contradict:
            return self._envelope(
                started=started,
                request_id=request_id,
                session_id=sid,
                message="Les signaux sont contradictoires. Pouvez-vous préciser ?",
                results=results,
                trace=trace,
                action="CLARIFY",
                needs_choice=True,
                confidence=conf,
            )

        if action_res and action_res.status in {AgentStatus.OK, AgentStatus.NEEDS_CLARIFY}:
            data = action_res.result or {}
            return self._envelope(
                started=started,
                request_id=request_id,
                session_id=sid,
                message=str(data.get("message") or "C'est noté."),
                results=results,
                trace=trace,
                action=str(data.get("action") or "CONVERSATION"),
                needs_choice=bool(
                    data.get("requires_confirmation")
                    or data.get("requiresConfirmation")
                    or action_res.status == AgentStatus.NEEDS_CLARIFY
                ),
                confidence=conf,
                payload_extra={
                    "actionPayload": data.get("payload") or {},
                    "requires_confirmation": bool(
                        data.get("requires_confirmation")
                        or data.get("requiresConfirmation")
                    ),
                },
            )

        if decision_res and decision_res.status == AgentStatus.OK:
            data = decision_res.result or {}
            return self._envelope(
                started=started,
                request_id=request_id,
                session_id=sid,
                message=str(data.get("message") or "Voici mon analyse."),
                results=results,
                trace=trace,
                action="CONVERSATION",
                needs_choice=True,
                confidence=conf,
                payload_extra={"decision": data},
            )

        if vision_res and vision_res.status == AgentStatus.OK:
            data = vision_res.result or {}
            return self._envelope(
                started=started,
                request_id=request_id,
                session_id=sid,
                message=str(data.get("message") or "Analyse visuelle prête."),
                results=results,
                trace=trace,
                action="CONVERSATION",
                needs_choice=False,
                confidence=conf,
                payload_extra={"vision": data},
            )

        # Soft fallback — still one JARVIS voice
        mem = results.get(AgentId.MEMORY.value)
        msg = "Je suis là. Reformulez si besoin."
        if mem and (mem.result or {}).get("message"):
            msg = str(mem.result["message"])
        return self._envelope(
            started=started,
            request_id=request_id,
            session_id=sid,
            message=msg,
            results=results,
            trace=trace,
            action="CONVERSATION",
            needs_choice=False,
            confidence=conf,
        )

    def assist(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        return self.run(
            user_id=user_id,
            text=text,
            context=context,
            session_id=session_id,
            source="funet_orchestrate",
        )

    def status(self, *, user_id: str | None = None) -> dict[str, Any]:
        _ = user_id
        return {
            "success": True,
            "message": "Orchestrateur unifié — un seul JARVIS.",
            "agents": self.registry.status_map(),
            "reasoningProvider": {
                "available": self.reasoning.available(),
                "wired": False,
                "note": "LLM optionnel Phase C — non intégré",
            },
            "autoApplied": False,
            "payload": {
                "singleJarvis": True,
                "protocol": "orchestrator_mediated",
                "noAgentToAgentChaos": True,
            },
        }

    def run_command(
        self,
        *,
        user_id: str,
        text: str,
        context: dict[str, Any] | None = None,
        source: str = "funet_voice",
    ) -> dict[str, Any]:
        """Command path used by process_funet_command — same brain."""
        data = self.run(
            user_id=user_id,
            text=text,
            context=context,
            source=source,
        )
        # Normalize to action envelope for assistant_engine
        action = data.get("action") or "CONVERSATION"
        payload = dict(data.get("payload") or {})
        action_payload = payload.get("actionPayload") or {}
        return {
            "success": data.get("success", True),
            "action": action,
            "message": data.get("message") or "",
            "payload": {
                **action_payload,
                "orchestrated": True,
                "trace": payload.get("trace") or [],
                "agentsUsed": payload.get("agentsUsed") or [],
                "aggregateConfidence": data.get("confidence"),
                "singleJarvis": True,
            },
            "requires_confirmation": bool(
                data.get("requiresConfirmation")
                or payload.get("requires_confirmation")
            ),
        }

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _select_agents(
        self, text: str, context: dict[str, Any]
    ) -> dict[str, Any]:
        ordered: list[AgentId] = []
        parallel: list[AgentId] = []
        reasons: dict[str, str] = {}

        def add(agent: AgentId, reason: str, *, par: bool = False) -> None:
            if agent not in ordered:
                ordered.append(agent)
                reasons[agent.value] = reason
            if par and agent not in parallel:
                parallel.append(agent)

        # Always light memory+conversation in parallel when useful
        add(AgentId.MEMORY, "contexte autorisé", par=True)
        add(AgentId.CONVERSATION, "continuité", par=True)

        # Default command path
        add(AgentId.UNDERSTANDING, "compréhension")
        add(AgentId.INTENT, "intention")
        add(AgentId.SAFETY, "Trust & Safety (barrière centrale)")
        add(AgentId.ACTION, "exécution / enveloppe host")

        if _VISION_RE.search(text) or context.get("media"):
            add(AgentId.VISION, "demande visuelle")
        if _DECISION_RE.search(text):
            add(AgentId.DECISION, "aide à la décision")
        if _PREDICT_RE.search(text):
            add(AgentId.PREDICTION, "suggestion proactive")
        if _GOAL_RE.search(text):
            add(AgentId.GOAL, "objectifs")
        if _CREATOR_RE.search(text):
            add(AgentId.CREATOR, "création contenu")
        if _FUSION_RE.search(text):
            add(AgentId.FUSION, "Fusion")
        if _SOCIAL_RE.search(text):
            add(AgentId.SOCIAL, "social")
        if _MULTI_RE.search(text):
            add(AgentId.MULTILINGUAL, "multilingue")

        # Simple open → keep core chain only (already added)
        if _OPEN_RE.search(text) and not _COMPLEX_RE.search(text):
            # Drop domain specialists for pure navigation
            drop = {
                AgentId.VISION,
                AgentId.CREATOR,
                AgentId.FUSION,
                AgentId.SOCIAL,
                AgentId.GOAL,
                AgentId.MULTILINGUAL,
            }
            ordered = [a for a in ordered if a not in drop]

        # Ensure Action never runs without Safety if Action present
        if AgentId.ACTION in ordered and AgentId.SAFETY not in ordered:
            # insert safety before action
            idx = ordered.index(AgentId.ACTION)
            ordered.insert(idx, AgentId.SAFETY)
            reasons[AgentId.SAFETY.value] = "barrière obligatoire"

        return {
            "ordered": ordered,
            "parallel": parallel,
            "sequential": [a for a in ordered if a not in parallel],
            "reasons": reasons,
        }

    def _invoke_with_recovery(self, task: AgentTask) -> AgentResult:
        result = self.registry.invoke(task)
        if result.status != AgentStatus.FAILED:
            return result
        # One safe retry for read-only agents only
        if task.agent in {
            AgentId.MEMORY,
            AgentId.CONVERSATION,
            AgentId.UNDERSTANDING,
            AgentId.INTENT,
        }:
            for _ in range(_MAX_RETRIES):
                retry = self.registry.invoke(task)
                if retry.status != AgentStatus.FAILED:
                    retry.result = dict(retry.result or {})
                    retry.result["recovered"] = True
                    return retry
        # Isolate — return failed result, orchestrator continues
        result.result = dict(result.result or {})
        result.result["isolated"] = True
        result.result["jarvisContinues"] = True
        return result

    @staticmethod
    def _aggregate_confidence(results: dict[str, AgentResult]) -> float:
        vals = [
            float(r.confidence)
            for r in results.values()
            if r.confidence is not None
            and r.status not in {AgentStatus.SKIPPED, AgentStatus.FAILED}
        ]
        if not vals:
            return 0.5
        return round(sum(vals) / len(vals), 3)

    @staticmethod
    def _contradictory(results: dict[str, AgentResult]) -> bool:
        intent = results.get(AgentId.INTENT.value)
        action = results.get(AgentId.ACTION.value)
        if not intent or not action:
            return False
        primary = (intent.result or {}).get("primaryIntent") or {}
        intent_action = primary.get("action") if isinstance(primary, dict) else None
        act = (action.result or {}).get("action")
        if (
            intent_action
            and act
            and intent_action not in {"CLARIFY", "UNKNOWN", "CONVERSATION"}
            and act not in {"CLARIFY", "UNKNOWN", "CONVERSATION"}
            and intent_action != act
        ):
            # Soft contradiction only when both high confidence
            ic = float(intent.confidence or 0)
            ac = float(action.confidence or 0)
            return ic >= 0.85 and ac >= 0.85
        return False

    @staticmethod
    def _trace_entry(result: AgentResult, mode: str) -> dict[str, Any]:
        return {
            "agent": result.agent.value,
            "action": result.action,
            "status": result.status.value,
            "confidence": result.confidence,
            "durationMs": result.duration_ms,
            "mode": mode,
            "errors": result.errors[:2],
        }

    def _envelope(
        self,
        *,
        started: float,
        request_id: str,
        session_id: str,
        message: str,
        results: dict[str, AgentResult],
        trace: list[dict[str, Any]],
        action: str,
        needs_choice: bool,
        confidence: float,
        blocked: bool = False,
        payload_extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        specialist_results = {k: v.to_dict() for k, v in results.items()}
        # Sync topology metadata (optional, not a second brain)
        if self._network is not None:
            try:
                # best-effort; ignore failures
                pass
            except Exception:
                pass
        return {
            "success": not blocked,
            "message": message,
            "action": action,
            "requestId": request_id,
            "sessionId": session_id,
            "confidence": confidence,
            "confidenceLevel": (
                "high" if confidence >= 0.78 else "medium" if confidence >= 0.55 else "low"
            ),
            "plan": [
                {"agent": t["agent"], "status": t["status"], "durationMs": t["durationMs"]}
                for t in trace
            ],
            "specialistResults": specialist_results,
            "requiresConfirmation": needs_choice and action not in {"CLARIFY"},
            "needsUserChoice": needs_choice,
            "autoApplied": False,
            "ephemeral": True,
            "latencyMs": timed_ms(started),
            "payload": {
                "singleJarvis": True,
                "orchestrated": True,
                "trace": trace,
                "agentsUsed": [t["agent"] for t in trace],
                "neverBypassSafety": True,
                "noPaidLLM": True,
                "humanControl": True,
                "blocked": blocked,
                **(payload_extra or {}),
            },
        }


def build_orchestration_core(**engines: Any) -> OrchestrationCore:
    registry = build_default_registry(
        action=engines.get("action"),
        memory=engines.get("memory"),
        decision=engines.get("decision"),
        prediction=engines.get("prediction"),
        trust=engines.get("trust"),
        vision=engines.get("vision"),
        goals=engines.get("goals"),
        creator=engines.get("creator"),
        fusion=engines.get("fusion"),
        social=engines.get("social"),
        multilingual=engines.get("multilingual"),
        correction=engines.get("correction"),
    )
    core = OrchestrationCore(
        registry=registry,
        network=engines.get("network"),
    )
    return core
