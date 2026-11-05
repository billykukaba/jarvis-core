"""Chat Intelligence Phase 2 — Action Layer + Status Counter + multi-agent."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.chat_action.agents import ChatStatusCounterAgent
from app.chat_action.chat_action_engine import ChatActionEngine
from app.chat_action.schemas import (
    ChatIntentKind,
    ChatPlanRequest,
    ChatPlanState,
    ChatResultStatus,
    ChatSessionSnapshot,
)
from app.memory.memory_engine import MemoryEngine


def _statuses(n_unread: int, *, with_mine: bool = True) -> list[dict]:
    rows = []
    if with_mine:
        rows.append(
            {
                "id": "status-me",
                "author": "Vous",
                "viewed": True,
                "expired": False,
                "is_mine": True,
            }
        )
    for i in range(n_unread):
        rows.append(
            {
                "id": f"status-u{i}",
                "author": f"User{i}",
                "viewed": False,
                "expired": False,
                "is_mine": False,
            }
        )
    return rows


class ChatPhase2ActionTests(unittest.TestCase):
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
            recent_messages=["Salut", "Le projet avance"],
            selected_media_ref="media://photo-1",
            metadata={"statuses": _statuses(4)},
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_send_message_execute(self) -> None:
        r = self.engine.handle(
            ChatPlanRequest(
                text="Envoie bonjour a Neville",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, ChatIntentKind.SEND_MESSAGE)
        self.assertEqual(r.status, ChatResultStatus.SUCCESS)
        assert r.plan is not None
        self.assertEqual(r.plan.state, ChatPlanState.COMPLETED)
        self.assertTrue(any(x.success and x.action == "sendMessage" for x in r.plan.results))

    def test_reply_edit_delete(self) -> None:
        # seed a message via send
        self.engine.handle(
            ChatPlanRequest(
                text="Envoie hello a Neville",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        reply = self.engine.handle(
            ChatPlanRequest(
                text="Reponds-lui que je serai disponible demain",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertIn(
            reply.intent.kind,
            {ChatIntentKind.REPLY_MESSAGE, ChatIntentKind.FOLLOW_UP, ChatIntentKind.SEND_MESSAGE},
        )
        self.assertEqual(reply.status, ChatResultStatus.SUCCESS)

        edit = self.engine.handle(
            ChatPlanRequest(
                text="Modifie mon message",
                user_id="u1",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(edit.intent.kind, ChatIntentKind.EDIT_MESSAGE)
        self.assertEqual(edit.status, ChatResultStatus.SUCCESS)

        # delete requires confirmation then execute
        d = self.engine.handle(
            ChatPlanRequest(
                text="Supprime mon message",
                user_id="u1",
                context=self.ctx,
                execute=False,
            )
        )
        self.assertEqual(d.intent.kind, ChatIntentKind.DELETE_MESSAGE)
        self.assertEqual(d.status, ChatResultStatus.NEEDS_CONFIRMATION)
        assert d.plan is not None
        conf = self.engine.handle(
            ChatPlanRequest(
                text="oui",
                user_id="u1",
                context=self.ctx,
                pending_plan_id=d.plan.plan_id,
                confirm=True,
                execute=True,
            )
        )
        self.assertIn(
            conf.status, {ChatResultStatus.SUCCESS, ChatResultStatus.PARTIAL_SUCCESS, ChatResultStatus.READY}
        )

    def test_search_and_multi_agent_execute(self) -> None:
        r = self.engine.handle(
            ChatPlanRequest(
                text=(
                    "Trouve la photo que Neville m'a envoyee hier "
                    "et renvoie-la a Aiko"
                ),
                user_id="u2",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, ChatIntentKind.MULTI_STEP)
        self.assertEqual(r.status, ChatResultStatus.SUCCESS)
        assert r.plan is not None
        actions = [s.action for s in r.plan.steps]
        self.assertIn("searchChat", actions)
        self.assertIn("prepareMedia", actions)
        self.assertIn("sendMedia", actions)
        self.assertTrue(all(x.success for x in r.plan.results))

    def test_group_create_execute(self) -> None:
        r = self.engine.handle(
            ChatPlanRequest(
                text="Cree un groupe avec Neville et Aiko appele Projet FUNET",
                user_id="u3",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, ChatIntentKind.CREATE_GROUP)
        self.assertEqual(r.status, ChatResultStatus.SUCCESS)

    def test_call_video_execute(self) -> None:
        r = self.engine.handle(
            ChatPlanRequest(
                text="Appelle Aiko en video",
                user_id="u4",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, ChatIntentKind.START_VIDEO_CALL)
        self.assertEqual(r.status, ChatResultStatus.SUCCESS)

    def test_invitation_accept(self) -> None:
        ctx = ChatSessionSnapshot(
            local_role="member",
            pending_invitations=["inv-1"],
            known_contacts=["Neville"],
        )
        r = self.engine.handle(
            ChatPlanRequest(
                text="Accepte l'invitation",
                user_id="u5",
                context=ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, ChatIntentKind.ACCEPT_INVITATION)
        self.assertEqual(r.status, ChatResultStatus.SUCCESS)

    def test_permission_denied_remove_member(self) -> None:
        r = self.engine.handle(
            ChatPlanRequest(
                text="Retire Neville du groupe",
                user_id="u6",
                context=ChatSessionSnapshot(
                    local_role="member",
                    participants=["Neville"],
                    known_contacts=["Neville"],
                ),
                execute=True,
            )
        )
        self.assertEqual(r.status, ChatResultStatus.DENIED)

    def test_automation_scheduler(self) -> None:
        r = self.engine.handle(
            ChatPlanRequest(
                text="Rappelle-moi demain de repondre a Neville",
                user_id="u7",
                context=self.ctx,
            )
        )
        self.assertEqual(r.status, ChatResultStatus.SUCCESS)
        self.assertIn("automation", r.observation.get("pipeline", []))

    def test_summary_memory_isolation(self) -> None:
        r = self.engine.handle(
            ChatPlanRequest(
                text="Resume cette conversation",
                user_id="u8",
                context=self.ctx,
                execute=True,
            )
        )
        self.assertEqual(r.intent.kind, ChatIntentKind.REQUEST_SUMMARY)
        self.assertEqual(r.status, ChatResultStatus.SUCCESS)


class ChatStatusCounterTests(unittest.TestCase):
    def test_count_zero_hidden(self) -> None:
        info = ChatStatusCounterAgent().compute(_statuses(0))
        self.assertEqual(info["status_count"], 0)
        self.assertTrue(info["hidden"])
        self.assertEqual(info["display"], "")

    def test_count_one(self) -> None:
        info = ChatStatusCounterAgent().compute(_statuses(1))
        self.assertEqual(info["status_count"], 1)
        self.assertEqual(info["display"], "1")

    def test_count_five(self) -> None:
        info = ChatStatusCounterAgent().compute(_statuses(5))
        self.assertEqual(info["status_count"], 5)

    def test_view_decrements(self) -> None:
        statuses = _statuses(5)
        agent = ChatStatusCounterAgent()
        after = agent.after_viewed(statuses, "status-u0")
        self.assertEqual(after["status_count"], 4)

    def test_view_all_to_zero(self) -> None:
        statuses = _statuses(4)
        agent = ChatStatusCounterAgent()
        for i in range(4):
            agent.after_viewed(statuses, f"status-u{i}")
        self.assertEqual(agent.count_unread(statuses), 0)

    def test_incoming_increments(self) -> None:
        statuses = _statuses(2)
        statuses.append(
            {
                "id": "status-new",
                "author": "Billy",
                "viewed": False,
                "expired": False,
                "is_mine": False,
            }
        )
        self.assertEqual(ChatStatusCounterAgent.count_unread(statuses), 3)

    def test_expired_decrements(self) -> None:
        statuses = _statuses(3)
        after = ChatStatusCounterAgent().after_expired(statuses, "status-u1")
        self.assertEqual(after["status_count"], 2)

    def test_badge_cap_nine_plus(self) -> None:
        self.assertEqual(ChatStatusCounterAgent.format_display(12), "9+")

    def test_mark_status_read_via_engine(self) -> None:
        engine = ChatActionEngine()
        statuses = _statuses(5)
        result = engine.mark_status_read("u9", "status-u0", statuses)
        self.assertEqual(result.status_count, 4)
        self.assertFalse(result.hidden)

    def test_orchestrate_includes_status_count(self) -> None:
        engine = ChatActionEngine()
        r = engine.handle(
            ChatPlanRequest(
                text="Ouvre les statuts",
                user_id="u10",
                context=ChatSessionSnapshot(
                    local_role="member",
                    metadata={"statuses": _statuses(3)},
                ),
                execute=True,
            )
        )
        self.assertEqual(r.status_count, 3)


if __name__ == "__main__":
    unittest.main()
