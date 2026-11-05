"""Discover Phase 2 — Action Layer + multi-agent execution + automation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.discover_action.action_layer import DiscoverActionLayer
from app.discover_action.discover_action_engine import DiscoverActionEngine
from app.discover_action.permissions import DiscoverPermissionGate
from app.discover_action.schemas import (
    DiscoverIntentKind,
    DiscoverPlanRequest,
    DiscoverPlanState,
    DiscoverResultStatus,
    DiscoverSessionSnapshot,
)
from app.memory.memory_engine import MemoryEngine


class DiscoverPhase2ActionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = MemoryEngine(storage_path=Path(self.tmp.name) / "mem.json")
        self.engine = DiscoverActionEngine(memory_engine=self.memory)
        self.ctx = DiscoverSessionSnapshot(
            surface="discover",
            section="trends",
            user_id="u1",
            content_id="pub-1",
            publication_id="pub-1",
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

    def test_open_trends_execute(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre-moi les tendances",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.OPEN_TRENDS)
        self.assertEqual(r.status, DiscoverResultStatus.SUCCESS)
        assert r.plan is not None
        self.assertEqual(r.plan.state, DiscoverPlanState.COMPLETED)
        self.assertTrue(any(x.success and x.action == "openTrends" for x in r.plan.results))
        self.assertIn("action_layer", r.observation["pipeline"])

    def test_ranking_ambiguous_no_execute(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre-moi le classement",
                user_id="u1",
                context=DiscoverSessionSnapshot(section="trends"),
                execute=True,
            )
        )
        self.assertEqual(r.status, DiscoverResultStatus.AMBIGUOUS)

    def test_ranking_creators_execute(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre-moi le classement des créateurs",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.OPEN_RANKINGS)
        self.assertEqual(r.status, DiscoverResultStatus.SUCCESS)
        sess = self.engine.action_layer.get_session("u1")
        self.assertEqual(sess.active_ranking, "creators")

    def test_search_execute(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Cherche les contenus sur l'IA robotique",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.SEARCH_DISCOVER)
        self.assertIn(
            r.status,
            {DiscoverResultStatus.SUCCESS, DiscoverResultStatus.PARTIAL_SUCCESS},
        )

    def test_trend_analysis_facts(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Pourquoi cette publication est tendance ?",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.REQUEST_TREND_ANALYSIS)
        analyzed = [x for x in (r.plan.results if r.plan else []) if x.action == "analyzeTrend"]
        self.assertTrue(analyzed)
        self.assertTrue(analyzed[0].measured_facts)
        self.assertTrue(analyzed[0].interpretations)

    def test_content_insight_and_follow_up_context(self) -> None:
        r1 = self.engine.handle(
            DiscoverPlanRequest(
                text="Aperçu IA",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertIn(
            r1.intent.kind,
            {
                DiscoverIntentKind.REQUEST_CONTENT_INSIGHT,
                DiscoverIntentKind.FOLLOW_UP,
            },
        )
        ctx2 = DiscoverSessionSnapshot(
            content_id="pub-1",
            caption=self.ctx.caption,
            content_type="video",
            active_author="Neville",
            topic_title=self.ctx.topic_title,
            category="ia",
            conversation_context_id=(
                r1.context.conversation_context_id if r1.context else None
            ),
            metadata=self.ctx.metadata,
        )
        r2 = self.engine.handle(
            DiscoverPlanRequest(
                text="Et l'auteur ?",
                user_id="u1",
                context=ctx2,
                execute=True,
            )
        )
        self.assertEqual(r2.context.content_id, "pub-1")
        self.assertIn(
            r2.intent.kind,
            {
                DiscoverIntentKind.FOLLOW_UP,
                DiscoverIntentKind.REQUEST_CONTENT_INSIGHT,
            },
        )

        r3 = self.engine.handle(
            DiscoverPlanRequest(
                text="Est-elle tendance ?",
                user_id="u1",
                context=ctx2,
                execute=True,
            )
        )
        self.assertIn(
            r3.intent.kind,
            {
                DiscoverIntentKind.REQUEST_TREND_ANALYSIS,
                DiscoverIntentKind.FOLLOW_UP,
                DiscoverIntentKind.REQUEST_CONTENT_INSIGHT,
            },
        )

        r4 = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre-moi des contenus similaires",
                user_id="u1",
                context=ctx2,
                execute=True,
            )
        )
        self.assertEqual(r4.intent.kind, DiscoverIntentKind.REQUEST_RECOMMENDATION)

    def test_multi_agent_execute(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text=(
                    "Pourquoi cette publication est tendance et "
                    "montre-moi d'autres contenus similaires"
                ),
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.MULTI_STEP)
        self.assertIn("multi_agent", r.observation["pipeline"])
        self.assertIn("action_layer", r.observation["pipeline"])
        assert r.plan is not None
        self.assertTrue(len(r.plan.steps) >= 2)
        # Dependencies present on later steps
        self.assertTrue(any(s.depends_on for s in r.plan.steps[1:]))

    def test_preference_needs_confirmation(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Change mes préférences de découverte",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(
            r.intent.kind, DiscoverIntentKind.CHANGE_DISCOVER_PREFERENCE
        )
        self.assertEqual(r.status, DiscoverResultStatus.NEEDS_CONFIRMATION)

    def test_preference_confirm_execute(self) -> None:
        r1 = self.engine.handle(
            DiscoverPlanRequest(
                text="Change mes préférences de découverte",
                user_id="u1",
                context=self.ctx,
                execute=False,
            )
        )
        self.assertEqual(r1.status, DiscoverResultStatus.NEEDS_CONFIRMATION)
        assert r1.plan is not None
        r2 = self.engine.handle(
            DiscoverPlanRequest(
                text="oui",
                user_id="u1",
                context=self.ctx,
                pending_plan_id=r1.plan.plan_id,
                confirm=True,
                execute=True,
            )
        )
        self.assertIn(
            r2.status,
            {DiscoverResultStatus.SUCCESS, DiscoverResultStatus.PARTIAL_SUCCESS},
        )

    def test_feedback_execute(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Je ne veux plus voir ce type de contenu",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.GIVE_FEEDBACK)
        self.assertEqual(r.status, DiscoverResultStatus.SUCCESS)
        sess = self.engine.action_layer.get_session("u1")
        self.assertTrue(
            any("ia" in c.lower() for c in sess.blocked_categories)
            or "ia" in (sess.preferences.get("blocked_categories") or [])
        )

    def test_safety_removed(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre-moi les tendances",
                user_id="u1",
                context=DiscoverSessionSnapshot(metadata={"removed": True}),
                execute=True,
            )
        )
        self.assertEqual(r.status, DiscoverResultStatus.NOT_AVAILABLE)

    def test_privacy_denied(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Montre mon message privé",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.status, DiscoverResultStatus.DENIED)

    def test_permission_viewer_denied_preference(self) -> None:
        gate = DiscoverPermissionGate()
        snap = DiscoverSessionSnapshot(metadata={"role": "viewer"})
        denied = gate.check("updateDiscoverPreference", snap)
        self.assertIsNotNone(denied)
        self.assertTrue(denied.permission_denied)

    def test_action_layer_cancel(self) -> None:
        layer = DiscoverActionLayer()
        from app.discover_action.schemas import (
            DiscoverAgentKind,
            DiscoverPlanModel,
            DiscoverPlanStepModel,
        )

        plan = DiscoverPlanModel(
            plan_id="p-cancel",
            steps=[
                DiscoverPlanStepModel(
                    step_id="s1",
                    action="openTrends",
                    agent=DiscoverAgentKind.TREND,
                    label="Tendances",
                )
            ],
        )
        layer.cancel("p-cancel")
        out = layer.execute_plan(plan, user_id="u1", context=self.ctx)
        self.assertEqual(out.state, DiscoverPlanState.CANCELLED)

    def test_automation_simulated(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Préviens-moi lorsqu'un nouveau contenu apparaît dans cette tendance",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, DiscoverIntentKind.SCHEDULE_AUTOMATION)
        # Confirmation required for automation
        self.assertIn(
            r.status,
            {
                DiscoverResultStatus.NEEDS_CONFIRMATION,
                DiscoverResultStatus.SUCCESS,
                DiscoverResultStatus.READY,
            },
        )

    def test_insufficient_trend_data(self) -> None:
        r = self.engine.handle(
            DiscoverPlanRequest(
                text="Pourquoi cette publication est tendance ?",
                user_id="u1",
                context=DiscoverSessionSnapshot(content_id="x"),
                execute=True,
            )
        )
        analyzed = [
            x
            for x in (r.plan.results if r.plan else [])
            if x.action == "analyzeTrend"
        ]
        self.assertTrue(analyzed)
        self.assertEqual(analyzed[0].availability, "INSUFFICIENT_DATA")


if __name__ == "__main__":
    unittest.main()
