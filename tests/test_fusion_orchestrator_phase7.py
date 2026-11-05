"""Phase 7 — FusionOrchestrator + specialized agents tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.fusion_action.agents import FusionIntentAgent
from app.fusion_action.orchestrator import FusionOrchestrator
from app.fusion_action.schemas import (
    FusionActionResultModel,
    FusionIntentKind,
    FusionPlanRequest,
    FusionPlanState,
    FusionResultStatus,
    FusionSessionSnapshot,
)
from app.memory.memory_engine import MemoryEngine


class FusionOrchestratorPhase7Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = MemoryEngine(storage_path=Path(self.tmp.name) / "mem.json")
        self.orch = FusionOrchestrator(memory_engine=self.memory)
        self.host = FusionSessionSnapshot(
            local_role="host",
            local_user="host",
            fusion_id="f1",
            participants=["Host", "Alex", "Sarah", "John Smith", "John Doe"],
            rooms=["Main Room", "Design"],
        )
        self.guest = FusionSessionSnapshot(
            local_role="participant",
            participants=["Host", "Alex"],
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_create_fusion(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Lance une Fusion avec Neville", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.CREATE_FUSION)
        self.assertEqual(result.status, FusionResultStatus.READY)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "createFusion")

    def test_join_fusion(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Rejoins cette Fusion", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.JOIN_FUSION)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "joinFusion")

    def test_add_participant(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Ajoute Billy", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.ADD_PARTICIPANT)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "addParticipant")
        self.assertEqual(result.plan.steps[0].participant, "Billy")

    def test_create_room(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Crée une salle Design", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.CREATE_ROOM)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "createRoom")

    def test_move_participant(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Déplace Alex dans Design", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.MOVE_PARTICIPANT)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "moveParticipant")
        self.assertEqual(result.plan.steps[0].participant, "Alex")
        self.assertEqual(result.plan.steps[0].room, "Design")

    def test_add_to_stage(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Mets Neville sur le Stage", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.ADD_TO_STAGE)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "addToStage")

    def test_create_poll(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(
                text="Lance un sondage : Où voulez-vous aller ?",
                context=self.host,
            )
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.CREATE_POLL)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "createPoll")

    def test_enable_captions(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Active les sous-titres", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.ENABLE_CAPTIONS)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "setCaptions")

    def test_set_translation(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Traduis en anglais", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.SET_TRANSLATION)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "setTranslation")

    def test_request_summary(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Fais-moi le résumé", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.REQUEST_SUMMARY)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "requestSummary")

    def test_ambiguity_multiple_john(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Ajoute John", context=self.host)
        )
        self.assertEqual(result.status, FusionResultStatus.AMBIGUOUS)
        self.assertIsNotNone(result.clarification)
        self.assertIn("John", result.clarification or "")

    def test_permission_denied(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Crée une salle Marketing", context=self.guest)
        )
        self.assertEqual(result.status, FusionResultStatus.DENIED)
        assert result.plan is not None
        self.assertTrue(any(r.permission_denied for r in result.plan.results))

    def test_confirmation(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Ferme la salle Marketing", context=self.host)
        )
        self.assertEqual(result.status, FusionResultStatus.NEEDS_CONFIRMATION)
        assert result.plan is not None
        confirmed = self.orch.handle(
            FusionPlanRequest(
                text="Oui",
                context=self.host,
                pending_plan_id=result.plan.plan_id,
            )
        )
        self.assertEqual(confirmed.status, FusionResultStatus.READY)
        assert confirmed.plan is not None
        self.assertEqual(confirmed.plan.state, FusionPlanState.READY)

    def test_partial_failure(self) -> None:
        plan = self.orch.plan_from_utterance(
            FusionPlanRequest(
                text="Déplace Alex et Sarah dans Design",
                context=self.host,
            )
        )
        self.orch.record_step_result(
            "local",
            plan.plan_id,
            FusionActionResultModel(
                success=True,
                action="moveParticipant",
                message="Alex OK",
                agent="fusion_participant",
            ),
        )
        updated = self.orch.record_step_result(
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

    def test_cancellation(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Ferme la salle Marketing", context=self.host)
        )
        assert result.plan is not None
        cancelled = self.orch.handle(
            FusionPlanRequest(
                text="Annule",
                context=self.host,
                pending_plan_id=result.plan.plan_id,
            )
        )
        self.assertEqual(cancelled.status, FusionResultStatus.CANCELLED)

    def test_multi_agent_pipeline(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(
                text="Crée une salle Design et mets Alex et Sarah dedans et lance un sondage",
                context=self.host,
            )
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.MULTI_STEP)
        assert result.plan is not None
        agents = {s.agent.value for s in result.plan.steps}
        self.assertIn("fusion_room", agents)
        self.assertIn("fusion_participant", agents)
        self.assertIn("fusion_activity", agents)
        self.assertIn("intent", result.observation.get("pipeline", []))
        self.assertIn("context", result.observation.get("pipeline", []))

    def test_session_context_isolation(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Active les sous-titres", context=self.host)
        )
        assert result.context is not None
        self.assertEqual(result.context.fusion_id, "f1")
        self.assertEqual(result.context.local_role, "host")
        # Context agent does not invent other users' private data
        self.assertNotIn("private_chat", result.context.metadata)

    def test_memory_adapter_no_duplicate_store(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(
                text="Souviens-toi de cette décision : on part à Paris",
                context=self.host,
            )
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.REMEMBER)
        recalled = self.memory.recall("local", "fusion:f1:decision")
        self.assertIsNotNone(recalled)

    def test_media_agent_no_webrtc(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(text="Partage mon écran", context=self.host)
        )
        self.assertEqual(result.intent.kind, FusionIntentKind.SHARE_SCREEN)
        assert result.plan is not None
        self.assertEqual(result.plan.steps[0].action, "shareScreen")
        self.assertEqual(result.plan.steps[0].agent.value, "fusion_media")

    def test_intent_agent_structured(self) -> None:
        agent = FusionIntentAgent()
        intent = agent.resolve("Mets Alex au Stage")
        self.assertEqual(intent.kind, FusionIntentKind.ADD_TO_STAGE)
        self.assertIsInstance(intent.slots, dict)
        self.assertIsInstance(intent.kind, FusionIntentKind)
        self.assertEqual(intent.kind.value, "ADD_TO_STAGE")


if __name__ == "__main__":
    unittest.main()
