"""Discover Action Layer — execute structured Discover actions (OMNI Core).

No reasoning: receives plan steps, checks permissions, executes against an
injectable in-memory session (tests / offline). FUNET live execution goes
through DiscoverSessionOps / FunetLiveDiscoverBridge; this layer validates +
tracks progress. Not a second Automation/Scheduler/Memory/Permission engine.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Callable

from app.discover_action.permissions import DiscoverPermissionGate
from app.discover_action.schemas import (
    DiscoverAgentResult,
    DiscoverDataAvailability,
    DiscoverEventKind,
    DiscoverExecutionStatus,
    DiscoverPlanModel,
    DiscoverPlanState,
    DiscoverPlanStepModel,
    DiscoverSessionSnapshot,
)

logger = logging.getLogger("omni.discover.action_layer")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class InMemoryDiscoverSession:
    """Ephemeral Discover session for Core execution — not long-term memory."""

    user_id: str = "local"
    section: str = "trends"
    content_id: str | None = None
    publication_id: str | None = None
    author_id: str | None = None
    active_author: str | None = None
    trend_id: str | None = None
    topic_title: str | None = None
    category: str | None = None
    filters: list[str] = field(default_factory=list)
    search_query: str | None = None
    active_ranking: str | None = None
    ranking_period: str | None = None
    caption: str = ""
    content_type: str = "publication"
    preferences: dict[str, Any] = field(default_factory=dict)
    allowed_categories: list[str] = field(default_factory=list)
    blocked_categories: list[str] = field(default_factory=list)
    recent_topics: list[str] = field(default_factory=list)
    conversation_context_id: str | None = None
    last_insight: dict[str, Any] | None = None
    last_search_hits: list[dict[str, Any]] = field(default_factory=list)
    last_recommendations: list[dict[str, Any]] = field(default_factory=list)
    followed_trends: list[str] = field(default_factory=list)
    reported_content: list[str] = field(default_factory=list)
    automations: list[dict[str, Any]] = field(default_factory=list)
    force_fail_actions: set[str] = field(default_factory=set)
    ui_actions: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class DiscoverActionProgress:
    plan_id: str
    step_index: int
    step_total: int
    step_id: str
    action: str
    label: str
    status: DiscoverExecutionStatus
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "step_index": self.step_index,
            "step_total": self.step_total,
            "step_id": self.step_id,
            "action": self.action,
            "label": self.label,
            "status": self.status.value,
            "message": self.message,
        }


class DiscoverActionLayer:
    """Executes Discover plan steps with permissions + progress tracking."""

    def __init__(
        self,
        permission_gate: DiscoverPermissionGate | None = None,
        event_sink: Callable[[str, dict[str, Any]], None] | None = None,
        funet_executor: Callable[[str, dict[str, Any]], DiscoverAgentResult]
        | None = None,
        specialist_runner: Callable[
            [DiscoverPlanStepModel, DiscoverSessionSnapshot | None, str],
            DiscoverAgentResult,
        ]
        | None = None,
    ) -> None:
        self._lock = Lock()
        self.permissions = permission_gate or DiscoverPermissionGate()
        self._sessions: dict[str, InMemoryDiscoverSession] = {}
        self._history: list[dict[str, Any]] = []
        self._cancel_flags: dict[str, bool] = {}
        self._event_sink = event_sink
        self._events: list[dict[str, Any]] = []
        self._funet_executor = funet_executor
        self._specialist_runner = specialist_runner

    def seed_from_snapshot(
        self, user_id: str, snap: DiscoverSessionSnapshot | None
    ) -> InMemoryDiscoverSession:
        with self._lock:
            session = self._sessions.get(user_id) or InMemoryDiscoverSession(
                user_id=user_id
            )
            if snap:
                session.section = snap.section or session.section
                session.content_id = snap.content_id or session.content_id
                session.publication_id = (
                    snap.publication_id or snap.content_id or session.publication_id
                )
                session.author_id = snap.author_id or session.author_id
                session.active_author = snap.active_author or session.active_author
                session.trend_id = snap.trend_id or session.trend_id
                session.topic_title = snap.topic_title or session.topic_title
                session.category = snap.category or session.category
                session.filters = list(snap.filters or session.filters)
                session.search_query = snap.search_query or session.search_query
                session.active_ranking = snap.active_ranking or session.active_ranking
                session.ranking_period = snap.ranking_period or session.ranking_period
                session.caption = snap.caption or session.caption
                session.content_type = snap.content_type or session.content_type
                if snap.preferences:
                    session.preferences.update(snap.preferences)
                session.allowed_categories = list(
                    snap.allowed_categories or session.allowed_categories
                )
                session.blocked_categories = list(
                    snap.blocked_categories or session.blocked_categories
                )
                session.recent_topics = list(
                    snap.recent_topics or session.recent_topics
                )
                session.conversation_context_id = (
                    snap.conversation_context_id or session.conversation_context_id
                )
            self._sessions[user_id] = session
            return session

    def get_session(self, user_id: str) -> InMemoryDiscoverSession:
        with self._lock:
            return self._sessions.setdefault(
                user_id, InMemoryDiscoverSession(user_id=user_id)
            )

    def cancel(self, plan_id: str) -> None:
        with self._lock:
            self._cancel_flags[plan_id] = True

    def emit(self, event: str, payload: dict[str, Any] | None = None) -> None:
        entry = {"event": event, "payload": dict(payload or {}), "at": _now()}
        with self._lock:
            self._events.append(entry)
        if self._event_sink:
            try:
                self._event_sink(event, dict(payload or {}))
            except Exception:  # noqa: BLE001
                logger.exception("discover event_sink failed")

    def execute_plan(
        self,
        plan: DiscoverPlanModel,
        *,
        user_id: str,
        context: DiscoverSessionSnapshot | None = None,
        confirmed: bool = False,
    ) -> DiscoverPlanModel:
        self.seed_from_snapshot(user_id, context)
        plan.state = DiscoverPlanState.RUNNING
        total = len(plan.steps)
        progress: list[dict[str, Any]] = []
        results: list[DiscoverAgentResult] = list(plan.results or [])
        events = list(plan.events or [])
        completed_ids: set[str] = set()

        ordered = self._order_steps(plan.steps)

        for idx, step in enumerate(ordered):
            if self._cancel_flags.get(plan.plan_id):
                plan.state = DiscoverPlanState.CANCELLED
                results.append(
                    DiscoverAgentResult(
                        success=False,
                        action=step.action,
                        message="Exécution annulée.",
                        status=DiscoverExecutionStatus.CANCELLED.value,
                    )
                )
                break

            # Dependency gate
            missing = [d for d in (step.depends_on or []) if d not in completed_ids]
            if missing:
                step.status = DiscoverExecutionStatus.FAILED.value
                step.error = f"Dépendances non satisfaites : {missing}"
                results.append(
                    DiscoverAgentResult(
                        success=False,
                        action=step.action,
                        message=step.error,
                        status=DiscoverExecutionStatus.FAILED.value,
                        code="dependency_failed",
                    )
                )
                plan.state = DiscoverPlanState.PARTIAL
                break

            progress.append(
                DiscoverActionProgress(
                    plan_id=plan.plan_id,
                    step_index=idx,
                    step_total=total,
                    step_id=step.step_id,
                    action=step.action,
                    label=step.label,
                    status=DiscoverExecutionStatus.RUNNING,
                ).to_dict()
            )
            step.status = DiscoverExecutionStatus.RUNNING.value

            denied = self.permissions.check(step.action, context)
            if denied is not None:
                results.append(denied)
                events.append(DiscoverEventKind.PERMISSION_DENIED.value)
                plan.state = DiscoverPlanState.FAILED
                progress[-1]["status"] = DiscoverExecutionStatus.DENIED.value
                progress[-1]["message"] = denied.message
                step.status = DiscoverExecutionStatus.DENIED.value
                break

            if self.permissions.requires_confirmation(step.action) and not confirmed:
                msg = (
                    f"Confirmer l'action « {step.label} » ?"
                )
                results.append(
                    DiscoverAgentResult(
                        success=False,
                        action=step.action,
                        message=msg,
                        needs_confirmation=True,
                        status=DiscoverExecutionStatus.NEEDS_CONFIRMATION.value,
                    )
                )
                plan.state = DiscoverPlanState.WAITING_FOR_CONFIRMATION
                plan.require_confirmation = True
                plan.confirmation_prompt = msg
                progress[-1]["status"] = (
                    DiscoverExecutionStatus.NEEDS_CONFIRMATION.value
                )
                progress[-1]["message"] = msg
                step.status = DiscoverExecutionStatus.NEEDS_CONFIRMATION.value
                break

            result = self.execute_step(step, user_id=user_id, context=context)
            results.append(result)
            events.extend(result.events or [])
            progress[-1]["status"] = (
                DiscoverExecutionStatus.SUCCESS.value
                if result.success
                else DiscoverExecutionStatus.FAILED.value
            )
            progress[-1]["message"] = result.message
            step.status = progress[-1]["status"]
            if not result.success:
                step.error = result.message
                if result.needs_confirmation:
                    plan.state = DiscoverPlanState.WAITING_FOR_CONFIRMATION
                    plan.require_confirmation = True
                    plan.confirmation_prompt = result.message
                elif result.needs_clarification:
                    plan.state = DiscoverPlanState.FAILED
                elif result.availability in {
                    DiscoverDataAvailability.INSUFFICIENT_DATA.value,
                    DiscoverDataAvailability.NOT_AVAILABLE.value,
                }:
                    # Soft failure — keep going if more steps remain independent
                    plan.state = DiscoverPlanState.PARTIAL
                    completed_ids.add(step.step_id)
                    continue
                else:
                    plan.state = DiscoverPlanState.PARTIAL if results else DiscoverPlanState.FAILED
                    break
            else:
                completed_ids.add(step.step_id)
        else:
            if plan.state == DiscoverPlanState.RUNNING:
                plan.state = DiscoverPlanState.COMPLETED

        plan.results = results
        plan.events = list(dict.fromkeys(events))
        plan.message = plan.message or self._summarize(results)
        if plan.state == DiscoverPlanState.COMPLETED:
            events.append(DiscoverEventKind.DISCOVER_ACTION_COMPLETED.value)
            plan.events.append(DiscoverEventKind.DISCOVER_ACTION_COMPLETED.value)
            self.emit(
                DiscoverEventKind.DISCOVER_ACTION_COMPLETED.value,
                {"plan_id": plan.plan_id},
            )
        elif plan.state in {DiscoverPlanState.FAILED, DiscoverPlanState.PARTIAL}:
            self.emit(
                DiscoverEventKind.DISCOVER_ACTION_FAILED.value,
                {"plan_id": plan.plan_id, "state": plan.state.value},
            )

        with self._lock:
            self._history.append(
                {
                    "plan_id": plan.plan_id,
                    "user_id": user_id,
                    "status": plan.state.value,
                    "at": _now(),
                    "progress": progress,
                }
            )
        plan.history = list(plan.history or []) + progress
        return plan

    def _order_steps(
        self, steps: list[DiscoverPlanStepModel]
    ) -> list[DiscoverPlanStepModel]:
        """Topological-ish order: steps without deps first; preserve relative order."""
        id_set = {s.step_id for s in steps}
        remaining = list(steps)
        ordered: list[DiscoverPlanStepModel] = []
        done: set[str] = set()
        safety = 0
        while remaining and safety < len(steps) + 5:
            safety += 1
            progressed = False
            nxt: list[DiscoverPlanStepModel] = []
            for s in remaining:
                deps = [d for d in (s.depends_on or []) if d in id_set]
                if all(d in done for d in deps):
                    ordered.append(s)
                    done.add(s.step_id)
                    progressed = True
                else:
                    nxt.append(s)
            if not progressed:
                ordered.extend(nxt)
                break
            remaining = nxt
        return ordered

    def execute_step(
        self,
        step: DiscoverPlanStepModel,
        *,
        user_id: str,
        context: DiscoverSessionSnapshot | None = None,
    ) -> DiscoverAgentResult:
        session = self.get_session(user_id)
        action = step.action
        params = dict(step.parameters or {})
        if step.target:
            params.setdefault("target", step.target)
        if step.value:
            params.setdefault("value", step.value)

        if action in session.force_fail_actions:
            return DiscoverAgentResult(
                success=False,
                action=action,
                message=f"Action « {action} » forcée en échec (test).",
                status=DiscoverExecutionStatus.FAILED.value,
                code="forced_fail",
            )

        if self._funet_executor is not None:
            try:
                live = self._funet_executor(action, params)
                if live is not None:
                    session.ui_actions.append({"action": action, "params": params})
                    return live
            except Exception as exc:  # noqa: BLE001
                logger.exception("funet_executor failed")
                return DiscoverAgentResult(
                    success=False,
                    action=action,
                    message=f"Bridge FUNET : {exc}",
                    code="funet_bridge_error",
                )

        if self._specialist_runner is not None and action in {
            "analyzeTrend",
            "requestContentInsight",
            "askAboutContent",
            "askFollowUpAboutContent",
            "discussContent",
            "requestRecommendations",
            "explainRecommendation",
            "searchDiscover",
            "searchContent",
            "searchAuthor",
            "searchTrend",
            "searchCategory",
            "inspectContent",
            "inspectTrend",
            "requestSummary",
        }:
            try:
                return self._specialist_runner(step, context, user_id)
            except Exception as exc:  # noqa: BLE001
                return DiscoverAgentResult(
                    success=False,
                    action=action,
                    message=f"Spécialiste : {exc}",
                    code="specialist_error",
                )

        handler = getattr(self, f"_do_{action}", None)
        if handler is None:
            return DiscoverAgentResult(
                success=False,
                action=action,
                message=f"Action Discover « {action} » non supportée.",
                availability=DiscoverDataAvailability.NOT_AVAILABLE.value,
                status=DiscoverExecutionStatus.NOT_AVAILABLE.value,
                code="action_not_available",
            )
        return handler(session, params, context)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def _do_openTrends(self, session, params, context) -> DiscoverAgentResult:
        session.section = "trends"
        q = params.get("query")
        session.ui_actions.append({"action": "openTrends", "query": q})
        self.emit(DiscoverEventKind.TREND_OPENED.value, {"query": q})
        self.emit(DiscoverEventKind.DISCOVER_OPENED.value, {"section": "trends"})
        return DiscoverAgentResult(
            success=True,
            action="openTrends",
            message="Tendances ouvertes (landing Découvrir).",
            events=[
                DiscoverEventKind.TREND_OPENED.value,
                DiscoverEventKind.DISCOVER_OPENED.value,
            ],
            result={"section": "trends", "query": q},
        )

    def _do_openRanking(self, session, params, context) -> DiscoverAgentResult:
        ranking = params.get("ranking") or session.active_ranking
        if not ranking:
            return DiscoverAgentResult(
                success=False,
                action="openRanking",
                message=(
                    "Quel classement veux-tu consulter ? "
                    "Créateurs, publications, contenus, tendances ou catégories."
                ),
                needs_clarification=True,
                status=DiscoverExecutionStatus.AMBIGUOUS.value,
                result={
                    "candidates": [
                        "creators",
                        "publications",
                        "contents",
                        "trends",
                        "categories",
                    ]
                },
            )
        session.section = "rankings"
        session.active_ranking = ranking
        if params.get("period"):
            session.ranking_period = params["period"]
        session.ui_actions.append({"action": "openRanking", "ranking": ranking})
        self.emit(DiscoverEventKind.RANKING_OPENED.value, {"ranking": ranking})
        return DiscoverAgentResult(
            success=True,
            action="openRanking",
            message=f"Classement « {ranking} » ouvert.",
            events=[DiscoverEventKind.RANKING_OPENED.value],
            result={"ranking": ranking, "period": session.ranking_period},
        )

    def _do_openDiscoverSettings(self, session, params, context) -> DiscoverAgentResult:
        session.section = "settings"
        session.ui_actions.append({"action": "openDiscoverSettings"})
        return DiscoverAgentResult(
            success=True,
            action="openDiscoverSettings",
            message="Paramètres Découvrir ouverts (source unique discover_settings_data).",
            result={"settings_scope": "discover_unified"},
        )

    def _do_openContent(self, session, params, context) -> DiscoverAgentResult:
        cid = params.get("content_id") or session.content_id
        if not cid:
            return DiscoverAgentResult(
                success=False,
                action="openContent",
                message="Aucun contenu actif à ouvrir.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
                status=DiscoverExecutionStatus.INSUFFICIENT_DATA.value,
            )
        session.section = "content"
        session.content_id = cid
        session.publication_id = cid
        session.ui_actions.append({"action": "openContent", "content_id": cid})
        self.emit(DiscoverEventKind.CONTENT_OPENED.value, {"content_id": cid})
        return DiscoverAgentResult(
            success=True,
            action="openContent",
            message=f"Contenu « {cid} » ouvert.",
            events=[DiscoverEventKind.CONTENT_OPENED.value],
            result={"content_id": cid},
        )

    _do_openPublication = _do_openContent

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def _search(self, session, params, context, *, kind: str) -> DiscoverAgentResult:
        q = str(params.get("query") or session.search_query or "").strip()
        session.search_query = q
        hits: list[dict[str, Any]] = []
        if kind in {"all", "trend"} and session.topic_title and q:
            if q.lower() in session.topic_title.lower() or any(
                w in session.topic_title.lower() for w in q.lower().split() if len(w) > 2
            ):
                hits.append(
                    {"type": "topic", "id": session.trend_id, "title": session.topic_title}
                )
        if kind in {"all", "author"} and session.active_author and q:
            if session.active_author.lower() in q.lower() or q.lower() in (
                session.active_author or ""
            ).lower():
                hits.append({"type": "author", "name": session.active_author})
        if kind in {"all", "content"} and session.caption and q:
            if any(w in session.caption.lower() for w in q.lower().split() if len(w) > 2):
                hits.append(
                    {
                        "type": session.content_type or "publication",
                        "id": session.content_id,
                        "caption": session.caption,
                    }
                )
        if kind in {"all", "category"} and session.category and q:
            if session.category.lower() in q.lower():
                hits.append({"type": "category", "name": session.category})
        session.last_search_hits = hits
        self.emit(
            DiscoverEventKind.SEARCH_PERFORMED.value,
            {"query": q, "kind": kind, "count": len(hits)},
        )
        avail = (
            DiscoverDataAvailability.AVAILABLE.value
            if hits
            else DiscoverDataAvailability.INSUFFICIENT_DATA.value
        )
        return DiscoverAgentResult(
            success=True,
            action=f"search{kind.title()}" if kind != "all" else "searchDiscover",
            message=f"{len(hits)} résultat(s) (contexte Discover).",
            events=[
                DiscoverEventKind.SEARCH_PERFORMED.value,
                DiscoverEventKind.DISCOVER_SEARCH_COMPLETED.value,
            ],
            availability=avail,
            uncertainty=(
                []
                if hits
                else ["Recherche limitée aux métadonnées session — pas d'index inventé."]
            ),
            result={"hits": hits, "query": q, "kind": kind},
        )

    def _do_searchDiscover(self, session, params, context) -> DiscoverAgentResult:
        return self._search(session, params, context, kind="all")

    def _do_searchContent(self, session, params, context) -> DiscoverAgentResult:
        return self._search(session, params, context, kind="content")

    def _do_searchAuthor(self, session, params, context) -> DiscoverAgentResult:
        author = params.get("author") or session.active_author
        if not author and not (params.get("query") or session.search_query):
            return DiscoverAgentResult(
                success=False,
                action="searchAuthor",
                message="Quel auteur rechercher ?",
                needs_clarification=True,
                status=DiscoverExecutionStatus.AMBIGUOUS.value,
            )
        if author:
            params = {**params, "query": author}
        return self._search(session, params, context, kind="author")

    def _do_searchTrend(self, session, params, context) -> DiscoverAgentResult:
        return self._search(session, params, context, kind="trend")

    def _do_searchCategory(self, session, params, context) -> DiscoverAgentResult:
        return self._search(session, params, context, kind="category")

    # ------------------------------------------------------------------
    # Trends / content / insight (session-grounded fallbacks)
    # ------------------------------------------------------------------

    def _do_inspectTrend(self, session, params, context) -> DiscoverAgentResult:
        topics = list(session.recent_topics or [])
        if session.topic_title and session.topic_title not in topics:
            topics.insert(0, session.topic_title)
        if not topics:
            return DiscoverAgentResult(
                success=True,
                action="inspectTrend",
                message="Aucun sujet tendance dans la session.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
                result={"trends": []},
            )
        self.emit(DiscoverEventKind.TREND_SELECTED.value, {"topics": topics[:5]})
        return DiscoverAgentResult(
            success=True,
            action="inspectTrend",
            message=f"{len(topics)} sujet(s) tendance en session.",
            events=[DiscoverEventKind.TREND_SELECTED.value],
            measured_facts=[f"Sujet session : {t}" for t in topics[:5]],
            result={"trends": topics},
        )

    def _do_analyzeTrend(self, session, params, context) -> DiscoverAgentResult:
        meta = (context.metadata if context else None) or {}
        measured: list[str] = []
        for key, label in (
            ("engagement_count", "Engagement mesuré"),
            ("like_count", "J'aime mesurés"),
            ("share_count", "Partages mesurés"),
            ("freshness", "Fraîcheur"),
        ):
            if meta.get(key) is not None:
                measured.append(f"{label} : {meta[key]}")
        if session.topic_title:
            measured.append(f"Sujet associé : {session.topic_title}")
        if not measured:
            return DiscoverAgentResult(
                success=True,
                action="analyzeTrend",
                message="Données insuffisantes pour expliquer la tendance.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
                uncertainty=["Aucun signal d'engagement fourni."],
                result={"measured_facts": [], "interpretations": []},
            )
        interpretations = [
            "Ces signaux fournis peuvent contribuer à la visibilité Tendances "
            "— sans certitude sur le poids relatif."
        ]
        return DiscoverAgentResult(
            success=True,
            action="analyzeTrend",
            message="Analyse basée uniquement sur les signaux fournis.",
            measured_facts=measured,
            interpretations=interpretations,
            result={"measured_facts": measured, "interpretations": interpretations},
        )

    def _do_openTrendingContent(self, session, params, context) -> DiscoverAgentResult:
        return self._do_openContent(session, params, context)

    def _do_openTrendingAuthor(self, session, params, context) -> DiscoverAgentResult:
        author = params.get("author") or session.active_author
        if not author:
            return DiscoverAgentResult(
                success=False,
                action="openTrendingAuthor",
                message="Auteur inconnu dans le contexte.",
                availability=DiscoverDataAvailability.UNKNOWN.value,
            )
        session.active_author = author
        return DiscoverAgentResult(
            success=True,
            action="openTrendingAuthor",
            message=f"Auteur tendance « {author} » (contexte session).",
            result={"author": author},
        )

    def _do_followTrend(self, session, params, context) -> DiscoverAgentResult:
        tid = params.get("trend_id") or session.trend_id or session.topic_title
        if not tid:
            return DiscoverAgentResult(
                success=False,
                action="followTrend",
                message="Aucune tendance identifiable à suivre.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
            )
        if tid not in session.followed_trends:
            session.followed_trends.append(str(tid))
        return DiscoverAgentResult(
            success=True,
            action="followTrend",
            message=f"Tendance « {tid} » suivie (session).",
            result={"followed": list(session.followed_trends)},
        )

    def _do_inspectContent(self, session, params, context) -> DiscoverAgentResult:
        return DiscoverAgentResult(
            success=True,
            action="inspectContent",
            message=f"Contenu type « {session.content_type} ».",
            measured_facts=[
                f"id={session.content_id or 'UNKNOWN'}",
                f"author={session.active_author or 'UNKNOWN'}",
                f"type={session.content_type}",
            ],
            result={
                "content_id": session.content_id,
                "content_type": session.content_type,
                "author": session.active_author,
                "caption": session.caption,
            },
        )

    def _do_requestContentInsight(self, session, params, context) -> DiscoverAgentResult:
        return self._insight(session, params, context)

    def _do_askAboutContent(self, session, params, context) -> DiscoverAgentResult:
        return self._insight(session, params, context)

    def _do_askFollowUpAboutContent(
        self, session, params, context
    ) -> DiscoverAgentResult:
        if not session.content_id and not session.conversation_context_id:
            return DiscoverAgentResult(
                success=False,
                action="askFollowUpAboutContent",
                message="Aucun contenu en conversation pour le suivi.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
            )
        q = str(params.get("utterance") or params.get("query") or "")
        n = q.lower()
        if "auteur" in n:
            answer = (
                f"Auteur : {session.active_author or 'UNKNOWN'} "
                f"(author_id={session.author_id or 'UNKNOWN'})."
            )
        elif "tendance" in n or "pourquoi" in n:
            answer = (
                "Réponse liée au contenu actif — voir analyse de tendance "
                "si des signaux mesurés sont fournis."
            )
        else:
            prev = (session.last_insight or {}).get("summary") or session.caption
            answer = (
                f"Suivi sur le contenu « {session.content_id} » : "
                f"{prev or 'INSUFFICIENT_DATA'}."
            )
        return DiscoverAgentResult(
            success=True,
            action="askFollowUpAboutContent",
            message=answer,
            result={
                "answer": answer,
                "content_id": session.content_id,
                "conversation_context_id": session.conversation_context_id,
            },
        )

    def _do_discussContent(self, session, params, context) -> DiscoverAgentResult:
        return self._do_askFollowUpAboutContent(session, params, context)

    def _insight(self, session, params, context) -> DiscoverAgentResult:
        self.emit(
            DiscoverEventKind.CONTENT_INSIGHT_REQUESTED.value,
            {"content_id": session.content_id},
        )
        if session.caption:
            summary = (
                f"Contenu « {session.content_type} » — "
                f"« {session.caption} »."
            )
        else:
            summary = (
                "Publication sans légende disponible dans le contexte "
                "(INSUFFICIENT_DATA pour un résumé riche)."
            )
        ctx_id = session.conversation_context_id or str(uuid.uuid4())
        session.conversation_context_id = ctx_id
        source = ((context.metadata if context else None) or {}).get("source")
        insight = {
            "summary": summary,
            "author_context": session.active_author or "UNKNOWN",
            "source_context": source or "UNKNOWN",
            "conversation_context_id": ctx_id,
            "content_id": session.content_id,
        }
        session.last_insight = insight
        uncertainty = []
        if not source:
            uncertainty.append("Origine UNKNOWN")
        if not session.active_author:
            uncertainty.append("Auteur UNKNOWN")
        self.emit(DiscoverEventKind.CONTENT_INSIGHT_READY.value, {"content_id": session.content_id})
        return DiscoverAgentResult(
            success=True,
            action="requestContentInsight",
            message=summary,
            events=[
                DiscoverEventKind.CONTENT_INSIGHT_REQUESTED.value,
                DiscoverEventKind.CONTENT_INSIGHT_READY.value,
            ],
            uncertainty=uncertainty,
            measured_facts=[
                f"type={session.content_type}",
                f"id={session.content_id or 'UNKNOWN'}",
            ],
            result=insight,
        )

    # ------------------------------------------------------------------
    # Recommendations / category / preferences / feedback
    # ------------------------------------------------------------------

    def _do_requestRecommendations(
        self, session, params, context
    ) -> DiscoverAgentResult:
        blocked = {c.lower() for c in session.blocked_categories}
        items: list[dict[str, Any]] = []
        if session.topic_title and session.topic_title.lower() not in blocked:
            items.append(
                {
                    "title": f"Similaire à « {session.topic_title} »",
                    "category": session.category or "general",
                    "grounded": True,
                    "reason_signals": [
                        s
                        for s in (
                            f"topic={session.topic_title}",
                            f"category={session.category}" if session.category else None,
                            f"content_id={session.content_id}"
                            if session.content_id
                            else None,
                        )
                        if s
                    ],
                }
            )
        session.last_recommendations = items
        self.emit(
            DiscoverEventKind.RECOMMENDATION_REQUESTED.value, {"count": len(items)}
        )
        return DiscoverAgentResult(
            success=True,
            action="requestRecommendations",
            message=f"{len(items)} recommandation(s) grounded session.",
            events=[
                DiscoverEventKind.RECOMMENDATION_REQUESTED.value,
                DiscoverEventKind.RECOMMENDATION_UPDATED.value,
            ],
            result={"items": items},
        )

    def _do_explainRecommendation(
        self, session, params, context
    ) -> DiscoverAgentResult:
        items = session.last_recommendations
        if not items:
            return DiscoverAgentResult(
                success=True,
                action="explainRecommendation",
                message="Aucune recommandation active à expliquer.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
                result={"reasons": []},
            )
        reasons = list(items[0].get("reason_signals") or [])
        if not reasons:
            reasons = ["Aucun signal mesuré disponible — pas de justification inventée."]
        return DiscoverAgentResult(
            success=True,
            action="explainRecommendation",
            message="Raisons basées uniquement sur les signaux session.",
            measured_facts=reasons,
            result={"reasons": reasons, "item": items[0]},
        )

    def _do_adjustRecommendationPreference(
        self, session, params, context
    ) -> DiscoverAgentResult:
        return self._do_updateDiscoverPreference(session, params, context)

    def _do_openCategory(self, session, params, context) -> DiscoverAgentResult:
        return self._do_applyCategory(session, params, context)

    def _do_applyCategory(self, session, params, context) -> DiscoverAgentResult:
        cat = params.get("category") or session.category
        if not cat:
            return DiscoverAgentResult(
                success=False,
                action="applyCategory",
                message="Quelle catégorie appliquer ?",
                needs_clarification=True,
                status=DiscoverExecutionStatus.AMBIGUOUS.value,
            )
        session.category = cat
        if cat not in session.filters:
            session.filters.append(cat)
        session.ui_actions.append({"action": "applyCategory", "category": cat})
        self.emit(DiscoverEventKind.CATEGORY_CHANGED.value, {"category": cat})
        return DiscoverAgentResult(
            success=True,
            action="applyCategory",
            message=f"Filtre catégorie « {cat} » appliqué.",
            events=[DiscoverEventKind.CATEGORY_CHANGED.value],
            result={"category": cat, "filters": list(session.filters)},
        )

    def _do_removeCategory(self, session, params, context) -> DiscoverAgentResult:
        cat = params.get("category") or session.category
        if cat and cat in session.filters:
            session.filters = [f for f in session.filters if f != cat]
        if session.category == cat:
            session.category = None
        return DiscoverAgentResult(
            success=True,
            action="removeCategory",
            message=f"Catégorie « {cat} » retirée du filtre.",
            result={"filters": list(session.filters)},
        )

    def _do_changeDiscoverFilter(self, session, params, context) -> DiscoverAgentResult:
        return self._do_applyCategory(session, params, context)

    def _do_getDiscoverPreferences(
        self, session, params, context
    ) -> DiscoverAgentResult:
        prefs = {
            **session.preferences,
            "allowed_categories": list(session.allowed_categories),
            "blocked_categories": list(session.blocked_categories),
        }
        return DiscoverAgentResult(
            success=True,
            action="getDiscoverPreferences",
            message="Préférences Découvrir lues (session).",
            result={"preferences": prefs},
        )

    def _do_updateDiscoverPreference(
        self, session, params, context
    ) -> DiscoverAgentResult:
        updates = dict(params.get("updates") or params)
        updates.pop("query", None)
        updates.pop("utterance", None)
        session.preferences.update(
            {k: v for k, v in updates.items() if k not in {"category", "negative"}}
        )
        if "blocked_categories" in updates:
            session.blocked_categories = list(updates["blocked_categories"])
        if "allowed_categories" in updates:
            session.allowed_categories = list(updates["allowed_categories"])
        self.emit(DiscoverEventKind.PREFERENCE_CHANGED.value, {"updates": updates})
        return DiscoverAgentResult(
            success=True,
            action="updateDiscoverPreference",
            message="Préférence Découvrir mise à jour (session).",
            events=[
                DiscoverEventKind.PREFERENCE_CHANGED.value,
                DiscoverEventKind.DISCOVER_PREFERENCE_CHANGED.value,
            ],
            result={"preferences": dict(session.preferences)},
        )

    def _do_resetDiscoverPreference(
        self, session, params, context
    ) -> DiscoverAgentResult:
        session.preferences.clear()
        session.allowed_categories.clear()
        session.blocked_categories.clear()
        return DiscoverAgentResult(
            success=True,
            action="resetDiscoverPreference",
            message="Préférences Découvrir réinitialisées (session).",
            events=[DiscoverEventKind.PREFERENCE_CHANGED.value],
            result={"preferences": {}},
        )

    def _do_showMoreLikeThis(self, session, params, context) -> DiscoverAgentResult:
        cat = session.category or session.topic_title
        if cat and cat not in session.allowed_categories:
            session.allowed_categories.append(cat)
        self.emit(DiscoverEventKind.FEEDBACK_RECEIVED.value, {"kind": "more", "cat": cat})
        return DiscoverAgentResult(
            success=True,
            action="showMoreLikeThis",
            message=f"Plus de contenus comme « {cat or 'ce contenu'} » (session).",
            events=[DiscoverEventKind.FEEDBACK_RECEIVED.value],
            result={"allowed_categories": list(session.allowed_categories)},
        )

    def _do_showLessLikeThis(self, session, params, context) -> DiscoverAgentResult:
        cat = session.category or session.topic_title
        if cat and cat not in session.blocked_categories:
            session.blocked_categories.append(cat)
        self.emit(DiscoverEventKind.FEEDBACK_RECEIVED.value, {"kind": "less", "cat": cat})
        return DiscoverAgentResult(
            success=True,
            action="showLessLikeThis",
            message=f"Moins de contenus « {cat or 'ce type'} » (session).",
            events=[DiscoverEventKind.FEEDBACK_RECEIVED.value],
            result={"blocked_categories": list(session.blocked_categories)},
        )

    def _do_notInterested(self, session, params, context) -> DiscoverAgentResult:
        return self._do_showLessLikeThis(session, params, context)

    def _do_reportContent(self, session, params, context) -> DiscoverAgentResult:
        cid = params.get("content_id") or session.content_id
        if not cid:
            return DiscoverAgentResult(
                success=False,
                action="reportContent",
                message="Aucun contenu à signaler.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
            )
        session.reported_content.append(str(cid))
        return DiscoverAgentResult(
            success=True,
            action="reportContent",
            message=f"Contenu « {cid} » signalé (session — pipeline report = À BRANCHER).",
            result={"reported": list(session.reported_content), "state": "SIMULATED"},
        )

    def _do_changeRankingCategory(
        self, session, params, context
    ) -> DiscoverAgentResult:
        params = {**params, "ranking": params.get("ranking") or "categories"}
        return self._do_openRanking(session, params, context)

    def _do_changeRankingPeriod(self, session, params, context) -> DiscoverAgentResult:
        period = params.get("period") or params.get("value")
        if not period:
            return DiscoverAgentResult(
                success=False,
                action="changeRankingPeriod",
                message="Quelle période de classement ?",
                needs_clarification=True,
                status=DiscoverExecutionStatus.AMBIGUOUS.value,
            )
        session.ranking_period = period
        return DiscoverAgentResult(
            success=True,
            action="changeRankingPeriod",
            message=f"Période de classement « {period} ».",
            result={"period": period, "ranking": session.active_ranking},
        )

    def _do_inspectRankedEntity(self, session, params, context) -> DiscoverAgentResult:
        entity = params.get("entity") or session.active_author or session.content_id
        if not entity:
            return DiscoverAgentResult(
                success=False,
                action="inspectRankedEntity",
                message="Aucune entité classée active.",
                availability=DiscoverDataAvailability.INSUFFICIENT_DATA.value,
            )
        return DiscoverAgentResult(
            success=True,
            action="inspectRankedEntity",
            message=f"Entité classée « {entity} » (contexte session).",
            result={"entity": entity, "ranking": session.active_ranking},
        )

    def _do_requestSummary(self, session, params, context) -> DiscoverAgentResult:
        topics = list(session.recent_topics or [])
        if session.topic_title:
            topics.insert(0, session.topic_title)
        body = (
            "Résumé session : " + ", ".join(topics[:5])
            if topics
            else "Aucun historique de découverte en session."
        )
        self.emit(DiscoverEventKind.SUMMARY_READY.value, {})
        return DiscoverAgentResult(
            success=True,
            action="requestSummary",
            message=body,
            events=[DiscoverEventKind.SUMMARY_READY.value],
            result={"summary": body, "visibility": "SESSION", "persistent": False},
        )

    def _do_rememberPersistent(self, session, params, context) -> DiscoverAgentResult:
        return DiscoverAgentResult(
            success=True,
            action="rememberPersistent",
            message="Mémorisation persistante déléguée à MemoryEngine (orchestrator).",
            result={"visibility": "PERSISTENT", "delegated": True},
        )

    def _do_scheduleAutomation(self, session, params, context) -> DiscoverAgentResult:
        entry = {
            "id": str(uuid.uuid4())[:8],
            "title": params.get("title") or "Alerte Découvrir",
            "state": "SIMULATED",
            "scope": {
                "trend_id": session.trend_id,
                "category": session.category,
            },
        }
        session.automations.append(entry)
        self.emit(DiscoverEventKind.AUTOMATION_SCHEDULED.value, entry)
        return DiscoverAgentResult(
            success=True,
            action="scheduleAutomation",
            message="Automation préparée (session) — SchedulerEngine via automation agent.",
            events=[DiscoverEventKind.AUTOMATION_SCHEDULED.value],
            result=entry,
        )

    def _summarize(self, results: list[DiscoverAgentResult]) -> str:
        ok = sum(1 for r in results if r.success)
        return f"Exécution Découvrir : {ok}/{len(results)} étape(s) réussie(s)."
