"""Discover Phase 1 — Intelligence + 15 agents tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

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
from app.discover_action.discover_action_engine import DiscoverActionEngine
from app.discover_action.schemas import (
    DiscoverIntentKind,
    DiscoverPlanRequest,
    DiscoverResultStatus,
    DiscoverSessionSnapshot,
)
from app.memory.memory_engine import MemoryEngine


class DiscoverIntelligencePhase1Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = MemoryEngine(storage_path=Path(self.tmp.name) / "mem.json")
        self.engine = DiscoverActionEngine(memory_engine=self.memory)
        self.ctx = DiscoverSessionSnapshot(
            surface="discover",
            section="trends",
            user_id="u1",
            content_id="pub-1",
            trend_id="trend-ia",
            topic_title="Intelligence artificielle",
            category="ia",
            caption="Les robots apprennent plus vite",
            content_type="video",
            active_author="Neville",
            recent_topics=["IA", "Robotique", "Tech"],
            metadata={"engagement_count": 1200, "freshness": "high"},
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    # --- Intent ---
    def test_intent_open_trends(self) -> None:
        intent = DiscoverIntentAgent().resolve("Montre-moi les tendances IA")
        self.assertEqual(intent.kind, DiscoverIntentKind.OPEN_TRENDS)

    def test_intent_rankings(self) -> None:
        intent = DiscoverIntentAgent().resolve(
            "Montre-moi le classement des créateurs"
        )
        self.assertEqual(intent.kind, DiscoverIntentKind.OPEN_RANKINGS)

    def test_intent_settings(self) -> None:
        intent = DiscoverIntentAgent().resolve(
            "Ouvre les paramètres de découverte"
        )
        self.assertEqual(intent.kind, DiscoverIntentKind.OPEN_DISCOVER_SETTINGS)

    def test_intent_trend_analysis(self) -> None:
        intent = DiscoverIntentAgent().resolve(
            "Pourquoi cette publication est tendance ?"
        )
        self.assertEqual(intent.kind, DiscoverIntentKind.REQUEST_TREND_ANALYSIS)

    def test_intent_feedback(self) -> None:
        intent = DiscoverIntentAgent().resolve(
            "Je ne veux plus voir ce type de contenu"
        )
        self.assertEqual(intent.kind, DiscoverIntentKind.GIVE_FEEDBACK)
        self.assertTrue(intent.slots.get("negative"))

    # --- Context ---
    def test_context_active_content(self) -> None:
        snap = DiscoverContextAgent().build(self.ctx, user_id="u1")
        self.assertEqual(snap.content_id, "pub-1")
        self.assertEqual(snap.section, "trends")
        self.assertEqual(snap.active_author, "Neville")

    def test_context_follow_up_celle_ci(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Pourquoi celle-ci est tendance ?",
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertIn(
            r.intent.kind,
            {
                DiscoverIntentKind.REQUEST_TREND_ANALYSIS,
                DiscoverIntentKind.REQUEST_CONTENT_INSIGHT,
                DiscoverIntentKind.FOLLOW_UP,
            },
        )
        self.assertEqual(r.context.content_id, "pub-1")

    # --- Specialized agents ---
    def test_trend_agent_grounded(self) -> None:
        result = TrendAgent().list_trends(self.ctx)
        self.assertTrue(result.success)
        self.assertIn("IA", result.result["trends"])

    def test_trend_agent_no_invention(self) -> None:
        empty = DiscoverSessionSnapshot()
        result = TrendAgent().list_trends(empty)
        self.assertEqual(result.availability, "INSUFFICIENT_DATA")
        self.assertEqual(result.result["trends"], [])

    def test_trend_analysis_facts_vs_interpretation(self) -> None:
        result = TrendAnalysisAgent().analyze(self.ctx)
        self.assertTrue(result.measured_facts)
        self.assertTrue(result.interpretations)
        self.assertIn("Engagement mesuré", result.measured_facts[0])

    def test_ranking_ambiguity(self) -> None:
        result = RankingAgent().resolve("Montre-moi le classement", self.ctx)
        self.assertTrue(result.needs_clarification)
        self.assertIn("creators", result.result["candidates"])

    def test_ranking_creators(self) -> None:
        result = RankingAgent().resolve(
            "Classement des créateurs", self.ctx
        )
        self.assertTrue(result.success)
        self.assertEqual(result.result["ranking"], "creators")

    def test_search(self) -> None:
        result = DiscoverSearchAgent().search("robotique IA", self.ctx)
        self.assertTrue(result.success)

    def test_content(self) -> None:
        result = DiscoverContentAgent().describe(self.ctx)
        self.assertEqual(result.result["content_type"], "video")

    def test_content_insight(self) -> None:
        result = ContentInsightAgent().insight(self.ctx)
        self.assertTrue(result.success)
        self.assertIn("summary", result.result)
        self.assertTrue(
            any("Origine" in u or "origine" in u.lower() for u in result.uncertainty)
            or result.result.get("source_context")
        )

    def test_recommendation(self) -> None:
        result = DiscoverRecommendationAgent().recommend(self.ctx)
        self.assertTrue(result.success)

    def test_category_filter(self) -> None:
        result = DiscoverCategoryAgent().apply_filter(self.ctx, "ia")
        self.assertTrue(result.success)
        self.assertEqual(result.result["category"], "ia")

    def test_preference_read_write(self) -> None:
        pref = DiscoverPreferenceAgent(self.engine.session_store)
        updated = pref.update("u1", {"language": "FR"})
        self.assertTrue(updated.success)
        read = pref.read("u1")
        self.assertEqual(read.result["preferences"].get("language"), "FR")

    def test_feedback_blocks_category(self) -> None:
        pref = DiscoverPreferenceAgent(self.engine.session_store)
        fb = DiscoverFeedbackAgent().apply(
            self.ctx, negative=True, preference_agent=pref
        )
        self.assertTrue(fb.success)
        self.assertIn("ia", pref.read("u1").result["preferences"]["blocked_categories"])

    def test_safety_unavailable(self) -> None:
        snap = DiscoverSessionSnapshot(metadata={"removed": True})
        denied = DiscoverSafetyQualityAgent().check(snap)
        self.assertIsNotNone(denied)
        self.assertFalse(denied.success)

    def test_memory_summary_session_only(self) -> None:
        result = DiscoverMemorySummaryAgent(
            memory_engine=self.memory, session_store=self.engine.session_store
        ).summarize(self.ctx)
        self.assertTrue(result.success)
        self.assertFalse(result.result["persistent"])
        self.assertEqual(result.result["visibility"], "SESSION")

    # --- Orchestrator ---
    def test_orchestrator_trends(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre-moi les tendances",
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.OPEN_TRENDS)
        self.assertEqual(r.status, DiscoverResultStatus.READY)
        self.assertIn("intent", r.observation["pipeline"])

    def test_orchestrator_ranking_ambiguous(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre-moi le classement",
                user_id="u1",
                context=DiscoverSessionSnapshot(section="trends"),
            )
        )
        self.assertEqual(r.status, DiscoverResultStatus.AMBIGUOUS)

    def test_orchestrator_multi_agent(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text=(
                    "Trouve les contenus IA tendance et montre-moi "
                    "les créateurs les plus présents dans cette tendance"
                ),
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.MULTI_STEP)
        self.assertIn("multi_agent", r.observation["pipeline"])

    def test_orchestrator_insight_plus_similar(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text=(
                    "Pourquoi cette publication est tendance et "
                    "montre-moi d'autres contenus similaires"
                ),
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.MULTI_STEP)
        pipeline = r.observation["pipeline"]
        self.assertTrue(
            "trend_analysis" in pipeline or "content_insight" in pipeline
        )

    def test_privacy_no_private_leak(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre mon message privé",
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertEqual(r.status, DiscoverResultStatus.DENIED)

    def test_preference_coherence(self) -> None:
        r1 = self.engine.handle(
            DiscoverPlanRequest(
                text="Ouvre les paramètres",
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertEqual(r1.intent.kind, DiscoverIntentKind.OPEN_DISCOVER_SETTINGS)
        r2 = self.engine.handle(
            DiscoverPlanRequest(
                text="Change mes préférences de découverte",
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertEqual(
            r2.intent.kind, DiscoverIntentKind.CHANGE_DISCOVER_PREFERENCE
        )


if __name__ == "__main__":
    unittest.main()
