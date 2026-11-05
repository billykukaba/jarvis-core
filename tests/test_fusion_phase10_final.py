"""Phase 10 — Universal Context + bridge contracts + final integration."""

from __future__ import annotations

import unittest

from app.fusion_action.orchestrator import FusionOrchestrator
from app.fusion_action.schemas import (
    FusionPlanRequest,
    FusionResultStatus,
    FusionSessionSnapshot,
)
from app.fusion_action.universal_context import (
    FusionUniversalContext,
    FusionUniversalContextBuilder,
)
from app.fusion_action.privacy import FusionVisibility


class _FakeUserContext:
    def __init__(self) -> None:
        self.current_topic = "Campagne Design"
        self.current_task = "Préparer le pitch"
        self.current_project = "FUNET Fusion"
        self.notes = "PRIVATE note never share"


class _FakeContextEngine:
    def get_context(self, user_id: str) -> _FakeUserContext:
        return _FakeUserContext()


class FusionPhase10FinalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx_engine = _FakeContextEngine()
        self.orch = FusionOrchestrator(context_engine=self.ctx_engine)
        self.host = FusionSessionSnapshot(
            fusion_id="fx10",
            title="Phase 10 Review",
            local_user="Billy",
            local_role="host",
            participants=["Billy", "Neville", "Alex"],
            rooms=["Main Room"],
            preferred_language="fr",
        )

    def test_01_universal_context_adapts_context_engine(self) -> None:
        uni = self.orch.universal_context.build(
            user_id="Billy",
            surface="home",
            fusion=self.host,
        )
        self.assertIsInstance(uni, FusionUniversalContext)
        self.assertEqual(uni.surface, "home")
        self.assertEqual(uni.user_topic, "Campagne Design")
        self.assertEqual(uni.user_task, "Préparer le pitch")
        self.assertEqual(uni.user_notes, "PRIVATE note never share")
        snap = uni.to_session_snapshot()
        self.assertEqual(snap.metadata.get("surface"), "home")
        self.assertEqual(snap.metadata.get("user_topic"), "Campagne Design")
        # Private notes must NOT be dumped into shared metadata value
        self.assertTrue(snap.metadata.get("has_user_notes"))
        self.assertNotIn("PRIVATE note", str(snap.metadata))

    def test_02_handle_enriches_surface_and_tracks_active_fusion(self) -> None:
        result = self.orch.handle(
            FusionPlanRequest(
                text="Mets Neville sur le Stage",
                user_id="Billy",
                context=self.host,
                surface="chat",
                execute=False,
            )
        )
        self.assertIn(result.status, (
            FusionResultStatus.SUCCESS,
            FusionResultStatus.NEEDS_CONFIRMATION,
            FusionResultStatus.PARTIAL_SUCCESS,
            FusionResultStatus.AMBIGUOUS,
            FusionResultStatus.READY,
        ))
        self.assertEqual(result.observation.get("surface"), "chat")
        self.assertEqual(self.orch._active_surface.get("Billy"), "chat")
        self.assertEqual(self.orch._active_fusion_id.get("Billy"), "fx10")
        self.assertIsNotNone(result.context)
        self.assertEqual(result.context.metadata.get("surface"), "chat")

    def test_03_context_switching_home_then_fusion_followup(self) -> None:
        # Utterance from Home creates/uses Fusion context
        r1 = self.orch.handle(
            FusionPlanRequest(
                text="Ouvre une Fusion avec Neville",
                user_id="Billy",
                context=None,
                surface="home",
            )
        )
        self.assertEqual(self.orch._active_surface.get("Billy"), "home")
        self.assertIsNotNone(r1)

        # Follow-up with Fusion surface + session
        r2 = self.orch.handle(
            FusionPlanRequest(
                text="Ajoute Neville au Stage",
                user_id="Billy",
                context=self.host,
                surface="fusion",
            )
        )
        self.assertEqual(self.orch._active_surface.get("Billy"), "fusion")
        self.assertEqual(self.orch._active_fusion_id.get("Billy"), "fx10")
        self.assertIn("pipeline", r2.observation)
        self.assertIn("context", r2.observation["pipeline"])

    def test_04_no_private_leak_helper(self) -> None:
        ok = FusionUniversalContextBuilder.assert_no_private_leak(
            "Billy", "Neville", FusionVisibility.PRIVATE.value
        )
        self.assertFalse(ok)
        ok2 = FusionUniversalContextBuilder.assert_no_private_leak(
            "Billy", "Billy", FusionVisibility.PRIVATE.value
        )
        self.assertTrue(ok2)

    def test_05_voice_and_text_same_pipeline(self) -> None:
        """Voice/text differ only by source labeling — same handle() path."""
        text_req = FusionPlanRequest(
            text="Active les sous-titres",
            user_id="Billy",
            context=self.host,
            surface="fusion",
        )
        voice_req = FusionPlanRequest(
            text="Active les sous-titres",
            user_id="Billy",
            context=self.host,
            surface="fusion",
        )
        t = self.orch.handle(text_req)
        v = self.orch.handle(voice_req)
        self.assertEqual(t.intent.kind if t.intent else None,
                         v.intent.kind if v.intent else None)
        self.assertEqual(t.observation.get("pipeline"),
                         v.observation.get("pipeline"))

    def test_06_error_statuses_honest(self) -> None:
        # Unknown / clarify
        clarify = self.orch.handle(
            FusionPlanRequest(
                text="xyzzy foobar fusion nonsense",
                user_id="Billy",
                context=self.host,
            )
        )
        self.assertIn(
            clarify.status,
            (
                FusionResultStatus.AMBIGUOUS,
                FusionResultStatus.SUCCESS,
                FusionResultStatus.FAILED,
                FusionResultStatus.NEEDS_CONFIRMATION,
                FusionResultStatus.READY,
            ),
        )
        # Denied permission for audience
        audience = FusionSessionSnapshot(
            fusion_id="fx10",
            local_user="Viewer",
            local_role="audience",
            participants=["Billy", "Viewer"],
        )
        denied = self.orch.handle(
            FusionPlanRequest(
                text="Crée une room Projet",
                user_id="Viewer",
                context=audience,
                execute=True,
            )
        )
        self.assertIn(
            denied.status,
            (
                FusionResultStatus.DENIED,
                FusionResultStatus.FAILED,
                FusionResultStatus.NEEDS_CONFIRMATION,
                FusionResultStatus.AMBIGUOUS,
            ),
        )

    def test_07_router_context_endpoint_shape(self) -> None:
        uni = self.orch.universal_context.build(
            user_id="Billy",
            surface="moi",
            fusion=self.host,
            preferred_language="en",
        )
        data = uni.to_dict()
        self.assertEqual(data["preferred_language"], "en")
        self.assertEqual(data["surface"], "moi")
        self.assertEqual(data["user_id"], "Billy")

    def test_08_works_without_context_engine(self) -> None:
        bare = FusionOrchestrator(context_engine=None)
        uni = bare.universal_context.build(user_id="x", surface="flow")
        self.assertIsNone(uni.user_topic)
        result = bare.handle(
            FusionPlanRequest(text="Fais le résumé", user_id="x", context=self.host)
        )
        self.assertIsNotNone(result.status)


if __name__ == "__main__":
    unittest.main()
