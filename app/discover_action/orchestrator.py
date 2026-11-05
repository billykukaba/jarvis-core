"""DiscoverOrchestrator — multi-agent Discover intelligence (OMNI Core).

Pipeline: Intent → Context → Safety → specialized agents → Plan
         → Action Layer (execute=True) → Result
Phase 2: execution + automation (SchedulerEngine) + confirmation.
"""

from __future__ import annotations

import logging
import uuid
from threading import Lock
from typing import Any

from app.discover_action.action_layer import DiscoverActionLayer
from app.discover_action.agents import (
    ContentInsightAgent,
    DiscoverCategoryAgent,
    DiscoverContentAgent,
    DiscoverContextAgent,
    DiscoverFeedbackAgent,
    DiscoverIntentAgent,
    DiscoverMemorySummaryAgent,
    DiscoverPreferenceAgent,
    DiscoverRecommendationAgent,
    DiscoverSafetyQualityAgent,
    DiscoverSearchAgent,
    RankingAgent,
    TrendAgent,
    TrendAnalysisAgent,
)
from app.discover_action.automation import DiscoverAutomationAgent
from app.discover_action.permissions import DiscoverPermissionGate
from app.discover_action.schemas import (
    DiscoverAgentKind,
    DiscoverError,
    DiscoverEventDispatchRequest,
    DiscoverEventDispatchResponse,
    DiscoverIntentKind,
    DiscoverOrchestrationResult,
    DiscoverPlanModel,
    DiscoverPlanRequest,
    DiscoverPlanState,
    DiscoverPlanStepModel,
    DiscoverResultStatus,
    DiscoverSection,
    DiscoverSessionSnapshot,
)
from app.discover_action.session_store import DiscoverSessionStore

logger = logging.getLogger("omni.discover.orchestrator")


class DiscoverOrchestrator:
    """Coordinates the 15 Discover specialized agents + Action Layer."""

    kind = DiscoverAgentKind.ORCHESTRATOR

    def __init__(
        self,
        memory_engine: Any | None = None,
        context_engine: Any | None = None,
        content_preview_engine: Any | None = None,
        recommendation_engine: Any | None = None,
        scheduler_engine: Any | None = None,
    ) -> None:
        self._lock = Lock()
        self._plans: dict[str, DiscoverPlanModel] = {}
        self._pending_ambiguity: dict[str, dict[str, Any]] = {}

        self.session_store = DiscoverSessionStore()
        self.permissions = DiscoverPermissionGate()
        self.intent_agent = DiscoverIntentAgent()
        self.context_agent = DiscoverContextAgent(context_engine)
        self.trend_agent = TrendAgent()
        self.trend_analysis = TrendAnalysisAgent()
        self.ranking_agent = RankingAgent()
        self.search_agent = DiscoverSearchAgent()
        self.content_agent = DiscoverContentAgent()
        self.content_insight = ContentInsightAgent(content_preview_engine)
        self.recommendation = DiscoverRecommendationAgent(recommendation_engine)
        self.category_agent = DiscoverCategoryAgent()
        self.preference_agent = DiscoverPreferenceAgent(self.session_store)
        self.feedback_agent = DiscoverFeedbackAgent()
        self.safety = DiscoverSafetyQualityAgent()
        self.memory_summary = DiscoverMemorySummaryAgent(
            memory_engine=memory_engine, session_store=self.session_store
        )
        self.automation = DiscoverAutomationAgent(scheduler_engine)
        self.action_layer = DiscoverActionLayer(
            permission_gate=self.permissions,
            specialist_runner=self._specialist_for_step,
        )

    def handle(self, request: DiscoverPlanRequest) -> DiscoverOrchestrationResult:
        observation: dict[str, Any] = {
            "pipeline": ["orchestrator"],
            "phase": "2_action" if request.execute else "1_intelligence",
            "surface": "discover",
        }

        if request.selected_candidate and request.pending_ambiguity_id:
            return self._resolve_ambiguity(request, observation)

        context = self.context_agent.build(
            request.context,
            user_id=request.user_id,
            session_store=self.session_store,
        )
        # Align publication_id with content_id when absent
        if context.content_id and not context.publication_id:
            context.publication_id = context.content_id
        observation["pipeline"].append("context")
        observation["section"] = context.section

        n0 = (request.text or "").lower()
        if (
            "message prive" in n0
            or "message privé" in n0
            or "conversation privee" in n0
            or "conversation privée" in n0
        ):
            denied = self.safety.deny_private()
            return DiscoverOrchestrationResult(
                status=DiscoverResultStatus.DENIED,
                message=denied.message,
                context=context,
                observation=observation,
                events=list(denied.events),
            )

        # Automation shortcut (reuses SchedulerEngine adapter)
        if self.automation.is_automation_utterance(request.text):
            intent = self.intent_agent.resolve(
                request.text,
                has_pending_confirmation=bool(request.pending_plan_id),
                last_content_id=context.content_id,
            )
            # Force schedule intent when automation phrasing detected
            from app.discover_action.schemas import DiscoverIntentModel

            intent = DiscoverIntentModel(
                kind=DiscoverIntentKind.SCHEDULE_AUTOMATION,
                confidence=0.9,
                slots={"utterance": request.text},
                raw=request.text,
            )
            observation["pipeline"].append("intent")
            observation["intent"] = intent.kind.value
            plan = self._build_plan(
                intent=intent, context=context, observation=observation
            )
            if request.execute and not plan.require_confirmation:
                auto = self.automation.schedule(
                    user_id=request.user_id,
                    text=request.text,
                    trend_id=context.trend_id,
                    category=context.category,
                )
                plan.results.append(auto)
                plan.events.extend(auto.events or [])
                observation["pipeline"].append("automation")
                plan.state = DiscoverPlanState.COMPLETED
                with self._lock:
                    self._plans[plan.plan_id] = plan
                return DiscoverOrchestrationResult(
                    status=DiscoverResultStatus.SUCCESS,
                    message=auto.message,
                    intent=intent,
                    context=context,
                    plan=plan,
                    events=list(plan.events),
                    observation=observation,
                )
            with self._lock:
                self._plans[plan.plan_id] = plan
            return DiscoverOrchestrationResult(
                status=(
                    DiscoverResultStatus.NEEDS_CONFIRMATION
                    if plan.require_confirmation
                    else DiscoverResultStatus.READY
                ),
                message=plan.message,
                intent=intent,
                context=context,
                plan=plan,
                confirmation_prompt=plan.confirmation_prompt,
                observation=observation,
            )

        intent = self.intent_agent.resolve(
            request.text,
            has_pending_confirmation=bool(request.pending_plan_id),
            last_content_id=context.content_id,
        )
        observation["pipeline"].append("intent")
        observation["intent"] = intent.kind.value

        if intent.kind == DiscoverIntentKind.CONFIRM and request.pending_plan_id:
            return self._confirm(request, observation)
        if intent.kind == DiscoverIntentKind.CANCEL:
            if request.pending_plan_id:
                self.action_layer.cancel(request.pending_plan_id)
            return DiscoverOrchestrationResult(
                status=DiscoverResultStatus.CANCELLED,
                message="Action annulée.",
                intent=intent,
                context=context,
                observation=observation,
            )

        unsafe = self.safety.check(context)
        if unsafe is not None and not unsafe.success:
            observation["pipeline"].append("safety_quality")
            return DiscoverOrchestrationResult(
                status=DiscoverResultStatus.NOT_AVAILABLE,
                message=unsafe.message,
                intent=intent,
                context=context,
                observation=observation,
            )

        plan = self._build_plan(intent=intent, context=context, observation=observation)

        # Soft intelligence (always) — specialists enrich plan before/without execute
        soft = self._run_specialists(intent, context, observation)
        plan.results.extend(soft)
        for r in soft:
            plan.events.extend(r.events or [])

        if any(r.needs_clarification for r in soft):
            amb = next(r for r in soft if r.needs_clarification)
            amb_id = str(uuid.uuid4())
            with self._lock:
                self._pending_ambiguity[amb_id] = {
                    "text": request.text,
                    "context": context,
                    "candidates": amb.result.get("candidates") or [],
                }
            return DiscoverOrchestrationResult(
                status=DiscoverResultStatus.AMBIGUOUS,
                message=amb.message,
                intent=intent,
                context=context,
                plan=plan,
                clarification=amb.message,
                observation={**observation, "pending_ambiguity_id": amb_id},
            )

        # Update conversation / focus context from soft insight
        for r in soft:
            if r.action in {
                "contentInsight",
                "requestContentInsight",
            } and r.result.get("conversation_context_id"):
                context.conversation_context_id = r.result["conversation_context_id"]

        self.session_store.set_focus(
            request.user_id,
            content_id=context.content_id,
            trend_id=context.trend_id,
            category=context.category,
            section=context.section,
            ranking=context.active_ranking,
            conversation_context_id=context.conversation_context_id,
        )

        with self._lock:
            self._plans[plan.plan_id] = plan

        status = DiscoverResultStatus.READY
        if plan.require_confirmation:
            status = DiscoverResultStatus.NEEDS_CONFIRMATION
        if intent.kind == DiscoverIntentKind.UNKNOWN:
            status = DiscoverResultStatus.FAILED

        progress: list[dict[str, Any]] = []
        if (
            request.execute
            and status == DiscoverResultStatus.READY
            and plan.steps
            and not plan.require_confirmation
        ):
            observation["pipeline"].append("action_layer")
            # Seed soft specialist context into action session
            self.action_layer.seed_from_snapshot(request.user_id, context)
            plan = self.action_layer.execute_plan(
                plan,
                user_id=request.user_id,
                context=context,
                confirmed=False,
            )
            progress = list(plan.history or [])
            # Sync session prefs back to context
            sess = self.action_layer.get_session(request.user_id)
            context.section = sess.section
            context.category = sess.category or context.category
            context.active_ranking = sess.active_ranking or context.active_ranking
            context.filters = list(sess.filters)
            context.preferences = dict(sess.preferences)
            context.allowed_categories = list(sess.allowed_categories)
            context.blocked_categories = list(sess.blocked_categories)
            context.conversation_context_id = (
                sess.conversation_context_id or context.conversation_context_id
            )
            self.session_store.update_preferences(
                request.user_id,
                {
                    **sess.preferences,
                    "allowed_categories": sess.allowed_categories,
                    "blocked_categories": sess.blocked_categories,
                },
            )
            if plan.state == DiscoverPlanState.COMPLETED:
                status = DiscoverResultStatus.SUCCESS
            elif plan.state == DiscoverPlanState.PARTIAL:
                status = DiscoverResultStatus.PARTIAL_SUCCESS
            elif plan.state == DiscoverPlanState.WAITING_FOR_CONFIRMATION:
                status = DiscoverResultStatus.NEEDS_CONFIRMATION
            elif plan.state == DiscoverPlanState.CANCELLED:
                status = DiscoverResultStatus.CANCELLED
            else:
                status = DiscoverResultStatus.FAILED
            with self._lock:
                self._plans[plan.plan_id] = plan

        return DiscoverOrchestrationResult(
            status=status,
            message=plan.message or self._default_message(intent),
            intent=intent,
            context=context,
            plan=plan,
            confirmation_prompt=plan.confirmation_prompt,
            events=list(dict.fromkeys(plan.events)),
            observation=observation,
            progress=progress,
        )

    def plan_from_utterance(
        self, request: DiscoverPlanRequest
    ) -> DiscoverOrchestrationResult:
        return self.handle(
            DiscoverPlanRequest(
                text=request.text,
                user_id=request.user_id,
                context=request.context,
                execute=False,
                surface=request.surface,
            )
        )

    def resolve_intent(self, text: str, *, content_id: str | None = None) -> dict:
        from dataclasses import asdict

        return asdict(
            self.intent_agent.resolve(text, last_content_id=content_id)
        )

    def dispatch_event(
        self, request: DiscoverEventDispatchRequest
    ) -> DiscoverEventDispatchResponse:
        if request.event:
            self.session_store.add_fact(
                request.user_id,
                kind="event",
                text=request.event,
                metadata=dict(request.payload or {}),
            )
        return DiscoverEventDispatchResponse(
            acknowledged=True,
            event=request.event,
            message=f"Événement {request.event} enregistré (session).",
        )

    def _specialist_for_step(self, step, context, user_id: str):
        action = step.action
        snap = context or DiscoverSessionSnapshot(user_id=user_id)
        if action == "analyzeTrend":
            return self.trend_analysis.analyze(snap)
        if action in {
            "requestContentInsight",
            "askAboutContent",
            "discussContent",
        }:
            return self.content_insight.insight(snap)
        if action == "askFollowUpAboutContent":
            # Prefer ContentPreview follow-up when conversation id exists
            if (
                self.content_insight._preview is not None
                and snap.conversation_context_id
            ):
                try:
                    from app.content_preview.content_preview_engine import (
                        ContentFollowUpRequest,
                    )

                    q = str(
                        (step.parameters or {}).get("utterance")
                        or (step.parameters or {}).get("query")
                        or ""
                    )
                    fu = self.content_insight._preview.follow_up(
                        ContentFollowUpRequest(
                            conversation_context_id=snap.conversation_context_id,
                            question=q,
                            user_id=user_id,
                        )
                    )
                    data = fu.to_dict() if hasattr(fu, "to_dict") else dict(fu)
                    from app.discover_action.schemas import DiscoverAgentResult

                    return DiscoverAgentResult(
                        success=True,
                        action=action,
                        message=data.get("answer") or "Suivi Aperçu IA.",
                        agent=DiscoverAgentKind.CONTENT_INSIGHT.value,
                        result=data,
                    )
                except Exception:
                    pass
            return self.content_insight.insight(snap)
        if action in {"requestRecommendations", "explainRecommendation"}:
            rec = self.recommendation.recommend(snap)
            if action == "explainRecommendation":
                items = rec.result.get("items") or []
                reasons = []
                if items:
                    reasons = list(items[0].get("reason_signals") or []) or [
                        f"category={items[0].get('category')}",
                        "grounded=session_preferences",
                    ]
                from app.discover_action.schemas import DiscoverAgentResult

                return DiscoverAgentResult(
                    success=True,
                    action=action,
                    message="Explication grounded (signaux disponibles uniquement).",
                    measured_facts=reasons,
                    result={"reasons": reasons, "items": items},
                )
            return rec
        if action.startswith("search"):
            return self.search_agent.search(
                (step.parameters or {}).get("query") or "", snap
            )
        if action in {"inspectContent"}:
            return self.content_agent.describe(snap)
        if action == "inspectTrend":
            return self.trend_agent.list_trends(snap)
        if action == "requestSummary":
            return self.memory_summary.summarize(snap)
        from app.discover_action.schemas import DiscoverAgentResult

        return DiscoverAgentResult(
            success=False,
            action=action,
            message="Spécialiste non câblé pour cette action.",
            code="no_specialist",
        )

    def _run_specialists(self, intent, context, observation: dict):
        results = []
        kind = intent.kind
        pipeline = intent.slots.get("pipeline") or []

        if kind == DiscoverIntentKind.MULTI_STEP:
            observation["pipeline"].append("multi_agent")
            if "trend" in pipeline:
                results.append(
                    self.trend_agent.list_trends(
                        context, intent.slots.get("query")
                    )
                )
                observation["pipeline"].append("trend")
            if "search" in pipeline:
                results.append(
                    self.search_agent.search(
                        intent.slots.get("query") or intent.raw, context
                    )
                )
                observation["pipeline"].append("search")
            if "ranking" in pipeline:
                results.append(self.ranking_agent.resolve(intent.raw, context))
                observation["pipeline"].append("ranking")
            if "content" in pipeline:
                results.append(self.content_agent.describe(context))
                observation["pipeline"].append("content")
            if "insight" in pipeline:
                results.append(self.content_insight.insight(context))
                observation["pipeline"].append("content_insight")
            if "trend_analysis" in pipeline:
                results.append(self.trend_analysis.analyze(context))
                observation["pipeline"].append("trend_analysis")
            if "recommendation" in pipeline:
                results.append(self.recommendation.recommend(context))
                observation["pipeline"].append("recommendation")
            return results

        if kind == DiscoverIntentKind.OPEN_TRENDS:
            results.append(
                self.trend_agent.list_trends(context, intent.slots.get("query"))
            )
            observation["pipeline"].append("trend")
            context.section = DiscoverSection.TRENDS.value
        elif kind == DiscoverIntentKind.REQUEST_TREND_ANALYSIS:
            results.append(self.trend_analysis.analyze(context))
            observation["pipeline"].append("trend_analysis")
        elif kind == DiscoverIntentKind.OPEN_RANKINGS:
            results.append(self.ranking_agent.resolve(intent.raw, context))
            observation["pipeline"].append("ranking")
            if results[-1].success:
                context.section = DiscoverSection.RANKINGS.value
                context.active_ranking = results[-1].result.get("ranking")
        elif kind == DiscoverIntentKind.SEARCH_DISCOVER:
            results.append(
                self.search_agent.search(
                    intent.slots.get("query") or intent.raw, context
                )
            )
            observation["pipeline"].append("search")
        elif kind in {
            DiscoverIntentKind.REQUEST_CONTENT_INSIGHT,
            DiscoverIntentKind.FOLLOW_UP,
            DiscoverIntentKind.OPEN_CONTENT,
        }:
            results.append(self.content_agent.describe(context))
            results.append(self.content_insight.insight(context))
            observation["pipeline"].extend(["content", "content_insight"])
        elif kind == DiscoverIntentKind.REQUEST_RECOMMENDATION:
            results.append(self.recommendation.recommend(context))
            observation["pipeline"].append("recommendation")
        elif kind == DiscoverIntentKind.EXPLAIN_RECOMMENDATION:
            results.append(self.recommendation.recommend(context))
            observation["pipeline"].append("recommendation")
        elif kind == DiscoverIntentKind.FILTER_CONTENT:
            results.append(
                self.category_agent.apply_filter(
                    context, intent.slots.get("category")
                )
            )
            if results[-1].success:
                context.category = results[-1].result.get("category")
                self.session_store.set_focus(
                    context.user_id, category=context.category
                )
            observation["pipeline"].append("category")
        elif kind == DiscoverIntentKind.OPEN_DISCOVER_SETTINGS:
            results.append(self.preference_agent.open_settings())
            context.section = DiscoverSection.SETTINGS.value
            observation["pipeline"].append("preference")
        elif kind == DiscoverIntentKind.CHANGE_DISCOVER_PREFERENCE:
            results.append(
                self.preference_agent.update(
                    context.user_id, {"last_change": intent.raw}
                )
            )
            observation["pipeline"].append("preference")
        elif kind == DiscoverIntentKind.GIVE_FEEDBACK:
            results.append(
                self.feedback_agent.apply(
                    context,
                    negative=bool(intent.slots.get("negative")),
                    preference_agent=self.preference_agent,
                )
            )
            observation["pipeline"].extend(["feedback", "preference"])
        elif kind == DiscoverIntentKind.REQUEST_SUMMARY:
            results.append(self.memory_summary.summarize(context))
            observation["pipeline"].append("memory_summary")
        elif kind == DiscoverIntentKind.REMEMBER:
            results.append(
                self.memory_summary.remember(context.user_id, intent.raw)
            )
            observation["pipeline"].append("memory_summary")
        elif kind in {
            DiscoverIntentKind.FOLLOW_TOPIC,
            DiscoverIntentKind.UNFOLLOW_TOPIC,
        }:
            results.append(
                self.feedback_agent.apply(
                    context,
                    negative=kind == DiscoverIntentKind.UNFOLLOW_TOPIC,
                    preference_agent=self.preference_agent,
                )
            )
            observation["pipeline"].append("feedback")
        else:
            observation["pipeline"].append("unknown")

        return results

    def _build_plan(self, *, intent, context, observation) -> DiscoverPlanModel:
        plan_id = str(uuid.uuid4())
        steps: list[DiscoverPlanStepModel] = []
        message = ""
        require_confirmation = False
        confirmation_prompt = None

        def step(
            action: str,
            agent: DiscoverAgentKind,
            label: str,
            *,
            params: dict | None = None,
            depends_on: list[str] | None = None,
            parallel_group: str | None = None,
        ) -> DiscoverPlanStepModel:
            return DiscoverPlanStepModel(
                step_id=str(uuid.uuid4())[:8],
                action=action,
                agent=agent,
                label=label,
                parameters=dict(params or intent.slots or {}),
                depends_on=list(depends_on or []),
                parallel_group=parallel_group,
            )

        if intent.kind == DiscoverIntentKind.MULTI_STEP:
            pipeline = intent.slots.get("pipeline") or []
            prev: str | None = None
            if "search" in pipeline:
                s = step(
                    "searchDiscover",
                    DiscoverAgentKind.SEARCH,
                    "Rechercher",
                    parallel_group="wave1",
                )
                steps.append(s)
                prev = s.step_id
            if "trend" in pipeline:
                s = step(
                    "inspectTrend",
                    DiscoverAgentKind.TREND,
                    "Inspecter tendances",
                    depends_on=[prev] if prev else None,
                    parallel_group="wave2",
                )
                steps.append(s)
                prev = s.step_id
            if "insight" in pipeline:
                s = step(
                    "requestContentInsight",
                    DiscoverAgentKind.CONTENT_INSIGHT,
                    "Aperçu IA",
                    depends_on=[prev] if prev else None,
                )
                steps.append(s)
                prev = s.step_id
            if "trend_analysis" in pipeline:
                s = step(
                    "analyzeTrend",
                    DiscoverAgentKind.TREND_ANALYSIS,
                    "Analyser tendance",
                    depends_on=[prev] if prev else None,
                )
                steps.append(s)
                prev = s.step_id
            if "ranking" in pipeline:
                s = step(
                    "openRanking",
                    DiscoverAgentKind.RANKING,
                    "Ouvrir classement",
                    depends_on=[prev] if prev else None,
                    params={"ranking": context.active_ranking or "creators"},
                )
                steps.append(s)
                prev = s.step_id
            if "content" in pipeline:
                s = step(
                    "inspectContent",
                    DiscoverAgentKind.CONTENT,
                    "Inspecter contenu",
                    depends_on=[prev] if prev else None,
                    parallel_group="wave_content",
                )
                steps.append(s)
                prev = s.step_id
            if "recommendation" in pipeline:
                s = step(
                    "requestRecommendations",
                    DiscoverAgentKind.RECOMMENDATION,
                    "Recommander",
                    depends_on=[prev] if prev else None,
                )
                steps.append(s)
            message = "Plan multi-agents Découvrir prêt."
        else:
            mapping = {
                DiscoverIntentKind.OPEN_TRENDS: (
                    "openTrends",
                    DiscoverAgentKind.TREND,
                    "Ouvrir Tendances",
                ),
                DiscoverIntentKind.OPEN_RANKINGS: (
                    "openRanking",
                    DiscoverAgentKind.RANKING,
                    "Ouvrir Classements",
                ),
                DiscoverIntentKind.OPEN_DISCOVER_SETTINGS: (
                    "openDiscoverSettings",
                    DiscoverAgentKind.PREFERENCE,
                    "Ouvrir Paramètres Découvrir",
                ),
                DiscoverIntentKind.SEARCH_DISCOVER: (
                    "searchDiscover",
                    DiscoverAgentKind.SEARCH,
                    "Rechercher dans Découvrir",
                ),
                DiscoverIntentKind.REQUEST_TREND_ANALYSIS: (
                    "analyzeTrend",
                    DiscoverAgentKind.TREND_ANALYSIS,
                    "Analyser la tendance",
                ),
                DiscoverIntentKind.REQUEST_CONTENT_INSIGHT: (
                    "requestContentInsight",
                    DiscoverAgentKind.CONTENT_INSIGHT,
                    "Aperçu IA du contenu",
                ),
                DiscoverIntentKind.FOLLOW_UP: (
                    "askFollowUpAboutContent",
                    DiscoverAgentKind.CONTENT_INSIGHT,
                    "Suivi Aperçu IA",
                ),
                DiscoverIntentKind.OPEN_CONTENT: (
                    "openContent",
                    DiscoverAgentKind.CONTENT,
                    "Ouvrir le contenu",
                ),
                DiscoverIntentKind.REQUEST_RECOMMENDATION: (
                    "requestRecommendations",
                    DiscoverAgentKind.RECOMMENDATION,
                    "Recommandations",
                ),
                DiscoverIntentKind.EXPLAIN_RECOMMENDATION: (
                    "explainRecommendation",
                    DiscoverAgentKind.RECOMMENDATION,
                    "Expliquer la recommandation",
                ),
                DiscoverIntentKind.FILTER_CONTENT: (
                    "applyCategory",
                    DiscoverAgentKind.CATEGORY,
                    "Filtrer par catégorie",
                ),
                DiscoverIntentKind.GIVE_FEEDBACK: (
                    "showLessLikeThis"
                    if intent.slots.get("negative")
                    else "showMoreLikeThis",
                    DiscoverAgentKind.FEEDBACK,
                    "Appliquer le retour",
                ),
                DiscoverIntentKind.REQUEST_SUMMARY: (
                    "requestSummary",
                    DiscoverAgentKind.MEMORY_SUMMARY,
                    "Résumer la découverte",
                ),
                DiscoverIntentKind.REMEMBER: (
                    "rememberPersistent",
                    DiscoverAgentKind.MEMORY_SUMMARY,
                    "Mémoriser explicitement",
                ),
                DiscoverIntentKind.CHANGE_DISCOVER_PREFERENCE: (
                    "updateDiscoverPreference",
                    DiscoverAgentKind.PREFERENCE,
                    "Modifier préférence Découvrir",
                ),
                DiscoverIntentKind.FOLLOW_TOPIC: (
                    "followTrend",
                    DiscoverAgentKind.FEEDBACK,
                    "Suivre la tendance",
                ),
                DiscoverIntentKind.UNFOLLOW_TOPIC: (
                    "showLessLikeThis",
                    DiscoverAgentKind.FEEDBACK,
                    "Ne plus suivre",
                ),
                DiscoverIntentKind.SCHEDULE_AUTOMATION: (
                    "scheduleAutomation",
                    DiscoverAgentKind.ORCHESTRATOR,
                    "Planifier une alerte Découvrir",
                ),
                DiscoverIntentKind.REPORT_CONTENT: (
                    "reportContent",
                    DiscoverAgentKind.SAFETY_QUALITY,
                    "Signaler le contenu",
                ),
            }
            if intent.kind in mapping:
                action, agent, label = mapping[intent.kind]
                params = dict(intent.slots or {})
                if intent.kind == DiscoverIntentKind.OPEN_RANKINGS:
                    params.setdefault("ranking", context.active_ranking)
                steps.append(step(action, agent, label, params=params))
                message = f"Plan Découvrir prêt ({intent.kind.value})."
                if intent.kind in {
                    DiscoverIntentKind.REMEMBER,
                    DiscoverIntentKind.CHANGE_DISCOVER_PREFERENCE,
                    DiscoverIntentKind.FOLLOW_TOPIC,
                    DiscoverIntentKind.SCHEDULE_AUTOMATION,
                    DiscoverIntentKind.REPORT_CONTENT,
                }:
                    require_confirmation = True
                    confirmation_prompt = f"Confirmer : {label} ?"
            elif intent.kind == DiscoverIntentKind.UNKNOWN:
                message = "Je n'ai pas compris l'intention Découvrir."
                return DiscoverPlanModel(
                    plan_id=plan_id,
                    state=DiscoverPlanState.FAILED,
                    message=message,
                    intent=intent,
                )
            else:
                steps.append(
                    step("openTrends", DiscoverAgentKind.TREND, "Ouvrir Tendances")
                )
                message = "Plan Découvrir prêt."

        return DiscoverPlanModel(
            plan_id=plan_id,
            state=(
                DiscoverPlanState.WAITING_FOR_CONFIRMATION
                if require_confirmation
                else DiscoverPlanState.READY
            ),
            steps=steps,
            require_confirmation=require_confirmation,
            confirmation_prompt=confirmation_prompt,
            message=message,
            intent=intent,
        )

    def _default_message(self, intent) -> str:
        return f"Plan Découvrir prêt ({intent.kind.value})."

    def _confirm(self, request, observation):
        plan = self._plans.get(request.pending_plan_id or "")
        if not plan:
            return DiscoverOrchestrationResult(
                status=DiscoverResultStatus.FAILED,
                message="Aucun plan en attente.",
                observation=observation,
                error=DiscoverError(
                    code="no_pending_plan", message="Plan introuvable"
                ),
            )
        if request.confirm is False:
            plan.state = DiscoverPlanState.CANCELLED
            self.action_layer.cancel(plan.plan_id)
            return DiscoverOrchestrationResult(
                status=DiscoverResultStatus.CANCELLED,
                message="Plan annulé.",
                plan=plan,
                observation=observation,
            )
        plan.state = DiscoverPlanState.READY
        plan.require_confirmation = False
        context = request.context
        progress: list[dict[str, Any]] = []
        if request.execute and plan.steps:
            observation["pipeline"].append("action_layer")
            plan = self.action_layer.execute_plan(
                plan,
                user_id=request.user_id,
                context=context,
                confirmed=True,
            )
            progress = list(plan.history or [])
            if plan.intent and plan.intent.kind == DiscoverIntentKind.REMEMBER:
                mem = self.memory_summary.remember(
                    request.user_id, plan.intent.raw or ""
                )
                plan.results.append(mem)
            status = (
                DiscoverResultStatus.SUCCESS
                if plan.state == DiscoverPlanState.COMPLETED
                else DiscoverResultStatus.PARTIAL_SUCCESS
                if plan.state == DiscoverPlanState.PARTIAL
                else DiscoverResultStatus.FAILED
            )
            with self._lock:
                self._plans[plan.plan_id] = plan
            return DiscoverOrchestrationResult(
                status=status,
                message=plan.message or "Plan confirmé et exécuté.",
                plan=plan,
                intent=plan.intent,
                context=context,
                observation=observation,
                progress=progress,
            )
        if plan.intent and plan.intent.kind == DiscoverIntentKind.REMEMBER:
            mem = self.memory_summary.remember(
                request.user_id, plan.intent.raw or ""
            )
            plan.results.append(mem)
        with self._lock:
            self._plans[plan.plan_id] = plan
        return DiscoverOrchestrationResult(
            status=DiscoverResultStatus.READY,
            message="Plan confirmé — prêt à exécuter (execute=True).",
            plan=plan,
            intent=plan.intent,
            observation=observation,
        )

    def _resolve_ambiguity(self, request, observation):
        pending = self._pending_ambiguity.pop(
            request.pending_ambiguity_id or "", None
        )
        if not pending:
            return DiscoverOrchestrationResult(
                status=DiscoverResultStatus.FAILED,
                message="Ambiguïté expirée.",
                observation=observation,
            )
        ctx = pending.get("context") or request.context
        if isinstance(ctx, DiscoverSessionSnapshot):
            ctx.active_ranking = request.selected_candidate
        return self.handle(
            DiscoverPlanRequest(
                text=pending["text"],
                user_id=request.user_id,
                context=ctx,
                execute=request.execute,
                surface=request.surface,
            )
        )
