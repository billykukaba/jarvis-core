"""Unit tests for Fusion Action Engine (stdlib unittest — no pytest required)."""

from __future__ import annotations

import unittest

from app.fusion_action.fusion_action_engine import FusionActionEngine
from app.fusion_action.schemas import (
    FusionActionResultModel,
    FusionAutomationCreateRequest,
    FusionEventDispatchRequest,
    FusionPlanRequest,
    FusionPlanState,
    FusionSessionSnapshot,
)


class FusionActionEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = FusionActionEngine()
        self.host = FusionSessionSnapshot(local_role="host", participants=["Host", "Alex", "Sarah"])
        self.guest = FusionSessionSnapshot(local_role="participant", participants=["Host", "Alex"])

    def test_single_stage(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(text="Ajoute Alex au Stage", context=self.host)
        )
        self.assertEqual(len(plan.steps), 1)
        self.assertEqual(plan.steps[0].action, "addToStage")
        self.assertEqual(plan.steps[0].agent.value, "fusion_stage")

    def test_multi_step_dependencies(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(
                text="Crée une salle Design et mets Alex dedans",
                context=self.host,
            )
        )
        self.assertGreaterEqual(len(plan.steps), 2)
        self.assertEqual(plan.steps[0].action, "createRoom")
        self.assertEqual(plan.steps[1].action, "moveParticipant")
        self.assertIn(plan.steps[0].step_id, plan.steps[1].depends_on)
        batches = self.engine.get_execution_batches(plan)
        self.assertEqual(batches[0][0].action, "createRoom")
        self.assertEqual(batches[1][0].action, "moveParticipant")

    def test_parallel_independent_rooms(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(text="Crée deux salles", context=self.host)
        )
        self.assertEqual(len(plan.steps), 2)
        batches = self.engine.get_execution_batches(plan)
        self.assertEqual(len(batches[0]), 2)

    def test_permission_denied(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(text="Crée une salle Marketing", context=self.guest)
        )
        self.assertEqual(plan.state, FusionPlanState.FAILED)
        self.assertTrue(any(r.permission_denied for r in plan.results))

    def test_confirmation_close(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(text="Ferme la salle Marketing", context=self.host)
        )
        self.assertEqual(plan.state, FusionPlanState.WAITING_FOR_CONFIRMATION)
        confirmed = self.engine.plan_from_utterance(
            FusionPlanRequest(
                text="Oui",
                context=self.host,
                pending_plan_id=plan.plan_id,
                confirm=True,
            )
        )
        self.assertEqual(confirmed.state, FusionPlanState.READY)

    def test_partial_failure_history(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(
                text="Déplace Alex et Sarah dans Design",
                context=self.host,
            )
        )
        self.engine.record_step_result(
            "local",
            plan.plan_id,
            FusionActionResultModel(
                success=True,
                action="moveParticipant",
                message="Alex OK",
                agent="fusion_participant",
            ),
        )
        updated = self.engine.record_step_result(
            "local",
            plan.plan_id,
            FusionActionResultModel(
                success=False,
                action="moveParticipant",
                message="Sarah fail",
                agent="fusion_participant",
            ),
        )
        assert updated is not None
        self.assertEqual(updated.state, FusionPlanState.PARTIAL)
        self.assertIn("1 réussi", updated.message)

    def test_cancel_pending(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(text="Ferme la salle Marketing", context=self.host)
        )
        cancelled = self.engine.plan_from_utterance(
            FusionPlanRequest(
                text="Annule",
                context=self.host,
                pending_plan_id=plan.plan_id,
                confirm=False,
            )
        )
        self.assertEqual(cancelled.state, FusionPlanState.CANCELLED)

    def test_ambiguity(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(text="Déplace Alex", context=self.host)
        )
        self.assertIsNotNone(plan.clarification)
        self.assertIn("salle", plan.clarification.lower())

    def test_follow_up_context(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(
                text="Et Sarah aussi",
                context=self.host,
                last_room="Design",
            )
        )
        self.assertEqual(plan.steps[0].room, "Design")
        self.assertEqual(plan.steps[0].participant, "Sarah")

    def test_automation_fusion_ended_summary(self) -> None:
        rule = self.engine.create_automation_from_utterance(
            FusionAutomationCreateRequest(
                text="À la fin de cette Fusion, fais-moi le résumé",
                context=self.host,
            )
        )
        assert rule is not None
        self.assertEqual(rule.trigger, "FusionEnded")
        self.assertEqual(rule.action, "requestSummary")
        dispatched = self.engine.dispatch_event(
            FusionEventDispatchRequest(event="FusionEnded")
        )
        self.assertEqual(len(dispatched.actions), 1)
        self.assertEqual(dispatched.actions[0].action, "requestSummary")

    def test_automation_cancel(self) -> None:
        rule = self.engine.create_automation_from_utterance(
            FusionAutomationCreateRequest(
                text="Quand la Fusion commence, active les sous-titres",
                context=self.host,
            )
        )
        assert rule is not None
        self.assertTrue(self.engine.cancel_automation("local", rule.automation_id))
        dispatched = self.engine.dispatch_event(
            FusionEventDispatchRequest(event="FusionStarted")
        )
        self.assertEqual(len(dispatched.actions), 0)

    def test_multi_agent_room_participant_activity(self) -> None:
        plan = self.engine.plan_from_utterance(
            FusionPlanRequest(
                text="Crée une salle Design et mets Alex et Sarah dedans et lance un sondage",
                context=self.host,
            )
        )
        agents = {s.agent.value for s in plan.steps}
        self.assertIn("fusion_room", agents)
        self.assertIn("fusion_participant", agents)
        self.assertIn("fusion_activity", agents)


if __name__ == "__main__":
    unittest.main()
