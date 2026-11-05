"""Context, world model, mission, compilation, and simulation."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.cognitive_super_core.contracts import (
    EpistemicKind,
    MissionState,
    clamp_confidence,
    new_id,
    utc_now,
)
from app.cognitive_super_core.memory_layer import MemoryEntry, MemoryGenome

_COMPLEX = (
    "prépare",
    "prepare",
    "entièrement",
    "entierement",
    "plan",
    "mission",
    "analyse",
)
_SENSITIVE = (
    "supprime",
    "delete",
    "paie",
    "paye",
    "pay ",
    "envoie",
    "publie",
    "publish",
    "mot de passe",
    "password",
)
_SPEED = ("rapid", "vite", "quick", "fast", "rapidement")
_ACCURACY = ("précis", "precis", "exact", "qualité", "qualite", "fiable")
_PRIVACY = ("confidentiel", "privacy", "privé", "prive", "secret")


@dataclass
class ContextChannel:
    name: str
    content: str
    weight: float
    timestamp: str
    source: str
    uncertain: bool = False
    missing: bool = False
    sensitive: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "content": self.content,
            "weight": round(self.weight, 3),
            "timestamp": self.timestamp,
            "source": self.source,
            "uncertain": self.uncertain,
            "missing": self.missing,
            "sensitive": self.sensitive,
            "priority": "high" if self.weight >= 0.6 else "normal",
        }


@dataclass
class CanonicalContext:
    context_id: str
    utterance: str
    channels: list[ContextChannel]
    gaps: list[str]
    summary: str
    confidence: float

    def as_dict(self, *, include_sensitive: bool = False) -> dict[str, Any]:
        channels = [
            channel.as_dict()
            for channel in self.channels
            if include_sensitive or not channel.sensitive
        ]
        return {
            "context_id": self.context_id,
            "utterance": self.utterance,
            "channels": channels,
            "gaps": list(self.gaps),
            "summary": self.summary,
            "confidence": self.confidence,
        }


class ContextFusionLayer:
    def fuse(
        self,
        *,
        utterance: str,
        history: list[str],
        goals: list[str],
        tasks: list[str],
        preferences: list[str],
        memories: list[MemoryEntry],
        signals: dict[str, Any],
    ) -> CanonicalContext:
        now = utc_now()
        channels: list[ContextChannel] = [
            ContextChannel(
                name="utterance",
                content=utterance.strip(),
                weight=1.0,
                timestamp=now,
                source="user",
                missing=not utterance.strip(),
            )
        ]
        if history:
            channels.append(
                ContextChannel(
                    name="history",
                    content=" | ".join(history[-5:]),
                    weight=0.55,
                    timestamp=now,
                    source="conversation",
                    uncertain=True,
                )
            )
        else:
            channels.append(
                ContextChannel(
                    name="history",
                    content="",
                    weight=0.1,
                    timestamp=now,
                    source="conversation",
                    missing=True,
                    uncertain=True,
                )
            )
        if goals:
            channels.append(
                ContextChannel(
                    name="goals",
                    content="; ".join(goals),
                    weight=0.8,
                    timestamp=now,
                    source="goals",
                )
            )
        if tasks:
            channels.append(
                ContextChannel(
                    name="tasks",
                    content="; ".join(tasks),
                    weight=0.5,
                    timestamp=now,
                    source="tasks",
                )
            )
        if preferences:
            channels.append(
                ContextChannel(
                    name="preferences",
                    content="; ".join(preferences),
                    weight=0.7,
                    timestamp=now,
                    source="explicit_preference",
                )
            )
        for entry in memories:
            channels.append(
                ContextChannel(
                    name="memory",
                    content=entry.content,
                    weight=min(0.9, 0.4 + entry.importance),
                    timestamp=entry.timestamp,
                    source=entry.source,
                    uncertain=entry.status != "CONFIRMED",
                    sensitive=entry.sensitive,
                )
            )
        for key, value in signals.items():
            text = _stringify(value)
            channels.append(
                ContextChannel(
                    name=str(key),
                    content=text,
                    weight=0.45,
                    timestamp=now,
                    source="signal",
                    sensitive=_looks_sensitive(str(key), text),
                    uncertain=True,
                )
            )
        gaps = [channel.name for channel in channels if channel.missing]
        if not memories:
            gaps.append("long_term_memory")
        summary_bits = [utterance.strip()] if utterance.strip() else []
        summary_bits.extend(entry.content for entry in memories[:3])
        summary = " ".join(bit for bit in summary_bits if bit).strip() or "Contexte incomplet."
        known = [channel for channel in channels if channel.content and not channel.missing]
        confidence = clamp_confidence(0.35 + 0.1 * min(len(known), 5))
        return CanonicalContext(
            context_id=new_id("ctx"),
            utterance=utterance.strip(),
            channels=channels,
            gaps=gaps,
            summary=summary,
            confidence=confidence,
        )


@dataclass
class WorldStatement:
    statement_id: str
    kind: str
    subject: str
    predicate: str
    obj: str
    source: str
    timestamp: str
    confidence: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "statement_id": self.statement_id,
            "kind": self.kind,
            "subject": self.subject,
            "predicate": self.predicate,
            "object": self.obj,
            "source": self.source,
            "timestamp": self.timestamp,
            "confidence": self.confidence,
            "is_fact": self.kind == EpistemicKind.FACT.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "WorldStatement":
        return cls(
            statement_id=str(data.get("statement_id") or ""),
            kind=str(data.get("kind") or EpistemicKind.HYPOTHESIS.value),
            subject=str(data.get("subject") or ""),
            predicate=str(data.get("predicate") or ""),
            obj=str(data.get("object") or data.get("obj") or ""),
            source=str(data.get("source") or ""),
            timestamp=str(data.get("timestamp") or ""),
            confidence=float(data.get("confidence") or 0.0),
        )


_WORLD_KEY = "cognitive_super_core.world"


class WorldModelLayer:
    def __init__(self, port: Any | None = None) -> None:
        self._statements: dict[str, list[WorldStatement]] = {}
        self._loaded: set[str] = set()
        self._port = port

    def attach_port(self, port: Any) -> None:
        self._port = port
        self._loaded.clear()

    def observe(
        self,
        user_id: str,
        *,
        subject: str,
        predicate: str,
        obj: str,
        kind: str,
        source: str,
        confidence: float,
    ) -> WorldStatement:
        if kind not in {item.value for item in EpistemicKind}:
            kind = EpistemicKind.HYPOTHESIS.value
        if kind == EpistemicKind.FACT.value and confidence < 0.8:
            kind = EpistemicKind.HYPOTHESIS.value
        statement = WorldStatement(
            statement_id=new_id("world"),
            kind=kind,
            subject=subject.strip(),
            predicate=predicate.strip(),
            obj=obj.strip(),
            source=source,
            timestamp=utc_now(),
            confidence=clamp_confidence(confidence),
        )
        self._load(user_id)
        self._statements.setdefault(user_id, []).append(statement)
        self._persist(user_id)
        return statement

    def snapshot(self, user_id: str) -> list[WorldStatement]:
        self._load(user_id)
        return list(self._statements.get(user_id, []))

    def forget_content(self, user_id: str, content: str) -> bool:
        if not content:
            return True
        self._load(user_id)
        kept = [
            item
            for item in self._statements.get(user_id, [])
            if content not in f"{item.subject} {item.predicate} {item.obj} {item.source}"
        ]
        self._statements[user_id] = kept
        self._loaded.add(user_id)
        self._persist(user_id)
        return all(content not in f"{item.subject} {item.predicate} {item.obj}" for item in kept)

    def forget_user(self, user_id: str) -> int:
        self._load(user_id)
        removed = len(self._statements.get(user_id, []))
        self._statements[user_id] = []
        self._loaded.add(user_id)
        self._persist(user_id)
        return removed

    def _load(self, user_id: str) -> None:
        if user_id in self._loaded or self._port is None:
            self._loaded.add(user_id)
            return
        raw = self._port.recall(user_id, _WORLD_KEY)
        loaded: list[WorldStatement] = []
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    loaded.append(WorldStatement.from_dict(item))
        self._statements[user_id] = loaded
        self._loaded.add(user_id)

    def _persist(self, user_id: str) -> None:
        if self._port is None:
            return
        rows = [item.as_dict() for item in self._statements.get(user_id, []) if item.subject or item.obj]
        if rows:
            self._port.remember(user_id, _WORLD_KEY, rows)
            return
        forget = getattr(self._port, "forget_key", None)
        if callable(forget):
            forget(user_id, _WORLD_KEY)
        else:
            self._port.remember(user_id, _WORLD_KEY, [])


@dataclass
class MissionRecord:
    mission_id: str
    objective: str
    priority: str
    constraints: list[str]
    state: str
    subtasks: list[str]
    dependencies: list[str]
    progress: float
    results: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    history: list[dict[str, str]] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""

    def transition(self, state: MissionState) -> None:
        self.state = state.value
        self.updated_at = utc_now()
        self.history.append({"state": self.state, "timestamp": self.updated_at})

    def as_dict(self) -> dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "objective": self.objective,
            "priority": self.priority,
            "constraints": list(self.constraints),
            "state": self.state,
            "subtasks": list(self.subtasks),
            "dependencies": list(self.dependencies),
            "progress": self.progress,
            "results": list(self.results),
            "errors": list(self.errors),
            "history": list(self.history),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class MissionEngine:
    def __init__(self, genome: MemoryGenome) -> None:
        self._genome = genome
        self._active: dict[str, MissionRecord] = {}

    def create(
        self,
        user_id: str,
        objective: str,
        *,
        constraints: list[str] | None = None,
        priority: str = "normal",
    ) -> MissionRecord:
        now = utc_now()
        mission = MissionRecord(
            mission_id=new_id("mission"),
            objective=objective.strip(),
            priority=priority,
            constraints=list(constraints or []),
            state=MissionState.CREATED.value,
            subtasks=_decompose(objective),
            dependencies=["context", "memory"],
            progress=0.0,
            created_at=now,
            updated_at=now,
            history=[{"state": MissionState.CREATED.value, "timestamp": now}],
        )
        self._active[mission.mission_id] = mission
        self._genome.save_mission(user_id, mission.mission_id, mission.as_dict())
        return mission

    def get(self, user_id: str, mission_id: str) -> MissionRecord | None:
        mission = self._active.get(mission_id)
        if mission is not None:
            return mission
        raw = self._genome.load_mission(user_id, mission_id)
        if raw is None:
            return None
        mission = MissionRecord(
            mission_id=str(raw["mission_id"]),
            objective=str(raw.get("objective") or ""),
            priority=str(raw.get("priority") or "normal"),
            constraints=list(raw.get("constraints") or []),
            state=str(raw.get("state") or MissionState.CREATED.value),
            subtasks=list(raw.get("subtasks") or []),
            dependencies=list(raw.get("dependencies") or []),
            progress=float(raw.get("progress") or 0.0),
            results=list(raw.get("results") or []),
            errors=list(raw.get("errors") or []),
            history=list(raw.get("history") or []),
            created_at=str(raw.get("created_at") or ""),
            updated_at=str(raw.get("updated_at") or ""),
        )
        self._active[mission.mission_id] = mission
        return mission

    def save(self, user_id: str, mission: MissionRecord) -> None:
        self._active[mission.mission_id] = mission
        self._genome.save_mission(user_id, mission.mission_id, mission.as_dict())

    def cancel(self, user_id: str, mission_id: str) -> MissionRecord | None:
        mission = self.get(user_id, mission_id)
        if mission is None or mission.state in {
            MissionState.COMPLETED.value,
            MissionState.CANCELLED.value,
        }:
            return mission
        mission.transition(MissionState.CANCELLED)
        mission.progress = mission.progress
        self.save(user_id, mission)
        return mission

    def pause(self, user_id: str, mission_id: str) -> MissionRecord | None:
        mission = self.get(user_id, mission_id)
        if mission is None or mission.state != MissionState.RUNNING.value:
            return mission
        mission.transition(MissionState.WAITING)
        self.save(user_id, mission)
        return mission

    def resume(self, user_id: str, mission_id: str) -> MissionRecord | None:
        mission = self.get(user_id, mission_id)
        if mission is None or mission.state != MissionState.WAITING.value:
            return mission
        mission.transition(MissionState.RUNNING)
        self.save(user_id, mission)
        return mission


@dataclass
class CompiledPlan:
    plan_id: str
    intent: str
    goal: str
    constraints: list[str]
    required_capabilities: list[str]
    tools: list[str]
    agents: list[str]
    steps: list[str]
    verification: list[str]
    output: str
    permission_ceiling: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "intent": self.intent,
            "goal": self.goal,
            "constraints": list(self.constraints),
            "required_capabilities": list(self.required_capabilities),
            "tools": list(self.tools),
            "agents": list(self.agents),
            "steps": list(self.steps),
            "verification": list(self.verification),
            "output": self.output,
            "permission_ceiling": self.permission_ceiling,
        }


class CognitiveCompiler:
    def compile(self, mission: MissionRecord, route_capability: str) -> CompiledPlan:
        sensitive = _looks_sensitive("utterance", mission.objective)
        return CompiledPlan(
            plan_id=new_id("plan"),
            intent=mission.objective,
            goal=mission.objective,
            constraints=list(mission.constraints),
            required_capabilities=[
                "context_fusion",
                "memory_genome",
                "world_model",
                route_capability,
                "decision_fabric",
                "verification",
            ],
            tools=[],
            agents=[],
            steps=list(mission.subtasks),
            verification=[
                "data",
                "constraints",
                "permissions",
                "contradictions",
                "plan",
            ],
            output="execution_contract",
            permission_ceiling="SENSITIVE_EXECUTE" if sensitive else "PREPARE",
        )


@dataclass
class PredictedIntent:
    label: str
    confidence: float
    evidence: list[str]
    alternatives: list[str]
    authorized_action: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": "PREDICTED_INTENT",
            "label": self.label,
            "confidence": self.confidence,
            "evidence": list(self.evidence),
            "alternatives": list(self.alternatives),
            "authorized_action": False,
        }


class PredictiveIntentEngine:
    def predict(self, utterance: str, context: CanonicalContext) -> PredictedIntent | None:
        text = utterance.lower()
        if "réunion" in text or "reunion" in text or "meeting" in text:
            evidence = ["utterance mentions a meeting"]
            if any(channel.name == "goals" and channel.content for channel in context.channels):
                evidence.append("active goals present")
            confidence = clamp_confidence(0.62 if len(evidence) > 1 else 0.48)
            return PredictedIntent(
                label="prepare_meeting",
                confidence=confidence,
                evidence=evidence,
                alternatives=["answer_literally", "ask_clarification"],
            )
        return None


@dataclass
class Scenario:
    name: str
    actions: list[str]
    consequences: list[str]
    risks: list[str]
    cost: str
    benefits: list[str]
    dependencies: list[str]
    uncertainty: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "actions": list(self.actions),
            "consequences": list(self.consequences),
            "risks": list(self.risks),
            "cost": self.cost,
            "benefits": list(self.benefits),
            "dependencies": list(self.dependencies),
            "uncertainty": self.uncertainty,
        }


class CounterfactualSimulator:
    def simulate(self, plan: CompiledPlan) -> list[Scenario]:
        cautious = Scenario(
            name="option_verify_first",
            actions=["collect evidence", "draft plan", "verify"],
            consequences=["slower delivery", "fewer unstated assumptions"],
            risks=["delay"],
            cost="medium_time",
            benefits=["higher evidence quality"],
            dependencies=list(plan.required_capabilities),
            uncertainty="simulation_not_a_guaranteed_forecast",
        )
        fast = Scenario(
            name="option_answer_directly",
            actions=["answer from current context"],
            consequences=["faster reply", "more unchecked assumptions"],
            risks=["missing constraint"],
            cost="low_time",
            benefits=["speed"],
            dependencies=["context_fusion"],
            uncertainty="simulation_not_a_guaranteed_forecast",
        )
        return [cautious, fast]


@dataclass
class ConflictResolution:
    detected: bool
    priorities: list[str]
    reason: str
    compromise: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "detected": self.detected,
            "priorities": list(self.priorities),
            "reason": self.reason,
            "compromise": self.compromise,
        }


class GoalConflictResolver:
    def resolve(
        self,
        utterance: str,
        goals: list[str],
        priorities: list[str] | None = None,
    ) -> ConflictResolution:
        applied = list(priorities or [
            "confidentiality",
            "safety",
            "correctness",
            "user_goal",
            "time",
            "cost",
        ])
        blob = " ".join([utterance, *goals]).lower()
        speed = any(token in blob for token in _SPEED)
        accuracy = any(token in blob for token in _ACCURACY)
        privacy = any(token in blob for token in _PRIVACY)
        if speed and accuracy:
            return ConflictResolution(
                detected=True,
                priorities=applied,
                reason="Vitesse et précision tirent dans des directions opposées.",
                compromise=(
                    "Produire un plan vérifiable sans prétendre qu'il est exhaustif."
                ),
            )
        if privacy and speed:
            return ConflictResolution(
                detected=True,
                priorities=applied,
                reason="La confidentialité prime sur la vitesse dans la politique par défaut.",
                compromise="Limiter les données transmises avant de répondre.",
            )
        return ConflictResolution(
            detected=False,
            priorities=applied,
            reason="Aucun conflit d'objectifs détecté dans les signaux fournis.",
            compromise="",
        )


def _decompose(objective: str) -> list[str]:
    text = objective.lower()
    complex_request = any(token in text for token in _COMPLEX)
    if not complex_request:
        return [
            "comprendre la demande",
            "vérifier le contexte disponible",
            "produire une réponse bornée",
        ]
    return [
        "comprendre l'objectif",
        "déterminer les contraintes",
        "rechercher les informations déjà en mémoire",
        "produire un plan",
        "préparer les contrats d'exécution",
        "vérifier le plan",
        "signaler les manques",
        "produire le résultat structuré",
    ]


def _looks_sensitive(key: str, text: str) -> bool:
    blob = f"{key} {text}".lower()
    if any(marker in blob for marker in ("password", "mot de passe", "secret", "token", "credential")):
        return True
    return any(marker in blob for marker in _SENSITIVE)


def _stringify(value: Any) -> str:
    if isinstance(value, str):
        return value
    return str(value)


def scrub_text(value: str) -> str:
    text = re.sub(
        r"(password|passwd|mot[\s_-]*de[\s_-]*passe|token|secret|credential|api[_-]?key)\s*[:=]\s*\S+",
        r"\1=[redacted]",
        value or "",
        flags=re.IGNORECASE,
    )
    return re.sub(r"(?i)bearer\s+[a-z0-9\-\._~+/]+=*", "bearer [redacted]", text)
