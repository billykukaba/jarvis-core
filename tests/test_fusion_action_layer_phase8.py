"""Phase 8 — Fusion Action Layer + Automation + multi-agent execution tests."""

from __future__ import annotations

import unittest

from app.fusion_action.action_layer import FusionActionLayer
from app.fusion_action.orchestrator import FusionOrchestrator
from app.fusion_action.schemas import (
    FusionActionRequest,
    FusionAutomationCreateRequest,
    FusionAutomationTriggerType,
    FusionEventDispatchRequest,
    FusionIntentKind,
    FusionPlanRequest,
    FusionPlanState,
    FusionResultStatus,
    FusionSessionSnapshot,
)
from app.modules.scheduler.scheduler_engine import SchedulerEngine


class FusionActionLayerPhase8Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.scheduler = SchedulerEngine()
        self.orch = FusionOrchestrator(scheduler_engine=self.scheduler)
        self.host = FusionSessionSnapshot(
            fusion_id="f1",
            local_role="host",
            local_user="host",
            participants=["Host", "Billy", "Neville", "Alex", "Sarah"],
            rooms=["Main Room"],
        )
        self.guest = FusionSessionSnapshot(
            fusion_id="f1",
            local_role="participant",
            participants=["Host", "Alex"],
            rooms=["Main Room", "Design"],
        )

    # --- Simple actions (execute) ---

    def test_01_create_fusion(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Lance une Fusion avec Neville",
                context=self.host,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, FusionIntentKind.CREATE_FUSION)
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        assert r.plan is not None
        self.assertEqual(r.plan.state, FusionPlanState.COMPLETED)
        self.assertTrue(any(x.action == "createFusion" and x.success for x in r.plan.results))

    def test_02_join_fusion(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Rejoins cette Fusion", context=self.host, execute=True)
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        assert r.plan is not None
        self.assertEqual(r.plan.results[0].action, "joinFusion")

    def test_03_create_room(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Crée une salle Projet", context=self.host, execute=True)
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        session = self.orch.action_layer.get_session("local")
        self.assertTrue(any(x.lower() == "projet" for x in session.rooms))

    def test_04_add_to_stage(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Mets Neville sur le Stage",
                context=self.host,
                execute=True,
            )
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        self.assertEqual(
            self.orch.action_layer.get_session("local").stage_primary, "Neville"
        )

    def test_05_move_participant(self) -> None:
        self.orch.handle(
            FusionPlanRequest(text="Crée une salle Design", context=self.host, execute=True)
        )
        r = self.orch.handle(
            FusionPlanRequest(
                text="Déplace Alex dans Design",
                context=self.host,
                execute=True,
            )
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        rooms = self.orch.action_layer.get_session("local").participant_rooms
        self.assertEqual(rooms.get("Alex"), "Design")

    def test_06_create_poll(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Lance un sondage", context=self.host, execute=True)
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        self.assertEqual(self.orch.action_layer.get_session("local").active_activity, "poll")

    def test_07_enable_captions(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Active les sous-titres", context=self.host, execute=True
            )
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        self.assertTrue(self.orch.action_layer.get_session("local").captions)

    def test_08_set_translation(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Traduis en anglais", context=self.host, execute=True)
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        self.assertTrue(self.orch.action_layer.get_session("local").translation)

    def test_09_request_summary(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Fais-moi le résumé", context=self.host, execute=True)
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)

    # --- Multi-actions ---

    def test_10_create_fusion_and_room(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Crée une salle Projet et mets Billy dedans",
                context=self.host,
                execute=True,
            )
        )
        self.assertIn(r.status, {FusionResultStatus.SUCCESS, FusionResultStatus.PARTIAL_SUCCESS})
        assert r.plan is not None
        actions = [x.action for x in r.plan.results]
        self.assertIn("createRoom", actions)
        self.assertIn("moveParticipant", actions)

    def test_11_create_fusion_participants_stage(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Lance une Fusion vidéo avec Billy et Neville",
                context=self.host,
                execute=True,
            )
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        assert r.plan is not None
        self.assertGreaterEqual(len(r.plan.results), 1)
        self.assertTrue(r.progress)

    def test_12_create_room_move(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Crée une salle Design et mets Alex et Sarah dedans",
                context=self.host,
                execute=True,
            )
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        assert r.plan is not None
        self.assertEqual(r.plan.steps[0].action, "createRoom")
        self.assertIn(r.plan.steps[0].step_id, r.plan.steps[1].depends_on)

    # --- Security ---

    def test_13_permission_denied(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Crée une salle Marketing", context=self.guest, execute=True
            )
        )
        self.assertEqual(r.status, FusionResultStatus.DENIED)

    def test_14_host_only_by_participant(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(
                text="Mets Alex au Stage", context=self.guest, execute=True
            )
        )
        self.assertEqual(r.status, FusionResultStatus.DENIED)

    def test_15_confirmation_required(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Ferme la salle Design", context=self.host)
        )
        self.assertEqual(r.status, FusionResultStatus.NEEDS_CONFIRMATION)
        self.assertIsNotNone(r.confirmation_prompt)

    # --- Robustness ---

    def test_16_ambiguity(self) -> None:
        ctx = FusionSessionSnapshot(
            local_role="host",
            participants=["John A", "John B", "Host"],
            rooms=["Main Room"],
            fusion_id="f1",
        )
        r = self.orch.handle(FusionPlanRequest(text="Ajoute John", context=ctx))
        self.assertEqual(r.status, FusionResultStatus.AMBIGUOUS)

    def test_17_partial_failure(self) -> None:
        layer = self.orch.action_layer
        layer.seed_from_snapshot("local", self.host)
        session = layer.get_session("local")
        session.force_fail_actions.add("moveParticipant")
        plan = self.orch.plan_from_utterance(
            FusionPlanRequest(
                text="Crée une salle Design et mets Alex dedans",
                context=self.host,
            )
        )
        executed = layer.execute_plan(
            plan,
            user_id="local",
            context=self.host,
            get_batches=self.orch.get_execution_batches,
        )
        self.assertEqual(executed.state, FusionPlanState.PARTIAL)
        self.assertIsNotNone(executed.rollback_proposal)
        self.assertIn("FAIL", executed.message)

    def test_18_retry(self) -> None:
        layer = FusionActionLayer()
        layer.seed_from_snapshot("local", self.host)
        session = layer.get_session("local")
        # First call fails via force, then clear for retry simulation
        session.force_fail_actions.add("setCaptions")
        req = FusionActionRequest(
            action="setCaptions",
            parameters={"value": "on"},
            context=self.host,
        )
        # Forced fail is permanent in same call — verify retryable flag path
        result = layer.execute_request(req, user_id="local", max_retries=1)
        self.assertFalse(result.success)
        self.assertTrue(result.retryable)
        session.force_fail_actions.clear()
        result2 = layer.execute_request(req, user_id="local", max_retries=1)
        self.assertTrue(result2.success)

    def test_19_cancellation(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Ferme la salle Design", context=self.host)
        )
        assert r.plan is not None
        cancelled = self.orch.handle(
            FusionPlanRequest(
                text="Annule",
                context=self.host,
                pending_plan_id=r.plan.plan_id,
            )
        )
        self.assertEqual(cancelled.status, FusionResultStatus.CANCELLED)

    def test_20_conversational_context(self) -> None:
        first = self.orch.handle(
            FusionPlanRequest(
                text="Crée une salle Projet",
                context=self.host,
                execute=True,
                user_id="u1",
            )
        )
        self.assertEqual(first.status, FusionResultStatus.SUCCESS)
        follow = self.orch.handle(
            FusionPlanRequest(
                text="Mets Neville dedans",
                context=self.host,
                execute=True,
                user_id="u1",
            )
        )
        self.assertEqual(follow.intent.kind, FusionIntentKind.FOLLOW_UP)
        self.assertEqual(follow.status, FusionResultStatus.SUCCESS)
        rooms = self.orch.action_layer.get_session("u1").participant_rooms
        self.assertEqual(rooms.get("Neville"), "Projet")

    # --- Automation ---

    def test_21_time_trigger(self) -> None:
        rule = self.orch.create_automation_from_utterance(
            FusionAutomationCreateRequest(
                text="Rappelle-moi demain de préparer la Fusion",
                context=self.host,
                session_only=False,
            )
        )
        assert rule is not None
        self.assertEqual(
            rule.trigger_type, FusionAutomationTriggerType.TIME_TRIGGER.value
        )
        self.assertFalse(rule.session_only)
        schedules = self.scheduler.get_schedules("local")
        self.assertTrue(any(s.task_title.startswith("fusion_") for s in schedules))

    def test_22_event_trigger(self) -> None:
        rule = self.orch.create_automation_from_utterance(
            FusionAutomationCreateRequest(
                text="Quand la Fusion commence, active les sous-titres",
                context=self.host,
            )
        )
        assert rule is not None
        self.assertEqual(
            rule.trigger_type, FusionAutomationTriggerType.EVENT_TRIGGER.value
        )
        dispatched = self.orch.dispatch_event(
            FusionEventDispatchRequest(event="FusionStarted", fusion_id="f1")
        )
        self.assertEqual(len(dispatched.actions), 1)
        self.assertEqual(dispatched.actions[0].action, "setCaptions")

    def test_23_temporary_automation(self) -> None:
        rule = self.orch.create_automation_from_utterance(
            FusionAutomationCreateRequest(
                text="À la fin de cette Fusion, fais-moi le résumé",
                context=self.host,
                session_only=True,
            )
        )
        assert rule is not None
        self.assertTrue(rule.session_only)
        self.assertEqual(
            rule.trigger_type, FusionAutomationTriggerType.SESSION_TRIGGER.value
        )
        self.assertEqual(rule.fusion_id, "f1")

    def test_24_persistent_automation(self) -> None:
        rule = self.orch.create_automation_from_utterance(
            FusionAutomationCreateRequest(
                text="Chaque lundi, crée cette Fusion",
                context=self.host,
                session_only=False,
            )
        )
        assert rule is not None
        self.assertFalse(rule.session_only)
        self.assertEqual(
            rule.trigger_type, FusionAutomationTriggerType.TIME_TRIGGER.value
        )


if __name__ == "__main__":
    unittest.main()
