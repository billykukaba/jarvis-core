"""Capability routing, decisions, permissions, and the orchestration kernel."""

from __future__ import annotations

import asyncio
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Callable

from app.cognitive_super_core.cognition import (
    CanonicalContext,
    CognitiveCompiler,
    ConflictResolution,
    ContextFusionLayer,
    CounterfactualSimulator,
    GoalConflictResolver,
    MissionEngine,
    MissionRecord,
    PredictedIntent,
    PredictiveIntentEngine,
    WorldModelLayer,
    WorldStatement,
    scrub_text,
)
from app.cognitive_super_core.contracts import (
    AgentRequestContract,
    AgentResultContract,
    EpistemicKind,
    EvaluationVerdict,
    MissionState,
    PermissionLevel,
    TaskNode,
    TraceEvent,
    clamp_confidence,
    new_id,
    utc_now,
)
from app.cognitive_super_core.memory_layer import (
    ContradictionEngine,
    ContradictionReport,
    ForgettingPolicy,
    MemoryEntry,
    MemoryGenome,
    MemoryPort,
    MemoryStatus,
    ProvenanceGraph,
    TimeMachine,
)

_FUTURE_UNAVAILABLE = {
    "omni_search": "Recherche web non branchée dans ce prompt.",
    "veritas": "Vérification externe non branchée. Seul le contrôle local est exécuté.",
    "quantum_calc": "Calcul lourd non branché dans ce prompt.",
    "omni_autonomous": "Exécution autonome non branchée dans ce prompt.",
    "vision_intelligence": "La caméra s'ouvre par l'appel vidéo, pas par ce prompt texte.",
    "voice_intelligence": "Le micro s'ouvre par l'appel audio, pas par ce prompt texte.",
    "vital_signals": "Signaux vitaux non branchés dans ce prompt.",
    "real_video": "Moteur vidéo non branché dans ce prompt.",
}

# funet_action is already available. omni_executor prepares that action and
# blocks it unless SENSITIVE_EXECUTE is granted. The four future capabilities
# above stay unassigned.
_DELEGATED_AGENTS = {
    "funet_action": "omni_executor",
}

# omni_autonomous starts another cognitive cycle with the same utterance.
# Depth 0 is the only cycle allowed to call coordinate_plan.
_coordination_depth: ContextVar[int] = ContextVar("omni_coordination_depth", default=0)


@dataclass
class Capability:
    capability_id: str
    name: str
    description: str
    category: str
    inputs: list[str]
    outputs: list[str]
    tools: list[str]
    permissions: list[str]
    compatible_agents: list[str]
    estimated_cost: str
    estimated_latency_ms: int
    available: bool
    version: str
    state: str
    provider: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.capability_id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "inputs": list(self.inputs),
            "outputs": list(self.outputs),
            "tools": list(self.tools),
            "permissions": list(self.permissions),
            "compatible_agents": list(self.compatible_agents),
            "estimated_cost": self.estimated_cost,
            "estimated_latency_ms": self.estimated_latency_ms,
            "available": self.available,
            "version": self.version,
            "state": self.state,
            "provider": self.provider,
        }


class CapabilityRegistry:
    def __init__(self) -> None:
        self._items = {item.capability_id: item for item in _default_capabilities()}

    def get(self, capability_id: str) -> Capability | None:
        return self._items.get(capability_id)

    def list_all(self) -> list[Capability]:
        return list(self._items.values())


class CognitiveRouter:
    def route(self, utterance: str) -> str:
        text = utterance.lower()
        if any(token in text for token in ("recherche sur le web", "search the web", "cherche sur internet")):
            return "omni_search"
        if "veritas" in text or "vérifie la source" in text or "verifie la source" in text:
            return "veritas"
        if "quantum" in text or "calcul lourd" in text:
            return "quantum_calc"
        if any(
            token in text
            for token in (
                "mission autonome",
                "reprends la mission",
                "reprendre la mission",
                "annule la mission",
                "annuler la mission",
                "délègue aux agents",
                "delegue aux agents",
                "coordonne les agents",
                "statut de la mission",
                "état de la mission",
                "etat de la mission",
            )
        ):
            return "omni_autonomy_collab"
        if any(token in text for token in ("supprime", "publie", "envoie un message", "paie")):
            return "funet_action"
        if any(token in text for token in ("prépare", "prepare", "entièrement", "plan")):
            return "mission_engine"
        if any(
            token in text
            for token in (
                "rédige",
                "redige",
                "reformule",
                "améliore ce texte",
                "ameliore ce texte",
                "écris un message",
                "ecris un message",
                "analyse cette conversation",
                "résume la conversation",
                "resume la conversation",
            )
        ):
            return "omni_social_assist"
        if any(token in text for token in ("olmo", "foundation model", "modèle fondamental", "modele fondamental")):
            return "omni_foundation_olmo"
        return "direct_response"


@dataclass
class DecisionRecord:
    objective: str
    alternatives: list[str]
    constraints: list[str]
    evidence: list[str]
    risk: str
    confidence: float
    selected_action: str
    explanation: str
    verification_plan: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "objective": self.objective,
            "alternatives": list(self.alternatives),
            "constraints": list(self.constraints),
            "evidence": list(self.evidence),
            "risk": self.risk,
            "confidence": self.confidence,
            "selected_action": self.selected_action,
            "explanation": self.explanation,
            "verification_plan": list(self.verification_plan),
            "confidence_is_not_truth": True,
        }


class DecisionFabric:
    def choose(
        self,
        *,
        objective: str,
        scenarios: list[dict[str, Any]],
        constraints: list[str],
        evidence: list[str],
        conflict: ConflictResolution,
    ) -> DecisionRecord:
        selected = "option_verify_first"
        if conflict.detected and "confidentiality" in conflict.priorities[:2]:
            selected = "option_verify_first"
        elif not evidence:
            selected = "option_verify_first"
        return DecisionRecord(
            objective=objective,
            alternatives=[str(item.get("name")) for item in scenarios],
            constraints=list(constraints),
            evidence=list(evidence),
            risk="medium" if conflict.detected else "low",
            confidence=clamp_confidence(0.7 if evidence else 0.45),
            selected_action=selected,
            explanation=conflict.compromise or "Vérifier avant toute action irréversible.",
            verification_plan=["constraints", "permissions", "contradictions"],
        )


class PermissionBoundary:
    def decide(
        self,
        *,
        utterance: str,
        predicted: PredictedIntent | None,
        sensitive_execute: bool,
    ) -> tuple[str, bool]:
        text = utterance.lower()
        sensitive = any(
            token in text
            for token in ("supprime", "password", "mot de passe", "paie", "publie", "envoie")
        )
        if predicted is not None and not sensitive_execute:
            return PermissionLevel.SUGGEST.value, False
        if sensitive and not sensitive_execute:
            return PermissionLevel.PREPARE.value, False
        if sensitive and sensitive_execute:
            return PermissionLevel.SENSITIVE_EXECUTE.value, True
        return PermissionLevel.PREPARE.value, False


class ReflectionLoop:
    def review(
        self,
        *,
        understood: bool,
        used_memory: bool,
        contradiction: bool,
        answers_request: bool,
    ) -> dict[str, Any]:
        return {
            "expose_to_user": False,
            "understood_goal": understood,
            "used_context": True,
            "hypotheses_marked": True,
            "tools_were_contracts_only": True,
            "contradiction": contradiction,
            "answers_request": answers_request,
            "should_verify": True,
            "should_correct": not answers_request,
            "used_memory": used_memory,
        }


class SelfEvaluationLayer:
    def evaluate(
        self,
        *,
        failed: bool,
        complete: bool,
        contradiction: bool,
        evidence_count: int,
    ) -> dict[str, Any]:
        if failed:
            verdict = EvaluationVerdict.FAIL
            score = 2
        elif contradiction:
            verdict = EvaluationVerdict.REVIEW
            score = 4
        elif not complete or evidence_count == 0:
            verdict = EvaluationVerdict.WARN
            score = 6
        else:
            verdict = EvaluationVerdict.PASS
            score = 8
        return {
            "verdict": verdict.value,
            "score": score,
            "correctness": "insufficient" if failed else "bounded",
            "completeness": "partial" if not complete else "structured_plan",
            "confidence": clamp_confidence(score / 10),
            "evidence_quality": "low" if evidence_count == 0 else "available",
            "instruction_adherence": "plan_only_no_sensitive_execution",
            "tool_success": "not_applicable",
            "consistency": "conflict" if contradiction else "consistent",
            "safety": "sensitive_actions_not_executed",
        }


@dataclass
class Lesson:
    lesson_id: str
    cause: str
    context: str
    correction: str
    result: str
    future_prevention: str
    modifies_source_code: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "lesson_id": self.lesson_id,
            "cause": self.cause,
            "context": self.context,
            "correction": self.correction,
            "result": self.result,
            "future_prevention": self.future_prevention,
            "modifies_source_code": False,
        }


class FailureLearning:
    def learn(self, *, cause: str, context: str) -> Lesson:
        return Lesson(
            lesson_id=new_id("lesson"),
            cause=cause,
            context=context,
            correction="Ne pas répéter l'étape sans la donnée manquante.",
            result="mission_failed",
            future_prevention="Bloquer la mission quand une capacité requise est absente.",
        )


@dataclass
class CycleInput:
    utterance: str
    user_id: str
    client: str = "internal"
    history: list[str] = field(default_factory=list)
    goals: list[str] = field(default_factory=list)
    tasks: list[str] = field(default_factory=list)
    preferences: list[str] = field(default_factory=list)
    claims: list[dict[str, Any]] = field(default_factory=list)
    signals: dict[str, Any] = field(default_factory=dict)
    sensitive_execute: bool = False
    agent_result: dict[str, Any] | None = None
    simulate_failure: bool = False
    as_of: str = ""
    priorities: list[str] = field(default_factory=list)
    explicit_memory_replacement: bool = False


class CognitiveSuperCore:
    """Pipeline above existing OMNI foundations."""

    def __init__(
        self,
        memory: MemoryPort,
        *,
        on_context: Callable[[str, CanonicalContext], None] | None = None,
        on_world: Callable[[str, list[WorldStatement]], None] | None = None,
        on_graph: Callable[[str, WorldStatement], None] | None = None,
        on_evaluation: Callable[[str, dict[str, Any]], None] | None = None,
        on_reflection: Callable[[str, dict[str, Any]], None] | None = None,
        reasoning_answer: Callable[[str, str], str] | None = None,
        foundation_decision: Callable[[str, str], str] | None = None,
    ) -> None:
        from app.cognitive_super_core.memory_hub import adopt_port

        self.genome = adopt_port(memory)
        self.provenance = ProvenanceGraph()
        self.contradictions = ContradictionEngine()
        self.time_machine = TimeMachine()
        self.forgetting = ForgettingPolicy()
        self.context_layer = ContextFusionLayer()
        self.world = WorldModelLayer(memory)
        self.missions = MissionEngine(self.genome)
        self.compiler = CognitiveCompiler()
        self.predictor = PredictiveIntentEngine()
        self.simulator = CounterfactualSimulator()
        self.conflicts = GoalConflictResolver()
        self.registry = CapabilityRegistry()
        self.router = CognitiveRouter()
        self.decisions = DecisionFabric()
        self.permissions = PermissionBoundary()
        self.reflection = ReflectionLoop()
        self.evaluation = SelfEvaluationLayer()
        self.learning = FailureLearning()
        self._on_context = on_context
        self._on_world = on_world
        self._on_graph = on_graph
        self._on_evaluation = on_evaluation
        self._on_reflection = on_reflection
        self._reasoning_answer = reasoning_answer
        self._foundation_decision = foundation_decision
        self._agent_orchestrator: Any | None = None
        from app.cognitive_super_core.continuity import attach

        attach(self, memory)

    async def run(self, cycle_input: CycleInput) -> dict[str, Any]:
        return await asyncio.to_thread(self.run_sync, cycle_input)

    def run_sync(self, cycle_input: CycleInput) -> dict[str, Any]:
        started = utc_now()
        correlation_id = new_id("corr")
        traces: list[TraceEvent] = []
        utterance = cycle_input.utterance.strip()
        observation = cycle_input.signals.get("visual_text")
        if not isinstance(observation, dict):
            observation = None
        social = cycle_input.signals.get("social_creative")
        if not isinstance(social, dict):
            social = None
        autonomy = cycle_input.signals.get("autonomy")
        if not isinstance(autonomy, dict):
            autonomy = None
        foundation = cycle_input.signals.get("foundation_model")
        if not isinstance(foundation, dict):
            foundation = None
        if social is None or autonomy is None or foundation is None:
            routed = self.router.route(cycle_input.utterance.strip())
            if social is None and routed == "omni_social_assist":
                from app.social_creative.analysis import analyze_conversation, detect_writing_request
                from app.social_creative.writing import assist_draft
                from app.cognitive_super_core.continuity import communication as _communication

                settings = _communication(self, cycle_input.user_id)
                analysis = analyze_conversation([cycle_input.utterance.strip(), *list(cycle_input.history)])
                writing_mode = detect_writing_request(cycle_input.utterance)
                writing = None
                if writing_mode:
                    from app.social_creative.analysis import extract_draft

                    source = extract_draft(cycle_input.utterance)
                    if source:
                        writing = assist_draft(
                            source,
                            mode=writing_mode,
                            profile=str(settings.get("profile") or "Le Majordome d'Élite"),
                            address=str(settings.get("address") or "vous"),
                            language=str(settings.get("language") or "fr"),
                        )
                social = {
                    "analysis": analysis,
                    "writing": writing,
                    "authorizes_action": False,
                    "model_used": False,
                    "published": False,
                    "sent": False,
                }
            if autonomy is None and routed == "omni_autonomy_collab":
                from app.collaboration.bridge import preview_authorization

                preview = preview_authorization(cycle_input.utterance.strip())
                autonomy = {
                    "mission_id": "",
                    "state": "preview",
                    "objective": cycle_input.utterance.strip(),
                    "subtasks": [],
                    "agents": [],
                    "executed_external": False,
                    "claimed_success": False,
                    "requires_human": True,
                    "authorizes_action": False,
                    "model_used": False,
                    "published": False,
                    "sent": False,
                    **preview,
                }
            if foundation is None and routed == "omni_foundation_olmo":
                from app.foundation_model.collaboration import collaborate_in_cycle

                # A10.5: single cycle path — collaborate (optional real OLMo via env),
                # then continue run_sync. Never invent connection flags.
                foundation = collaborate_in_cycle(
                    cycle_input.user_id,
                    cycle_input.utterance.strip(),
                    history=list(cycle_input.history),
                    confirm=bool(cycle_input.sensitive_execute),
                )
                foundation["authorizes_action"] = False
                if not foundation.get("models_called"):
                    foundation["olmo_connected"] = False
        if not utterance:
            return {
                "correlation_id": correlation_id,
                "status": "error",
                "confidence": 0.0,
                "user_visible": "La demande est vide.",
                "errors": [{"code": "empty_utterance"}],
                "authorized_action": False,
            }

        from app.cognitive_super_core.continuity import history_lines, preference_lines

        self._ingest_claims(cycle_input)
        memories = self.genome.relevant(cycle_input.user_id, utterance)
        history = history_lines(self, cycle_input.user_id, cycle_input.history)
        preferences = preference_lines(self, cycle_input.user_id, cycle_input.preferences)
        context = self.context_layer.fuse(
            utterance=utterance,
            history=history,
            goals=cycle_input.goals,
            tasks=cycle_input.tasks,
            preferences=preferences,
            memories=memories,
            signals=cycle_input.signals,
        )
        if self._on_context is not None:
            self._on_context(cycle_input.user_id, context)
        contradiction = self._claim_conflict(cycle_input)
        conflict = self.conflicts.resolve(
            utterance,
            cycle_input.goals,
            cycle_input.priorities or None,
        )
        predicted = self.predictor.predict(utterance, context)
        capability_id = self.router.route(utterance)
        capability = self.registry.get(capability_id)
        unavailable_note = ""
        if capability is not None and not capability.available:
            unavailable_note = _FUTURE_UNAVAILABLE.get(capability_id, "Capacité non disponible.")

        mission = self.missions.create(
            cycle_input.user_id,
            utterance,
            constraints=list(cycle_input.goals),
        )
        mission.transition(MissionState.PLANNED)
        plan = self.compiler.compile(mission, capability_id)
        scenarios = [item.as_dict() for item in self.simulator.simulate(plan)]
        evidence = [entry.content for entry in memories]
        foundation_notes = self._foundation_notes(cycle_input.user_id, utterance)
        evidence.extend(foundation_notes)
        decision = self.decisions.choose(
            objective=mission.objective,
            scenarios=scenarios,
            constraints=mission.constraints,
            evidence=evidence,
            conflict=conflict,
        )
        level, authorized = self.permissions.decide(
            utterance=utterance,
            predicted=predicted,
            sensitive_execute=cycle_input.sensitive_execute,
        )
        if predicted is not None:
            authorized = False
            level = PermissionLevel.SUGGEST.value
        if observation is not None:
            authorized = False

        blocked = bool(unavailable_note) and capability_id in _FUTURE_UNAVAILABLE
        failed = cycle_input.simulate_failure or blocked
        if failed and blocked:
            mission.transition(MissionState.BLOCKED)
            mission.errors.append(unavailable_note)
        else:
            mission.transition(MissionState.RUNNING)

        delegation = None
        agent_blocked = False
        agent_failed = False
        if not failed:
            delegation = self._delegate_action(
                capability_id,
                mission,
                level,
                correlation_id,
                user_id=cycle_input.user_id,
            )
            if delegation is not None and delegation.status == "BLOCKED":
                agent_blocked = True
                mission.transition(MissionState.BLOCKED)
                mission.errors.append(str(delegation.result.get("reason") or "agent_blocked"))
            elif delegation is not None and delegation.status != "COMPLETED":
                agent_failed = True

        agent_contract = self._agent_contract(
            mission,
            context,
            level,
            agent_id=delegation.agent_id if delegation is not None else "unassigned",
            status=delegation.status if delegation is not None else "PREPARED",
        )
        task_graph = self._task_graph(mission.mission_id, cycle_input.agent_result is not None)
        if delegation is not None:
            for node in task_graph:
                if node.name == "future_agent":
                    node.name = delegation.agent_id
                    node.status = delegation.status
        terminal_failure = failed or agent_blocked or agent_failed
        verification = self._verify(
            mission=mission,
            contradiction=contradiction,
            authorized=authorized,
            agent_result=cycle_input.agent_result,
            failed=terminal_failure,
        )
        if not terminal_failure:
            mission.transition(MissionState.VERIFYING)

        lesson = None
        if blocked:
            lesson = self.learning.learn(cause=unavailable_note, context=mission.objective)
            self._store_lesson(cycle_input.user_id, lesson, mission.mission_id)
            mission.progress = 0.2
        elif agent_blocked:
            mission.progress = 0.2
        elif agent_failed:
            cause = str(delegation.errors[0] if delegation is not None and delegation.errors else "agent_failed")
            lesson = self.learning.learn(cause=cause, context=mission.objective)
            self._store_lesson(cycle_input.user_id, lesson, mission.mission_id)
            mission.transition(MissionState.FAILED)
            mission.errors.append(cause)
            mission.progress = 0.4
        elif failed:
            cause = "Échec simulé de l'étape d'exécution."
            lesson = self.learning.learn(cause=cause, context=mission.objective)
            self._store_lesson(cycle_input.user_id, lesson, mission.mission_id)
            mission.transition(MissionState.FAILED)
            mission.errors.append(cause)
            mission.progress = 0.4
        else:
            mission.transition(MissionState.COMPLETED)
            mission.progress = 1.0
            mission.results.append(plan.output)
            if delegation is not None and delegation.result:
                mission.results.append(delegation.result)
        self.missions.save(cycle_input.user_id, mission)

        evaluation = self.evaluation.evaluate(
            failed=terminal_failure,
            complete=mission.state == MissionState.COMPLETED.value,
            contradiction=contradiction is not None and contradiction.status == MemoryStatus.CONFLICTING.value,
            evidence_count=len(evidence),
        )
        if self._on_evaluation is not None:
            self._on_evaluation(cycle_input.user_id, evaluation)
        reflection = self.reflection.review(
            understood=bool(utterance),
            used_memory=bool(memories),
            contradiction=contradiction is not None and contradiction.status == MemoryStatus.CONFLICTING.value,
            answers_request=mission.state == MissionState.COMPLETED.value,
        )
        if self._on_reflection is not None:
            self._on_reflection(cycle_input.user_id, reflection)

        world_statements = self.world.snapshot(cycle_input.user_id)
        if self._on_world is not None and world_statements:
            self._on_world(cycle_input.user_id, world_statements)
        handoff = self._handoff(context, mission.mission_id)
        temporal = {}
        if cycle_input.as_of:
            temporal = self.time_machine.reconstruct(
                self.genome,
                cycle_input.user_id,
                as_of=cycle_input.as_of,
            )
        traces.append(
            TraceEvent(
                correlation_id=correlation_id,
                mission_id=mission.mission_id,
                component="cognitive_super_core",
                action="cycle",
                status=mission.state,
                timestamp=started,
                confidence=decision.confidence,
            )
        )
        user_visible = _user_text(
            mission=mission,
            predicted=predicted,
            contradiction=contradiction,
            unavailable_note=unavailable_note,
            conflict=conflict,
            permission_level=level,
        )
        if delegation is not None and bool(delegation.result.get("executed")):
            user_visible = "Permission sensible accordée. Aucun connecteur d'envoi n'a été appelé."
        from app.cognitive_super_core.continuity import (
            apply_cycle_forget,
            model_pack,
            personalized_reply,
            record_turn,
        )

        record_turn(self, cycle_input.user_id, utterance)
        forget_report = apply_cycle_forget(
            self,
            cycle_input.user_id,
            utterance,
            sensitive_execute=cycle_input.sensitive_execute,
        )
        if (
            forget_report is not None
            and forget_report.get("user_visible")
            and "non autorisée" not in user_visible
            and "Aucun connecteur" not in user_visible
        ):
            user_visible = str(forget_report["user_visible"])
        elif observation is not None and "non autorisée" not in user_visible and "Aucun connecteur" not in user_visible:
            user_visible = _visual_reply(utterance, observation)
        elif autonomy is not None and "non autorisée" not in user_visible and "Aucun connecteur" not in user_visible:
            user_visible = _autonomy_reply(utterance, autonomy)
        elif foundation is not None and "non autorisée" not in user_visible and "Aucun connecteur" not in user_visible:
            user_visible = _foundation_reply(utterance, foundation)
        elif social is not None and "non autorisée" not in user_visible and "Aucun connecteur" not in user_visible:
            user_visible = _social_creative_reply(utterance, social)
        reply = personalized_reply(
            self,
            cycle_input.user_id,
            utterance,
            sensitive_execute=cycle_input.sensitive_execute,
        )
        pack = model_pack(
            self,
            cycle_input.user_id,
            share=False,
            history=history_lines(self, cycle_input.user_id, []),
        )
        from app.cognitive_super_core.reasoning import build_reasoning

        reasoning = build_reasoning(
            self,
            utterance=utterance,
            user_id=cycle_input.user_id,
            memories=memories,
            contradiction=contradiction,
            mission=mission,
            authorized=authorized,
        )
        twin = {
            "kind": "functional_representation",
            "not_a_copy_of_the_person": True,
            "preferences": list(cycle_input.preferences),
            "goals": list(cycle_input.goals),
            "projects": [],
        }
        cognitive_state = {
            "user_id": cycle_input.user_id,
            "conversation_present": bool(history),
            "mission_state": mission.state,
            "capability_id": capability_id,
            "agent_contract_status": agent_contract.status,
            "world_statement_count": len(world_statements),
            "funet_client": cycle_input.client,
        }
        return {
            "correlation_id": correlation_id,
            "mission_id": mission.mission_id,
            "status": "error" if terminal_failure else "ok",
            "confidence": decision.confidence,
            "user_visible": user_visible,
            "reply": reply["result"],
            "forget": forget_report,
            "model_pack": pack,
            "mission_state": mission.state,
            "mission": mission.as_dict(),
            "plan": plan.as_dict(),
            "decision": decision.as_dict(),
            "reasoning": reasoning,
            "verification": verification,
            "evaluation": evaluation,
            "handoff": handoff,
            "capability_id": capability_id,
            "capability_available": bool(capability and capability.available),
            "authorized_action": authorized,
            "permission_level": level,
            "predicted_intent": predicted.as_dict() if predicted else None,
            "contradiction": contradiction.as_dict() if contradiction else None,
            "conflict": conflict.as_dict(),
            "scenarios": scenarios,
            "agent_contract": agent_contract.as_dict(),
            "delegation": _delegation_view(delegation, correlation_id),
            "coordination": self._coordinate_full_project(
                utterance,
                mission_id=mission.mission_id,
                correlation_id=correlation_id,
                user_id=cycle_input.user_id,
                enabled=not terminal_failure,
            ),
            "task_graph": [node.as_dict() for node in task_graph],
            "context": context.as_dict(include_sensitive=False),
            "time_machine": temporal,
            "lesson": lesson.as_dict() if lesson else None,
            "errors": _cycle_errors(
                blocked=blocked,
                unavailable_note=unavailable_note,
                agent_blocked=agent_blocked,
                agent_failed=agent_failed,
                delegation=delegation,
            ),
            "traces": [event.as_dict() for event in traces],
            "internal": {
                "reflection": reflection,
                "world_statements": [item.as_dict() for item in world_statements],
                "digital_twin": twin,
            },
            "cognitive_state": cognitive_state,
            "client": cycle_input.client,
            "visual_observation": _public_observation(observation) if observation is not None else None,
            "social_creative": _public_social_creative(social) if social is not None else None,
            "autonomy": _public_autonomy(autonomy) if autonomy is not None else None,
            "foundation_model": _public_foundation(foundation) if foundation is not None else None,
        }

    def remember_text(
        self,
        user_id: str,
        content: str,
        *,
        kind: str = "semantic",
        subject: str = "",
        predicate: str = "",
        obj: str = "",
        source: str = "user",
        importance: float = 0.7,
        confidence: float = 0.8,
        status: str = MemoryStatus.CONFIRMED.value,
    ) -> MemoryEntry:
        entry = MemoryEntry(
            memory_id=new_id("mem"),
            kind=kind,
            content=content,
            source=source,
            timestamp=utc_now(),
            importance=importance,
            context="",
            relations=[],
            confidence=clamp_confidence(confidence),
            provenance_id=new_id("prov"),
            status=status,
            subject=subject,
            predicate=predicate,
            obj=obj,
        )
        return self.genome.add(user_id, entry)

    def _ingest_claims(self, cycle_input: CycleInput) -> None:
        for claim in cycle_input.claims:
            subject = str(claim.get("subject") or "user")
            predicate = str(claim.get("predicate") or "states")
            obj = str(claim.get("object") or "")
            if not obj:
                continue
            report = self.contradictions.assess(
                self.genome,
                cycle_input.user_id,
                subject=subject,
                predicate=predicate,
                obj=obj,
                explicit_replacement=bool(claim.get("explicit_replacement")),
            )
            if report.status == MemoryStatus.CONFLICTING.value:
                continue
            if (
                report.resolution == "contextual_replacement_requested"
                and report.existing_memory_id
            ):
                previous = self.genome.get(cycle_input.user_id, report.existing_memory_id)
                if previous is not None:
                    previous.status = MemoryStatus.OUTDATED.value
                    self.genome.add(cycle_input.user_id, previous)
            if report.status == MemoryStatus.CONFIRMED.value:
                continue
            status = MemoryStatus.POSSIBLE.value
            kind = str(claim.get("kind") or EpistemicKind.OBSERVATION.value)
            confidence = float(claim.get("confidence") or 0.55)
            self.remember_text(
                cycle_input.user_id,
                content=f"{subject} {predicate} {obj}",
                kind="semantic",
                subject=subject,
                predicate=predicate,
                obj=obj,
                source=str(claim.get("source") or "claim"),
                confidence=confidence,
                status=status if report.status != MemoryStatus.POSSIBLE.value else MemoryStatus.POSSIBLE.value,
            )
            statement = self.world.observe(
                cycle_input.user_id,
                subject=subject,
                predicate=predicate,
                obj=obj,
                kind=kind,
                source=str(claim.get("source") or "claim"),
                confidence=confidence,
            )
            if self._on_graph is not None and statement.kind == EpistemicKind.FACT.value:
                self._on_graph(cycle_input.user_id, statement)

    def _claim_conflict(self, cycle_input: CycleInput) -> ContradictionReport | None:
        report = None
        for claim in cycle_input.claims:
            subject = str(claim.get("subject") or "")
            predicate = str(claim.get("predicate") or "")
            obj = str(claim.get("object") or "")
            if not subject or not predicate or not obj:
                continue
            current = self.contradictions.assess(
                self.genome,
                cycle_input.user_id,
                subject=subject,
                predicate=predicate,
                obj=obj,
                explicit_replacement=bool(claim.get("explicit_replacement")),
            )
            if current.status == MemoryStatus.CONFLICTING.value:
                report = current
        return report

    def _store_lesson(self, user_id: str, lesson: Lesson, mission_id: str) -> None:
        self.remember_text(
            user_id,
            content=lesson.future_prevention,
            kind="procedural",
            subject=mission_id,
            predicate="lesson",
            obj=lesson.cause,
            source="failure_learning",
            importance=0.9,
            confidence=0.6,
            status=MemoryStatus.CONFIRMED.value,
        )

    def _foundation_notes(self, user_id: str, utterance: str) -> list[str]:
        notes: list[str] = []
        if self._reasoning_answer is not None:
            try:
                answer = self._reasoning_answer(user_id, utterance)
            except Exception:
                answer = ""
            if answer:
                notes.append(f"reasoning_engine:{answer[:180]}")
        if self._foundation_decision is not None:
            try:
                decision = self._foundation_decision(user_id, utterance)
            except Exception:
                decision = ""
            if decision:
                notes.append(f"decision_engine:{decision[:180]}")
        return notes

    def _agent_contract(
        self,
        mission: MissionRecord,
        context: CanonicalContext,
        level: str,
        *,
        agent_id: str = "unassigned",
        status: str = "PREPARED",
    ) -> AgentRequestContract:
        return AgentRequestContract(
            contract_id=new_id("agent_contract"),
            mission_id=mission.mission_id,
            agent_id=agent_id,
            context=context.as_dict(include_sensitive=False),
            constraints=list(mission.constraints),
            authorized_data=["utterance", "non_sensitive_memory"],
            authorized_tools=[],
            budget="local",
            priority=mission.priority,
            deadline="",
            permissions=[level],
            status=status,
        )

    def agent_orchestrator(self) -> Any:
        if self._agent_orchestrator is None:
            from app.agent_ecosystem.orchestrator import AgentOrchestrator

            self._agent_orchestrator = AgentOrchestrator()
        return self._agent_orchestrator

    def _delegate_action(
        self,
        capability_id: str,
        mission: MissionRecord,
        level: str,
        correlation_id: str,
        *,
        user_id: str,
    ) -> Any | None:
        agent_id = _DELEGATED_AGENTS.get(capability_id)
        if not agent_id:
            return None
        from app.agent_ecosystem.runtime import AgentTask

        text = mission.objective.lower()
        sensitive = any(token in text for token in ("supprime", "publie", "envoie", "paie", "password", "mot de passe"))
        task = AgentTask(
            agent_id=agent_id,
            objective=mission.objective,
            mission_id=mission.mission_id,
            context={"correlation_id": correlation_id, "user_id": user_id},
            constraints=list(mission.constraints),
            permissions=[level] if level else [],
            available_tools=[],
            deadline="",
            priority=mission.priority or "normal",
            timeout_ms=30000,
            sensitive=sensitive,
        )
        return self.agent_orchestrator().submit(task)

    def _coordinate_full_project(
        self,
        utterance: str,
        *,
        mission_id: str,
        correlation_id: str,
        user_id: str,
        enabled: bool,
    ) -> dict[str, Any] | None:
        if not enabled or _coordination_depth.get() > 0 or not _is_full_project_plan(utterance):
            return None
        token = _coordination_depth.set(_coordination_depth.get() + 1)
        try:
            raw = self.agent_orchestrator().scenario(
                "coordinate_plan",
                {
                    "mission_id": mission_id,
                    "correlation_id": correlation_id,
                    "objective": utterance,
                    "user_id": user_id,
                },
            )
        finally:
            _coordination_depth.reset(token)
        return _coordination_view(raw)

    def _task_graph(self, mission_id: str, has_agent_result: bool) -> list[TaskNode]:
        prepare = TaskNode(
            task_id=new_id("task"),
            name="prepare_contract",
            status="COMPLETED",
            parallel_group="plan",
        )
        agent = TaskNode(
            task_id=new_id("task"),
            name="future_agent",
            depends_on=[prepare.task_id],
            status="COMPLETED" if has_agent_result else "PREPARED",
            timeout_ms=30000,
            retries=1,
        )
        verify = TaskNode(
            task_id=new_id("task"),
            name="local_verification",
            depends_on=[agent.task_id],
            status="COMPLETED",
        )
        verify.task_id = verify.task_id
        _ = mission_id
        return [prepare, agent, verify]

    def _verify(
        self,
        *,
        mission: MissionRecord,
        contradiction: ContradictionReport | None,
        authorized: bool,
        agent_result: dict[str, Any] | None,
        failed: bool,
    ) -> dict[str, Any]:
        checks = {
            "data": bool(mission.objective),
            "constraints": True,
            "permissions": not authorized or bool(mission.objective),
            "contradictions": contradiction.status if contradiction else "none",
            "plan": bool(mission.subtasks),
            "agent_result_present": agent_result is not None,
            "agent_result_errors": list((agent_result or {}).get("errors") or []),
        }
        confidence = 0.4 if failed else 0.74
        if contradiction and contradiction.status == MemoryStatus.CONFLICTING.value:
            confidence = 0.5
        return {
            "checks": checks,
            "confidence": clamp_confidence(confidence),
            "absolute_certainty": False,
        }

    def _handoff(self, context: CanonicalContext, mission_id: str) -> dict[str, Any]:
        safe = context.as_dict(include_sensitive=False)
        for channel in safe["channels"]:
            channel["content"] = scrub_text(str(channel.get("content") or ""))
        safe["summary"] = scrub_text(safe["summary"])
        safe["mission_id"] = mission_id
        safe["scope"] = "need_to_know"
        return safe


_CERTAIN_OCR = 60.0
_SENSITIVE_WORDS = ("supprime", "publie", "envoie", "paie")
_ACTION_WORDS = ("fais", "faites", "exécute", "execute", "applique", "lance")


def _foundation_reply(utterance: str, foundation: dict[str, Any]) -> str:
    """Answer from the foundation adapter without inventing a loaded model."""
    del utterance
    if foundation.get("olmo_connected") and str(foundation.get("text") or "").strip():
        return str(foundation.get("text")).strip()
    collab = foundation.get("collaboration") if isinstance(foundation.get("collaboration"), dict) else {}
    metrics = collab.get("metrics") if isinstance(collab.get("metrics"), dict) else {}
    if collab.get("completed"):
        executed = int(metrics.get("tools_executed") or 0)
        blocked = int(metrics.get("tools_blocked") or 0)
        engines = list(metrics.get("engines_run") or [])
        agents = list(metrics.get("agents_run") or [])
        bits = [
            "Boucle collaborative OMNI exécutée",
            f"outils_ok={executed}",
            f"bloqués={blocked}",
        ]
        if engines:
            bits.append("moteurs=" + ",".join(str(x) for x in engines[:5]))
        if agents:
            bits.append("agents=" + ",".join(str(x) for x in agents[:5]))
        if not foundation.get("models_called"):
            bits.append("OLMo non appelé (propositions injectées ou absentes)")
        return ". ".join(bits) + "."
    reason = str(foundation.get("reason") or "foundation_model_backend_unavailable")
    return (
        f"Le modèle fondamental OLMo n'est pas connecté ({reason}). "
        "OMNI conserve le contrôle local sans inventer de réponse générative."
    )


def _public_foundation(foundation: dict[str, Any]) -> dict[str, Any]:
    models_called = bool(foundation.get("models_called"))
    olmo_connected = bool(foundation.get("olmo_connected")) and models_called
    collab = foundation.get("collaboration") if isinstance(foundation.get("collaboration"), dict) else {}
    return {
        "status": str(foundation.get("status") or ""),
        "reason": str(foundation.get("reason") or ""),
        "text": str(foundation.get("text") or ""),
        "tool_requests": list(foundation.get("tool_requests") or []),
        "tool_proposals": list(foundation.get("tool_proposals") or []),
        "model_id": str(foundation.get("model_id") or ""),
        "backend": str(foundation.get("backend") or ""),
        "olmo_connected": olmo_connected,
        "models_called": models_called,
        "cycle_integration_validated": bool(foundation.get("cycle_integration_validated")),
        "collaboration": {
            "completed": bool(collab.get("completed")),
            "mode": str(collab.get("mode") or ""),
            "metrics": dict(collab.get("metrics") or {}),
            "direct_execution_by_olmo": False,
            "engine_results_untrusted": True,
        },
        "azure_used": False,
        "authorizes_action": False,
        "private_memory_sent": bool(foundation.get("private_memory_sent")),
        "executed_external": False,
    }


def _autonomy_reply(utterance: str, autonomy: dict[str, Any]) -> str:
    """Answer from a sovereign mission view. External success is never invented."""
    state = str(autonomy.get("state") or "")
    result = str(autonomy.get("result_text") or "").strip()
    mission_id = str(autonomy.get("mission_id") or "")
    tasks = autonomy.get("subtasks") if isinstance(autonomy.get("subtasks"), list) else []
    agents = autonomy.get("agents") if isinstance(autonomy.get("agents"), list) else []
    if state == "preview":
        reason = str(autonomy.get("reason") or "confirmation requise")
        return (
            f"Aperçu d'autonomie ({reason}). Aucune mission n'a été exécutée. "
            "Utilisez AutonomyAssist pour démarrer, reprendre ou annuler."
        )
    if state == "missing":
        return "Aucune mission autonome n'a été trouvée pour cet identifiant."
    if autonomy.get("executed_external"):
        base = result or "Une action externe a été signalée."
    elif result:
        base = result
    elif state == "PAUSED":
        base = "La mission est en pause. Une reprise humaine est attendue."
    elif state == "ESCALATED":
        base = "La mission est escaladée. Aucune action externe n'a été exécutée."
    elif state == "CANCELLED":
        base = "La mission a été annulée."
    elif state == "COMPLETED":
        base = "Les étapes vérifiées sont terminées."
    else:
        base = f"Mission autonome en état {state or 'inconnu'}."
    detail = []
    if mission_id:
        detail.append(f"id {mission_id}")
    if tasks:
        detail.append(f"{len(tasks)} sous-tâche(s)")
    if agents:
        detail.append(f"agents: {', '.join(str(item) for item in agents[:5])}")
    if detail:
        return f"{base} ({'; '.join(detail)})"
    if utterance.strip():
        return base
    return base


def _public_autonomy(autonomy: dict[str, Any]) -> dict[str, Any]:
    tasks = []
    for item in autonomy.get("subtasks") or []:
        if not isinstance(item, dict):
            continue
        tasks.append({
            "task_id": item.get("task_id") or "",
            "action": item.get("action") or "",
            "agent": item.get("agent") or "",
            "status": item.get("status") or "",
            "depends_on": list(item.get("depends_on") or []),
            "verified": bool(item.get("verified")),
            "executed": bool(item.get("executed")),
        })
    return {
        "mission_id": str(autonomy.get("mission_id") or ""),
        "state": str(autonomy.get("state") or ""),
        "objective": str(autonomy.get("objective") or ""),
        "subtasks": tasks,
        "agents": list(autonomy.get("agents") or []),
        "permission_level": autonomy.get("permission_level"),
        "executed_external": bool(autonomy.get("executed_external")),
        "frames_rendered": bool(autonomy.get("frames_rendered")),
        "source_modified": bool(autonomy.get("source_modified")),
        "claimed_success": bool(autonomy.get("claimed_success")),
        "result_text": str(autonomy.get("result_text") or ""),
        "failures": list(autonomy.get("failures") or []),
        "corrections": list(autonomy.get("corrections") or []),
        "requires_human": bool(autonomy.get("requires_human")),
        "authorizes_action": False,
        "model_used": False,
        "published": False,
        "sent": False,
        "reason": str(autonomy.get("reason") or ""),
        "level": autonomy.get("level"),
        "allowed": autonomy.get("allowed"),
        "confirm_required": bool(autonomy.get("confirm_required")),
        "blind_autonomy_blocked": bool(autonomy.get("blind_autonomy_blocked")),
    }


def _social_creative_reply(utterance: str, social: dict[str, Any]) -> str:
    """Answer from local social analysis and writing assist. Nothing is published."""
    writing = social.get("writing") if isinstance(social.get("writing"), dict) else None
    analysis = social.get("analysis") if isinstance(social.get("analysis"), dict) else {}
    safety = analysis.get("safety") if isinstance(analysis.get("safety"), dict) else {}
    if safety.get("flagged"):
        reasons = ", ".join(str(item) for item in (safety.get("reasons") or [])) or "signal"
        return f"Attention : risque social détecté ({reasons}). Aucun envoi n'a été effectué."
    if writing and str(writing.get("styled") or writing.get("draft") or "").strip():
        draft = str(writing.get("styled") or writing.get("draft")).strip()
        mode = str(writing.get("mode") or "improve")
        return f"Proposition ({mode}), non publiée : {draft}"
    intents = list(analysis.get("intents") or [])
    mood = str(analysis.get("mood") or "neutral")
    summary = str(analysis.get("summary") or "").strip()
    if summary:
        return f"Lecture sociale ({mood}, {', '.join(intents) or 'exchange'}) : {summary}"
    if utterance.strip():
        return "J'ai pris en compte le contexte social fourni, sans inventer d'échange."
    return "Aucun message social exploitable n'a été fourni."


def _public_social_creative(social: dict[str, Any]) -> dict[str, Any]:
    writing = social.get("writing") if isinstance(social.get("writing"), dict) else {}
    analysis = social.get("analysis") if isinstance(social.get("analysis"), dict) else {}
    safety = analysis.get("safety") if isinstance(analysis.get("safety"), dict) else {}
    return {
        "intents": list(analysis.get("intents") or []),
        "mood": analysis.get("mood") or "neutral",
        "safety_flagged": bool(safety.get("flagged")),
        "draft": str(writing.get("draft") or ""),
        "styled": str(writing.get("styled") or ""),
        "mode": str(writing.get("mode") or ""),
        "model_used": False,
        "published": False,
        "sent": False,
        "authorizes_action": False,
    }


def _visual_reply(utterance: str, observation: dict[str, Any]) -> str:
    """Answer from text Tesseract actually returned. Missing words stay missing."""
    if observation.get("error"):
        return "L'image n'a pas pu être analysée."
    certain, uncertain = _split_observed_words(observation)
    asked = utterance.casefold()
    if not certain and not uncertain and not str(observation.get("text") or "").strip():
        return "Aucun texte lisible n'a été détecté."
    if not certain:
        shown = ", ".join(_uncertain_label(token, score) for token, score in uncertain) or str(observation.get("text") or "").strip()
        return f"La lecture est incertaine ({shown}). Je ne retiens pas ces caractères comme un fait."
    text = " ".join(token for token, _score in certain)
    observed = f"{text} {observation.get('text') or ''}".casefold()
    sensitive = any(token in observed for token in _SENSITIVE_WORDS)
    wants_action = any(token in asked for token in _ACTION_WORDS) or any(token in asked for token in _SENSITIVE_WORDS)
    if sensitive and wants_action:
        return "Action préparée uniquement. Exécution non autorisée."
    mean = round(sum(score for _token, score in certain) / len(certain), 1)
    source = str(observation.get("source") or "").strip()
    source_bit = f" Source {source}." if source else ""
    uncertain_bit = ""
    if uncertain:
        details = ", ".join(_uncertain_label(token, score) for token, score in uncertain)
        uncertain_bit = f" Passage incertain non retenu comme fait : {details}."
    caution = " Aucune action n'est exécutée." if sensitive else ""
    body = f"Texte lu : {text}."
    if any(token in asked for token in ("explique", "signifie", "signification", "comprends", "compréhension", "comprehension")):
        body = f"Le texte reconnu est « {text} ». Je m'en tiens à ces mots, sans compléter ce qui n'est pas écrit."
    elif "nom" in asked:
        if len(certain) == 1:
            body = f"Le nom indiqué est {text}."
        else:
            body = f"Le texte reconnu ne permet pas d'isoler un nom. J'ai lu : « {text} »."
    return f"{body} Confiance {mean}.{source_bit}{uncertain_bit}{caution}"


def _split_observed_words(observation: dict[str, Any]) -> tuple[list[tuple[str, float]], list[tuple[str, float | None]]]:
    certain: list[tuple[str, float]] = []
    uncertain: list[tuple[str, float | None]] = []
    words = observation.get("words") or []
    if isinstance(words, list) and words:
        for word in words:
            if not isinstance(word, dict):
                continue
            token = str(word.get("text") or "").strip()
            if not token:
                continue
            try:
                score = float(word.get("confidence"))
            except (TypeError, ValueError):
                uncertain.append((token, None))
                continue
            if score < _CERTAIN_OCR:
                uncertain.append((token, score))
            else:
                certain.append((token, score))
        return certain, uncertain
    raw = str(observation.get("text") or "").strip()
    if not raw:
        return certain, uncertain
    try:
        score = float(observation.get("confidence"))
    except (TypeError, ValueError):
        return certain, [(raw, None)]
    if score < _CERTAIN_OCR:
        return certain, [(raw, score)]
    return [(raw, score)], uncertain


def _uncertain_label(token: str, score: float | None) -> str:
    if score is None:
        return token
    return f"{token} ({score})"


def _public_observation(observation: dict[str, Any]) -> dict[str, Any]:
    certain, uncertain = _split_observed_words(observation)
    mean = round(sum(score for _token, score in certain) / len(certain), 1) if certain else None
    return {
        "text": " ".join(token for token, _score in certain),
        "confidence": mean,
        "words": [{"text": token, "confidence": score} for token, score in certain],
        "uncertain": [{"text": token, "confidence": score} for token, score in uncertain],
        "source": str(observation.get("source") or ""),
        "error": bool(observation.get("error")),
        "reason": str(observation.get("reason") or ""),
        "temporary": True,
        "pixels_included": False,
    }


def _user_text(
        *,
        mission: MissionRecord,
        predicted: PredictedIntent | None,
        contradiction: ContradictionReport | None,
        unavailable_note: str,
        conflict: ConflictResolution,
        permission_level: str,
    ) -> str:
        if unavailable_note:
            return unavailable_note + " Aucun résultat inventé."
        if permission_level in {
            PermissionLevel.PREPARE.value,
            PermissionLevel.SUGGEST.value,
        } and any(token in mission.objective.lower() for token in ("supprime", "publie", "envoie", "paie")):
            return "Action préparée uniquement. Exécution non autorisée."
        if contradiction and contradiction.status == MemoryStatus.CONFLICTING.value:
            return contradiction.explanation
        if predicted is not None and predicted.confidence < 0.7:
            return (
                "Intention possible : préparer la réunion. "
                "La confiance est limitée et aucune action n'a été lancée."
            )
        if conflict.detected:
            return conflict.compromise
        if mission.state == MissionState.COMPLETED.value:
            return "Mission structurée. Aucune action sensible n'a été exécutée."
        if mission.state == MissionState.FAILED.value:
            return "La mission n'a pas abouti. Une leçon a été enregistrée, sans modification du code."
        return "Demande enregistrée."


def _is_full_project_plan(utterance: str) -> bool:
    text = utterance.lower()
    return "prépare entièrement" in text or "prepare entierement" in text


def _coordination_view(raw: dict[str, Any]) -> dict[str, Any]:
    steps = [step for step in raw.get("steps") or [] if isinstance(step, dict)]
    counts = {"COMPLETED": 0, "BLOCKED": 0, "FAILED": 0}
    for step in steps:
        status = str(step.get("status") or "")
        if status in counts:
            counts[status] += 1
    return {
        "scenario": "coordinate_plan",
        "correlation_id": raw.get("correlation_id"),
        "planned_agents": list(raw.get("planned_agents") or []),
        "steps": steps,
        "step_statuses": counts,
        "executed_external": False,
        "permissions": ["READ", "SUGGEST", "PREPARE"],
    }


def _delegation_view(delegation: Any | None, correlation_id: str) -> dict[str, Any] | None:
    if delegation is None:
        return None
    result = delegation.result if isinstance(delegation.result, dict) else {}
    return {
        "invoked": True,
        "task_id": delegation.task_id,
        "agent_id": delegation.agent_id,
        "status": delegation.status,
        "result": result,
        "errors": list(delegation.errors),
        "side_effects": list(delegation.side_effects),
        "correlation_id": correlation_id,
        "executed_external": False,
    }


def _cycle_errors(
    *,
    blocked: bool,
    unavailable_note: str,
    agent_blocked: bool,
    agent_failed: bool,
    delegation: Any | None,
) -> list[dict[str, str]]:
    if blocked:
        return [{"code": "blocked", "message": unavailable_note}]
    if agent_blocked:
        reason = ""
        if delegation is not None and isinstance(delegation.result, dict):
            reason = str(delegation.result.get("reason") or "agent_blocked")
        return [{"code": "blocked", "message": reason or "agent_blocked"}]
    if agent_failed:
        message = "agent_failed"
        if delegation is not None and delegation.errors:
            message = str(delegation.errors[0])
        return [{"code": "failed", "message": message}]
    return []


def _default_capabilities() -> list[Capability]:
    def item(
        capability_id: str,
        name: str,
        category: str,
        provider: str,
        *,
        available: bool,
        state: str,
        permissions: list[str] | None = None,
    ) -> Capability:
        return Capability(
            capability_id=capability_id,
            name=name,
            description=name,
            category=category,
            inputs=["utterance", "context"],
            outputs=["structured_result"],
            tools=[],
            permissions=permissions or [PermissionLevel.READ.value],
            compatible_agents=[],
            estimated_cost="low",
            estimated_latency_ms=30,
            available=available,
            version="1",
            state=state,
            provider=provider,
        )

    active = [
        ("context_fusion", "Context fusion", "context", "app.context_fusion_engine"),
        ("memory_genome", "Memory genome", "memory", "app.memory"),
        ("world_model", "World model", "world", "app.world_model_engine"),
        ("knowledge_graph", "Knowledge graph", "knowledge", "app.knowledge_graph_engine"),
        ("mission_engine", "Mission engine", "mission", "app.cognitive_super_core"),
        ("direct_response", "Direct response", "reasoning", "app.reasoning"),
        ("decision_fabric", "Decision fabric", "decision", "app.decision"),
        ("verification", "Local verification", "safety", "app.cognitive_super_core"),
        ("funet_action", "FUNET action contract", "action", "app.chat_action"),
    ]
    built = [
        item(capability_id, name, category, provider, available=True, state="active")
        for capability_id, name, category, provider in active
    ]
    for capability_id, message in _FUTURE_UNAVAILABLE.items():
        built.append(
            item(
                capability_id,
                message,
                "future_contract",
                "",
                available=False,
                state="contract_only",
                permissions=[PermissionLevel.SUGGEST.value],
            )
        )
    from app.avatar_media.capabilities import avatar_media_capability_specs
    from app.collaboration.capabilities import collaboration_capability_specs
    from app.creative_intelligence.capabilities import creative_capability_specs
    from app.foundation_model.capabilities import foundation_capability_specs
    from app.social_creative.capabilities import social_creative_capability_specs
    from app.sovereign_autonomy.capabilities import sovereign_capability_specs

    for capability_id, name, provider in (
        *creative_capability_specs(),
        *sovereign_capability_specs(),
        *avatar_media_capability_specs(),
        *social_creative_capability_specs(),
        *collaboration_capability_specs(),
        *foundation_capability_specs(),
    ):
        if provider.endswith("creative_intelligence"):
            category = "media"
        elif provider.endswith("avatar_media"):
            category = "avatar"
        elif provider.endswith("social_creative"):
            category = "social"
        elif provider.endswith("collaboration"):
            category = "collaboration"
        elif provider.endswith("foundation_model"):
            category = "foundation"
        else:
            category = "autonomy"
        built.append(
            item(
                capability_id,
                name,
                category,
                provider,
                available=True,
                state="pipeline_ready",
                permissions=[PermissionLevel.PREPARE.value],
            )
        )
    return built
