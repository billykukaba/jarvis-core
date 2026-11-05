"""Fusion Recap structures + builder — uses SummaryAgent / session store.

NOT a new SummaryEngine. Produces FUNET-ready contracts.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

from app.fusion_action.privacy import FusionVisibility, filter_visible
from app.fusion_action.schemas import FusionSessionSnapshot
from app.fusion_action.session_store import FusionSessionStore


class RecapLevel(str, Enum):
    QUICK = "QUICK"
    STANDARD = "STANDARD"
    DETAILED = "DETAILED"


@dataclass
class DecisionItem:
    text: str
    visibility: str = FusionVisibility.SHARED.value
    owner_id: str | None = None
    timestamp: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TaskItem:
    text: str
    assignee: str | None = None
    due: str | None = None
    status: str = "open"
    visibility: str = FusionVisibility.SHARED.value
    owner_id: str | None = None
    ambiguous_assignee: bool = False
    timestamp: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class OpenQuestion:
    text: str
    visibility: str = FusionVisibility.SHARED.value
    timestamp: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ParticipantSummary:
    name: str
    role: str = "participant"
    present: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TimelineEvent:
    at: str | None
    kind: str
    text: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FusionRecap:
    """Structured recap for FUNET display."""

    title: str | None = None
    fusion_id: str | None = None
    date: str | None = None
    duration_label: str | None = None
    participant_count: int = 0
    level: str = RecapLevel.STANDARD.value
    participants: list[ParticipantSummary] = field(default_factory=list)
    subjects: list[str] = field(default_factory=list)
    decisions: list[DecisionItem] = field(default_factory=list)
    tasks: list[TaskItem] = field(default_factory=list)
    questions: list[OpenQuestion] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    shared_content: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    timeline: list[TimelineEvent] = field(default_factory=list)
    rooms: list[str] = field(default_factory=list)
    breakout_rooms: list[str] = field(default_factory=list)
    empty: bool = False
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_decision(text: str) -> bool:
    n = text.lower()
    return any(
        p in n
        for p in (
            "nous avons décidé",
            "on a décidé",
            "décision",
            "we decided",
            "décidé d'",
            "decidons",
            "validons",
        )
    )


def detect_task(text: str) -> tuple[bool, str | None, str | None, bool]:
    """Return (is_task, assignee, due, ambiguous). Never invent assignee/due."""
    n = text.lower()
    taskish = any(
        p in n
        for p in (
            "doit ",
            "à faire",
            "a faire",
            "todo",
            "tâche",
            "tache",
            "task",
            "envoyer",
            "préparer",
            "preparer",
            "il faut",
        )
    )
    if not taskish:
        return False, None, None, False

    assignee = None
    due = None
    ambiguous = False

    for name in ("billy", "neville", "alex", "sarah", "host"):
        if f"{name} doit" in n or f"{name} va" in n:
            assignee = name[0].upper() + name[1:]
            break

    if "demain" in n:
        due = "demain"
    if "quelqu'un" in n or "qui va" in n or "qui doit" in n:
        ambiguous = True
        assignee = None

    if assignee is None and "je dois" not in n and "nous devons" not in n:
        ambiguous = True

    return True, assignee, due, ambiguous


def detect_open_question(text: str) -> bool:
    if "?" not in text:
        return False
    n = text.lower()
    # Heuristic: unanswered if phrased as open who/what without answer markers
    return any(w in n for w in ("qui ", "quoi", "comment", "quand", "où "))


class FusionRecapBuilder:
    """Builds QUICK / STANDARD / DETAILED recaps from session + snapshot."""

    def __init__(self, store: FusionSessionStore | None = None) -> None:
        self.store = store or FusionSessionStore()

    def build(
        self,
        *,
        level: RecapLevel | str = RecapLevel.STANDARD,
        context: FusionSessionSnapshot | None = None,
        requester_id: str = "local",
        role: str = "participant",
        fusion_id: str | None = None,
    ) -> FusionRecap:
        lvl = level if isinstance(level, RecapLevel) else RecapLevel(str(level))
        ctx = context or FusionSessionSnapshot()
        fid = fusion_id or ctx.fusion_id or "session"

        # Ensure participants registered for visibility
        for p in ctx.participants:
            self.store.register_participant(fid, p)
        self.store.register_participant(fid, requester_id)
        self.store.get_or_create(
            fid, host_id=ctx.local_user, title=ctx.title
        )

        facts = self.store.list_facts(fid, requester_id=requester_id, role=role)
        decisions_f = [f for f in facts if f.get("kind") == "decision"]
        tasks_f = [f for f in facts if f.get("kind") == "task"]
        questions_f = [f for f in facts if f.get("kind") == "question"]
        subjects_f = [f for f in facts if f.get("kind") == "subject"]
        events_f = [f for f in facts if f.get("kind") == "event"]

        # Merge snapshot lists (session shared)
        for d in ctx.decisions:
            decisions_f.append(
                {
                    "text": d,
                    "visibility": FusionVisibility.SHARED.value,
                    "owner_id": None,
                }
            )
        for t in ctx.tasks:
            tasks_f.append(
                {
                    "text": t,
                    "visibility": FusionVisibility.SHARED.value,
                    "assignee": None,
                    "ambiguous_assignee": True,
                }
            )

        participants = [
            ParticipantSummary(
                name=p,
                role=ctx.participant_roles.get(p, "participant"),
            )
            for p in ctx.participants
        ]
        if ctx.local_user and not any(p.name == ctx.local_user for p in participants):
            participants.insert(
                0,
                ParticipantSummary(name=ctx.local_user, role=ctx.local_role or "host"),
            )

        empty = (
            not participants
            and not decisions_f
            and not tasks_f
            and not subjects_f
            and not events_f
            and not ctx.recent_events
        )

        recap = FusionRecap(
            title=ctx.title or "Fusion",
            fusion_id=fid,
            date=None,  # never invent
            duration_label=None,
            participant_count=len(participants),
            level=lvl.value,
            participants=participants,
            rooms=list(ctx.rooms),
            breakout_rooms=list(ctx.breakout_rooms),
            empty=empty,
            message="Recap vide." if empty else "",
        )

        if ctx.shared_content:
            recap.shared_content = [ctx.shared_content]

        # QUICK
        if lvl == RecapLevel.QUICK:
            recap.subjects = [f.get("text", "") for f in subjects_f[:3]] or list(
                ctx.recent_messages
            )[:2]
            recap.decisions = [
                DecisionItem(text=f.get("text", "")) for f in decisions_f[:2]
            ]
            recap.tasks = [
                TaskItem(
                    text=f.get("text", ""),
                    assignee=f.get("assignee"),
                    ambiguous_assignee=bool(f.get("ambiguous_assignee")),
                )
                for f in tasks_f[:2]
            ]
            recap.message = "Recap rapide."
            return recap

        # STANDARD + DETAILED share base
        recap.subjects = [f.get("text", "") for f in subjects_f] or list(
            ctx.recent_messages
        )[:5]
        recap.decisions = [
            DecisionItem(
                text=f.get("text", ""),
                visibility=f.get("visibility", FusionVisibility.SHARED.value),
                owner_id=f.get("owner_id"),
                timestamp=f.get("timestamp"),
            )
            for f in decisions_f
        ]
        recap.tasks = [
            TaskItem(
                text=f.get("text", ""),
                assignee=f.get("assignee"),
                due=f.get("due"),
                status=f.get("status", "open"),
                visibility=f.get("visibility", FusionVisibility.SHARED.value),
                owner_id=f.get("owner_id"),
                ambiguous_assignee=bool(
                    f.get("ambiguous_assignee")
                    or (f.get("metadata") or {}).get("ambiguous_assignee")
                ),
                timestamp=f.get("timestamp"),
            )
            for f in tasks_f
        ]
        recap.questions = [
            OpenQuestion(text=f.get("text", ""), timestamp=f.get("timestamp"))
            for f in questions_f
        ]
        recap.events = [f.get("text", "") for f in events_f] + list(ctx.recent_events)
        recap.next_steps = [
            t.text for t in recap.tasks if t.status == "open" and t.assignee
        ]
        recap.message = "Recap standard."

        if lvl == RecapLevel.DETAILED:
            tl = self.store.timeline(fid, requester_id=requester_id, role=role)
            recap.timeline = [
                TimelineEvent(at=e.get("at"), kind=e.get("kind", ""), text=e.get("text", ""))
                for e in tl
            ]
            # Include breakout / activity hints from context
            if ctx.active_activity:
                recap.events.append(f"Activité: {ctx.active_activity}")
            recap.message = "Recap détaillé."

        return recap

    def ingest_utterance(
        self,
        fusion_id: str,
        text: str,
        *,
        owner_id: str | None = None,
        shared: bool = True,
    ) -> list[str]:
        """Detect decision/task/question from utterance — no invention."""
        detected: list[str] = []
        vis = FusionVisibility.SHARED if shared else FusionVisibility.PRIVATE

        if detect_decision(text):
            self.store.add_fact(
                fusion_id,
                kind="decision",
                text=text,
                visibility=vis,
                owner_id=owner_id,
            )
            detected.append("DecisionDetected")

        is_task, assignee, due, ambiguous = detect_task(text)
        if is_task:
            self.store.add_fact(
                fusion_id,
                kind="task",
                text=text,
                visibility=vis,
                owner_id=owner_id,
                assignee=assignee,
                due=due,
                metadata={"ambiguous_assignee": ambiguous},
            )
            # Store ambiguous flag on fact via metadata — also set on dict path
            facts = self.store.list_facts(
                fusion_id, requester_id=owner_id or "local", role="host"
            )
            # Patch last task ambiguous into fact object
            with self.store._lock:
                bucket = self.store._buckets.get(fusion_id)
                if bucket and bucket.facts:
                    last = bucket.facts[-1]
                    if last.kind == "task":
                        last.metadata["ambiguous_assignee"] = ambiguous
            detected.append("TaskDetected")

        if detect_open_question(text):
            self.store.add_fact(
                fusion_id,
                kind="question",
                text=text,
                visibility=vis,
                owner_id=owner_id,
            )
            detected.append("QuestionOpen")

        return detected

    def filter_tasks_for_user(
        self, recap: FusionRecap, user_name: str
    ) -> list[TaskItem]:
        uname = user_name.lower()
        return [
            t
            for t in recap.tasks
            if t.assignee and t.assignee.lower() == uname
        ]
