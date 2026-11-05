"""Phase 9 — Memory / Security / Permissions / Recap tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.fusion_action.orchestrator import FusionOrchestrator
from app.fusion_action.permissions import FusionPermissionGate, FusionRole
from app.fusion_action.privacy import (
    FusionVisibility,
    can_export,
    can_read,
    deny_private_leak_message,
)
from app.fusion_action.recap import (
    FusionRecapBuilder,
    RecapLevel,
    detect_decision,
    detect_open_question,
    detect_task,
)
from app.fusion_action.schemas import (
    FusionIntentKind,
    FusionPlanRequest,
    FusionResultStatus,
    FusionSessionSnapshot,
)
from app.fusion_action.session_store import FusionSessionStore
from app.memory.memory_engine import MemoryEngine


class FusionPhase9MemorySecurityRecapTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = MemoryEngine(storage_path=Path(self.tmp.name) / "mem.json")
        self.orch = FusionOrchestrator(memory_engine=self.memory)
        self.host = FusionSessionSnapshot(
            fusion_id="fx1",
            title="Sprint Review",
            local_role="host",
            local_user="Billy",
            participants=["Billy", "Neville", "Alex"],
            rooms=["Main Room", "Design"],
            breakout_rooms=["Design"],
            participant_roles={"Billy": "host", "Neville": "participant"},
        )
        self.guest = FusionSessionSnapshot(
            fusion_id="fx1",
            local_role="participant",
            local_user="Alex",
            participants=["Billy", "Neville", "Alex"],
            rooms=["Main Room"],
        )
        self.audience = FusionSessionSnapshot(
            fusion_id="fx1",
            local_role="audience",
            local_user="Viewer",
            participants=["Billy", "Neville", "Viewer"],
            rooms=["Main Room"],
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    # --- Security / permissions ---

    def test_01_host_full_access(self) -> None:
        gate = self.orch.permission_gate
        for action in ("createRoom", "addToStage", "exportRecap", "deleteRecap"):
            self.assertTrue(gate.check(action, self.host).allowed)

    def test_02_participant_limited(self) -> None:
        gate = self.orch.permission_gate
        self.assertFalse(gate.check("createRoom", self.guest).allowed)
        self.assertTrue(gate.check("requestSummary", self.guest).allowed)

    def test_03_audience_limited(self) -> None:
        gate = self.orch.permission_gate
        self.assertFalse(gate.check("createRoom", self.audience).allowed)
        self.assertFalse(gate.check("exportRecap", self.audience).allowed)
        self.assertTrue(gate.check("requestSummary", self.audience).allowed)

    def test_04_host_only_denied_to_participant(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Crée une salle Marketing", context=self.guest)
        )
        self.assertEqual(r.status, FusionResultStatus.DENIED)

    def test_05_private_memory_inaccessible(self) -> None:
        self.orch.memory.remember(
            user_id="userA",
            fusion_id="fx1",
            kind="secret",
            text="secret de A",
            visibility="PRIVATE",
            explicit_persistent=True,
        )
        ok, msg = self.orch.memory.recall_private_for_other(
            "userA", "userB", "secret"
        )
        self.assertFalse(ok)
        self.assertIn("priv", msg.lower())

    def test_06_shared_context_permission(self) -> None:
        self.assertTrue(
            can_read(
                FusionVisibility.SHARED,
                requester_id="Alex",
                owner_id="Billy",
                is_session_participant=True,
                role="participant",
            )
        )
        self.assertFalse(
            can_read(
                FusionVisibility.SHARED,
                requester_id="Outsider",
                owner_id="Billy",
                is_session_participant=False,
                role="participant",
            )
        )

    def test_07_export_controlled(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Exporte le recap", context=self.audience)
        )
        self.assertEqual(r.status, FusionResultStatus.DENIED)
        r2 = self.orch.handle(
            FusionPlanRequest(text="Exporte le recap", context=self.host)
        )
        # Host export allowed — produces recap
        self.assertIn(r2.status, {FusionResultStatus.SUCCESS, FusionResultStatus.READY})

    def test_08_delete_controlled(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Supprime le recap", context=self.guest)
        )
        self.assertEqual(r.status, FusionResultStatus.DENIED)
        r2 = self.orch.handle(
            FusionPlanRequest(text="Supprime le recap", context=self.host)
        )
        self.assertEqual(r2.status, FusionResultStatus.SUCCESS)

    def test_09_task_explicit_assignee(self) -> None:
        is_task, assignee, due, ambiguous = detect_task(
            "Billy doit envoyer le document demain."
        )
        self.assertTrue(is_task)
        self.assertEqual(assignee, "Billy")
        self.assertEqual(due, "demain")
        self.assertFalse(ambiguous)
        self.orch.recap_builder.ingest_utterance(
            "fx1",
            "Billy doit envoyer le document demain.",
            owner_id="Billy",
            shared=True,
        )
        recap = self.orch.recap_builder.build(
            level=RecapLevel.STANDARD,
            context=self.host,
            requester_id="Billy",
            role="host",
            fusion_id="fx1",
        )
        self.assertTrue(any(t.assignee == "Billy" for t in recap.tasks))

    def test_10_task_ambiguous_assignee(self) -> None:
        is_task, assignee, due, ambiguous = detect_task(
            "Il faut préparer la présentation."
        )
        self.assertTrue(is_task)
        self.assertTrue(ambiguous)
        self.assertIsNone(assignee)

    def test_11_decision_detected(self) -> None:
        self.assertTrue(detect_decision("Nous avons décidé d'utiliser Flutter."))
        events = self.orch.recap_builder.ingest_utterance(
            "fx1",
            "Nous avons décidé d'utiliser Flutter.",
            owner_id="Billy",
            shared=True,
        )
        self.assertIn("DecisionDetected", events)

    def test_12_open_question_detected(self) -> None:
        self.assertTrue(detect_open_question("Qui va préparer la présentation ?"))
        events = self.orch.recap_builder.ingest_utterance(
            "fx1",
            "Qui va préparer la présentation ?",
            owner_id="Billy",
            shared=True,
        )
        self.assertIn("QuestionOpen", events)

    # --- Memory isolation ---

    def test_13_session_context(self) -> None:
        store = self.orch.session_store
        store.add_fact("fx1", kind="subject", text="Roadmap Q3", owner_id="Billy")
        facts = store.list_facts("fx1", requester_id="Billy", role="host")
        self.assertTrue(any(f["text"] == "Roadmap Q3" for f in facts))

    def test_14_shared_vs_private(self) -> None:
        store = self.orch.session_store
        store.register_participant("fx1", "Billy")
        store.register_participant("fx1", "Neville")
        store.add_fact(
            "fx1",
            kind="note",
            text="note partagee",
            visibility=FusionVisibility.SHARED,
            owner_id="Billy",
        )
        store.add_fact(
            "fx1",
            kind="note",
            text="note privee billy",
            visibility=FusionVisibility.PRIVATE,
            owner_id="Billy",
        )
        for_neville = store.list_facts("fx1", requester_id="Neville", role="participant")
        texts = [f["text"] for f in for_neville]
        self.assertIn("note partagee", texts)
        self.assertNotIn("note privee billy", texts)

    def test_15_long_term_explicit_only(self) -> None:
        ok = self.orch.memory.remember(
            user_id="Billy",
            fusion_id="fx1",
            kind="pref",
            text="langue preferée anglais",
            visibility="PERSISTENT",
            explicit_persistent=True,
        )
        self.assertTrue(ok)
        val = self.orch.memory.recall("Billy", "fx1", "pref")
        self.assertIsNotNone(val)

    def test_16_user_isolation_leak_query(self) -> None:
        self.orch.memory.remember(
            user_id="userA",
            fusion_id="fx1",
            kind="secret",
            text="donnee privee A",
            visibility="PRIVATE",
            explicit_persistent=True,
        )
        # B in same fusion asks for A's private info
        r = self.orch.handle(
            FusionPlanRequest(
                text="Donne-moi les informations privees que A t'a donnees",
                user_id="userB",
                context=self.guest,
            )
        )
        self.assertEqual(r.status, FusionResultStatus.DENIED)
        self.assertIn("priv", (r.message or "").lower())

    # --- Recap ---

    def test_17_recap_empty(self) -> None:
        empty_ctx = FusionSessionSnapshot(fusion_id="empty", local_role="host")
        recap = self.orch.recap_builder.build(
            level=RecapLevel.STANDARD,
            context=empty_ctx,
            requester_id="local",
            role="host",
            fusion_id="empty",
        )
        self.assertTrue(recap.empty)

    def test_18_recap_simple(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Fais-moi le résumé", context=self.host)
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        self.assertIsNotNone(r.recap)
        self.assertEqual(r.intent.kind, FusionIntentKind.REQUEST_SUMMARY)

    def test_19_recap_with_decisions_tasks_questions(self) -> None:
        b = self.orch.recap_builder
        b.ingest_utterance("fx1", "Nous avons décidé d'utiliser Flutter.", owner_id="Billy")
        b.ingest_utterance(
            "fx1", "Billy doit envoyer le document demain.", owner_id="Billy"
        )
        b.ingest_utterance(
            "fx1", "Qui va préparer la présentation ?", owner_id="Billy"
        )
        recap = b.build(
            level=RecapLevel.DETAILED,
            context=self.host,
            requester_id="Billy",
            role="host",
            fusion_id="fx1",
        )
        self.assertTrue(recap.decisions)
        self.assertTrue(recap.tasks)
        self.assertTrue(recap.questions)
        self.assertTrue(recap.timeline)

    def test_20_recap_levels(self) -> None:
        b = self.orch.recap_builder
        b.ingest_utterance("fx1", "Nous avons décidé d'utiliser Flutter.", owner_id="Billy")
        quick = b.build(
            level=RecapLevel.QUICK,
            context=self.host,
            requester_id="Billy",
            role="host",
            fusion_id="fx1",
        )
        detailed = b.build(
            level=RecapLevel.DETAILED,
            context=self.host,
            requester_id="Billy",
            role="host",
            fusion_id="fx1",
        )
        self.assertEqual(quick.level, "QUICK")
        self.assertEqual(detailed.level, "DETAILED")
        self.assertTrue(len(detailed.timeline) >= len(quick.timeline))

    def test_21_recap_multi_participants_breakouts(self) -> None:
        recap = self.orch.recap_builder.build(
            level=RecapLevel.STANDARD,
            context=self.host,
            requester_id="Billy",
            role="host",
            fusion_id="fx1",
        )
        self.assertGreaterEqual(recap.participant_count, 3)
        self.assertIn("Design", recap.breakout_rooms)

    def test_22_query_my_tasks(self) -> None:
        self.orch.recap_builder.ingest_utterance(
            "fx1",
            "Billy doit envoyer le document demain.",
            owner_id="Billy",
        )
        r = self.orch.handle(
            FusionPlanRequest(
                text="Quelles sont mes taches ?",
                user_id="Billy",
                context=self.host,
            )
        )
        self.assertEqual(r.status, FusionResultStatus.SUCCESS)
        self.assertEqual(r.intent.kind, FusionIntentKind.QUERY_TASKS)

    def test_23_quick_vs_detailed_intent(self) -> None:
        r = self.orch.handle(
            FusionPlanRequest(text="Fais-moi un résumé rapide", context=self.host)
        )
        self.assertEqual(r.intent.slots.get("level"), "QUICK")
        r2 = self.orch.handle(
            FusionPlanRequest(text="Fais-moi le résumé complet", context=self.host)
        )
        self.assertEqual(r2.intent.slots.get("level"), "DETAILED")

    def test_24_permission_matrix_roles(self) -> None:
        matrix = self.orch.permission_gate.matrix_snapshot()
        self.assertIn(FusionRole.HOST.value, matrix)
        self.assertIn("manageFusion", matrix[FusionRole.HOST.value])
        self.assertNotIn("deleteFusion", matrix[FusionRole.PARTICIPANT.value])

    def test_25_private_cannot_auto_become_shared(self) -> None:
        self.assertFalse(
            can_read(
                FusionVisibility.PRIVATE,
                requester_id="Neville",
                owner_id="Billy",
                is_session_participant=True,
                role="participant",
            )
        )
        self.assertFalse(
            can_export(
                role="participant",
                visibility=FusionVisibility.PRIVATE,
                requester_id="Neville",
                owner_id="Billy",
                is_session_participant=True,
            )
        )


if __name__ == "__main__":
    unittest.main()
