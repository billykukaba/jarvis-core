"""Chat Phase 1 — Intelligence + 15 agents tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.chat_action.agents import ChatContactAgent, ChatIntentAgent
from app.chat_action.chat_action_engine import ChatActionEngine
from app.chat_action.permissions import ChatPermissionGate
from app.chat_action.privacy import ChatVisibility
from app.chat_action.schemas import (
    ChatIntentKind,
    ChatPlanRequest,
    ChatResultStatus,
    ChatSessionSnapshot,
)
from app.memory.memory_engine import MemoryEngine


class ChatIntelligencePhase1Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = MemoryEngine(storage_path=Path(self.tmp.name) / "mem.json")
        self.engine = ChatActionEngine(memory_engine=self.memory)
        self.ctx = ChatSessionSnapshot(
            conversation_id="c1",
            local_user="me",
            local_role="member",
            participants=["me", "Neville", "Aiko"],
            known_contacts=["Neville", "Aiko", "Billy", "John Smith", "John Doe"],
            recent_messages=["Salut", "Le projet avance", "On se voit demain"],
            selected_media_ref="media://photo-1",
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_intent_message(self) -> None:
        intent = ChatIntentAgent().resolve("Envoie un message à Neville que j'arrive")
        self.assertEqual(intent.kind, ChatIntentKind.SEND_MESSAGE)

    def test_intent_search(self) -> None:
        intent = ChatIntentAgent().resolve(
            "Trouve le message où Neville parle du projet"
        )
        self.assertEqual(intent.kind, ChatIntentKind.SEARCH_CHAT)

    def test_intent_group(self) -> None:
        intent = ChatIntentAgent().resolve(
            "Crée un groupe avec Neville et Aiko appelé Projet FUNET"
        )
        self.assertEqual(intent.kind, ChatIntentKind.CREATE_GROUP)
        self.assertIn("Neville", intent.slots.get("members") or [])

    def test_intent_status(self) -> None:
        intent = ChatIntentAgent().resolve("Ouvre les statuts")
        self.assertEqual(intent.kind, ChatIntentKind.OPEN_STATUS)

    def test_intent_invitation(self) -> None:
        intent = ChatIntentAgent().resolve("Accepte l'invitation")
        self.assertEqual(intent.kind, ChatIntentKind.ACCEPT_INVITATION)

    def test_intent_call(self) -> None:
        intent = ChatIntentAgent().resolve("Appelle Aiko en vidéo")
        self.assertEqual(intent.kind, ChatIntentKind.START_VIDEO_CALL)

    def test_context_conversation(self) -> None:
        # Open conversation then follow-up
        r1 = self.engine.handle(
            ChatPlanRequest(
                text="Ouvre la conversation avec Neville",
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertEqual(r1.intent.kind, ChatIntentKind.OPEN_CONVERSATION)
        self.assertEqual(r1.status, ChatResultStatus.READY)

        r2 = self.engine.handle(
            ChatPlanRequest(
                text="Réponds-lui que je serai disponible demain",
                user_id="u1",
                context=self.ctx,
            )
        )
        self.assertIn(
            r2.intent.kind,
            {ChatIntentKind.REPLY_MESSAGE, ChatIntentKind.FOLLOW_UP, ChatIntentKind.SEND_MESSAGE},
        )
        self.assertEqual(self.engine._last_contact.get("u1"), "Neville")

    def test_contact_ambiguity(self) -> None:
        result = ChatContactAgent().resolve(
            "John",
            known=["John Smith", "John Doe", "Neville"],
        )
        self.assertTrue(result.needs_clarification)
        self.assertEqual(result.code, "ambiguous_contact")
        self.assertEqual(len(result.result["candidates"]), 2)

        orch = self.engine.handle(
            ChatPlanRequest(
                text="Envoie un message à John",
                user_id="u2",
                context=self.ctx,
            )
        )
        self.assertEqual(orch.status, ChatResultStatus.AMBIGUOUS)

    def test_multi_agent_plan(self) -> None:
        result = self.engine.handle(
            ChatPlanRequest(
                text=(
                    "Trouve la photo que Neville m'a envoyée hier "
                    "et renvoie-la à Aiko"
                ),
                user_id="u3",
                context=self.ctx,
            )
        )
        self.assertEqual(result.intent.kind, ChatIntentKind.MULTI_STEP)
        assert result.plan is not None
        actions = [s.action for s in result.plan.steps]
        self.assertIn("searchChat", actions)
        self.assertIn("prepareMedia", actions)
        self.assertIn("sendMedia", actions)
        self.assertIn("multi_agent", result.observation.get("pipeline", []))

    def test_permission_check(self) -> None:
        gate = ChatPermissionGate()
        member = ChatSessionSnapshot(local_role="member")
        # member cannot removeMember
        denied = gate.check("removeMember", member)
        self.assertIsNotNone(denied)
        self.assertTrue(denied.permission_denied)

        owner = ChatSessionSnapshot(local_role="owner")
        self.assertIsNone(gate.check("removeMember", owner))

        # Orchestrator denies remove for member role
        result = self.engine.handle(
            ChatPlanRequest(
                text="Retire Neville du groupe",
                user_id="u4",
                context=ChatSessionSnapshot(
                    local_role="member",
                    participants=["Neville"],
                    known_contacts=["Neville"],
                ),
            )
        )
        self.assertEqual(result.status, ChatResultStatus.DENIED)

    def test_memory_isolation(self) -> None:
        # Summary stays SESSION — no automatic MemoryEngine write of chat:* keys
        result = self.engine.handle(
            ChatPlanRequest(
                text="Fais un résumé de la conversation",
                user_id="u5",
                context=self.ctx,
            )
        )
        self.assertEqual(result.intent.kind, ChatIntentKind.REQUEST_SUMMARY)
        assert result.plan is not None
        self.assertTrue(result.plan.results)
        summary = result.plan.results[0]
        self.assertEqual(
            summary.result.get("visibility"), ChatVisibility.SESSION.value
        )
        self.assertFalse(summary.result.get("persistent"))
        # No chat: keys written for this user during summary
        self.assertIsNone(self.memory.recall("u5", "chat:auto"))

        # Explicit remember may persist
        mem = self.engine.handle(
            ChatPlanRequest(
                text="Retiens que Neville valide le design",
                user_id="u5",
                context=self.ctx,
            )
        )
        self.assertEqual(mem.intent.kind, ChatIntentKind.REMEMBER)
        # Confirm to actually persist (require_confirmation path)
        assert mem.plan is not None
        confirmed = self.engine.handle(
            ChatPlanRequest(
                text="oui",
                user_id="u5",
                context=self.ctx,
                pending_plan_id=mem.plan.plan_id,
                confirm=True,
            )
        )
        self.assertEqual(confirmed.status, ChatResultStatus.READY)

    def test_summary_context(self) -> None:
        result = self.engine.handle(
            ChatPlanRequest(
                text="Résume cette conversation",
                user_id="u6",
                context=self.ctx,
            )
        )
        self.assertEqual(result.status, ChatResultStatus.READY)
        assert result.plan is not None
        self.assertTrue(
            any(s.action == "requestSummary" for s in result.plan.steps)
        )
        self.assertIn("SummaryReady", result.events)


if __name__ == "__main__":
    unittest.main()
