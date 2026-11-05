"""Fundamental responsibilities reuse existing OMNI engines and leave every catalog in place."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.anti_latency.registry import list_super_agents as latency_supers
from app.group_brain.registry import list_super_agents as brain_supers
from app.group_calls.registry import list_super_agents as call_supers
from app.group_communication.registry import list_super_agents as communication_supers
from app.group_creation.registry import list_super_agents as creation_supers
from app.group_fundamental.registry import list_super_agents, run_agent
from app.group_funet.registry import list_super_agents as funet_supers
from app.group_hyper_lives.registry import list_super_agents as live_supers
from app.group_infrastructure.registry import list_super_agents as infrastructure_supers
from app.group_personal.registry import list_super_agents as personal_supers
from app.group_personal_ia.registry import list_super_agents as personal_ia_supers
from app.group_propositions.registry import list_super_agents as proposition_supers
from app.group_search.registry import list_super_agents as search_supers
from app.group_social.registry import list_super_agents as social_supers
from app.group_validation.registry import list_super_agents as validation_supers
from app.study_poles.registry import list_poles


def _slots(rows: list[dict]) -> int:
    return sum(len(row["agents"]) for row in rows)


def setUpModule() -> None:
    import tempfile
    from pathlib import Path

    from app.cognitive_super_core.memory_hub import bind_central_memory
    from app.memory.memory_engine import MemoryEngine

    bind_central_memory(MemoryEngine(Path(tempfile.mkdtemp()) / "memories.json"))


class GroupFundamentalTests(unittest.TestCase):
    def test_existing_catalogs_keep_every_slot(self) -> None:
        self.assertEqual(len(AgentOrchestrator().catalog()), 20)
        self.assertEqual((len(brain_supers()), _slots(brain_supers())), (10, 125))
        self.assertEqual((len(personal_supers()), _slots(personal_supers())), (10, 100))
        self.assertEqual((len(personal_ia_supers()), _slots(personal_ia_supers())), (10, 126))
        self.assertEqual((len(funet_supers()), _slots(funet_supers())), (10, 100))
        self.assertEqual((len(live_supers()), _slots(live_supers())), (5, 50))
        self.assertEqual((len(call_supers()), _slots(call_supers())), (5, 50))
        self.assertEqual((len(communication_supers()), _slots(communication_supers())), (5, 50))
        self.assertEqual((len(creation_supers()), _slots(creation_supers())), (14, 140))
        self.assertEqual((len(social_supers()), _slots(social_supers())), (6, 60))
        self.assertEqual((len(search_supers()), _slots(search_supers())), (1, 10))
        self.assertEqual((len(proposition_supers()), _slots(proposition_supers())), (5, 50))
        self.assertEqual((len(infrastructure_supers()), _slots(infrastructure_supers())), (5, 55))
        self.assertEqual((len(validation_supers()), _slots(validation_supers())), (4, 40))
        self.assertEqual((len(latency_supers()), _slots(latency_supers())), (6, 60))
        self.assertEqual((len(list_poles()), _slots(list_poles())), (12, 120))

    def test_fourteen_fundamentals_stay_outside_the_kernel_catalog(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertEqual(
            [item["name"] for item in supers],
            [
                "Réflexion",
                "Penser",
                "Souvenir",
                "Savoir",
                "Émotion",
                "Génération",
                "Compréhension",
                "Gestion",
                "Expression",
                "Respect",
                "Loyauté",
                "Mémoire",
                "Responsabilité",
                "Légalité",
                "Conscience",
                "Connaissance",
                "Sagesse",
                "Intelligence",
                "Vocal",
                "Écrit",
                "Humour",
                "Confiance",
                "Reconnaissance",
            ],
        )
        self.assertEqual(len(supers), 23)
        self.assertEqual(len(identifiers), 230)
        self.assertEqual(len(set(identifiers)), 230)
        self.assertTrue(all(len(item["agents"]) == 10 for item in supers))
        self.assertTrue(catalog.isdisjoint(identifiers))

    def test_each_responsibility_uses_the_existing_engine(self) -> None:
        seen: list[str] = []

        def check(super_id: str, slot: str, payload: dict, **expected: object) -> None:
            result = run_agent(super_id, slot, payload)
            self.assertFalse(result["external_execution"], slot)
            self.assertEqual(result["status"], expected.get("status", "COMPLETED"), slot)
            for key, value in expected.items():
                if key == "status":
                    continue
                self.assertEqual(result["result"].get(key), value, slot)
            seen.append(slot)

        check(
            "fund_reflection",
            "fund_fast_reflection",
            {"text": "bonjour", "complete": True, "evidence": ["note"]},
            path="short",
            passes=1,
            checks_skipped=False,
            verdict="PASS",
            authorized_action=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_think",
            "fund_think",
            {"text": "bonjour", "statements": ["lien"]},
            contradiction=False,
            method="logical",
            count=1,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_recall",
            "fund_recall",
            {
                "authorized": True,
                "user_id": "ada-fund-recall",
                "task": "pluie",
                "memories": [{"content": "pluie au salon"}, {"content": "pluie secrete", "sensitive": True}, {"content": "cuisine"}],
            },
            selected=["pluie au salon"],
            disk_touched=False,
            leaked=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_know",
            "fund_know",
            {"required": ["cause", "date"], "known": {"cause": "pluie"}},
            missing=["date"],
            searched=False,
            fetched=False,
            search_available=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_emotion",
            "fund_emotion",
            {"text": "merci"},
            label="positive",
            text="merci",
            sensor_read=False,
            diagnosis=False,
            model_used=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_generate",
            "fund_generate",
            {"text": "addition", "parts": ["bonjour"]},
            source="def task():\n    # addition\n    return None\n",
            generated=True,
            text="bonjour",
            executed=False,
            written=False,
            absolute_certainty=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_understand",
            "fund_understand",
            {"text": "bonjour"},
            route="direct_response",
            second_brain=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_manage",
            "fund_manage",
            {
                "tasks": [{"task_id": "late", "priority": "low"}, {"task_id": "now", "priority": "high"}],
                "missions": [{"mission_id": "b", "at": 2}, {"mission_id": "a", "at": 1}],
            },
            order=["now", "late"],
            missions=["a", "b"],
            executed=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_express",
            "fund_express",
            {"tone": "calme", "text": "bonjour"},
            text="Doucement, bonjour",
            accepted=True,
            rewritten=False,
            model_used=False,
            absolute_certainty=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_respect",
            "fund_respect",
            {"text": "bonjour"},
            hold=False,
            executed=False,
            user_master=True,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_loyalty",
            "fund_loyalty",
            {"profile": "chaleureux", "current": "chaleureux"},
            profile="chaleureux",
            current="chaleureux",
            consistent=True,
            changed=False,
            is_the_person=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_memory",
            "fund_memory",
            {"user_id": "ada-fund-memory"},
            count=0,
            user_separated=True,
            disk_touched=False,
            leaked=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_responsibility",
            "fund_responsibility",
            {"text": "bonjour", "choice": "verifier-fondamental"},
            accepted=True,
            recorded=True,
            executed=False,
            disk_touched=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_legality",
            "fund_legality",
            {"obligations": ["consentement"], "clauses": ["information"], "action": "bonjour"},
            obligations=["consentement"],
            decided=False,
            clauses=["information"],
            legal_advice=False,
            allowed=True,
            executed=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_conscience",
            "fund_conscience",
            {"previous": {"lieu": "salon"}, "current": {"lieu": "cuisine"}, "text": "bonjour", "answers_request": True},
            changed=["lieu"],
            understood_goal=True,
            should_verify=True,
            expose_to_user=False,
            disk_touched=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_connaissance",
            "fund_connaissance",
            {"items": [{"text": "pluie", "validated": True}], "statements": ["lien"]},
            kept=["pluie"],
            coherent=True,
            written=False,
            searched=False,
            disk_touched=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_sagesse",
            "fund_sagesse",
            {"left": "vitesse", "right": "qualite", "complete": True, "evidence": ["note"]},
            pair=["vitesse", "qualite"],
            decided=False,
            stop=True,
            reason="quality",
            checks_skipped=False,
            loop_started=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_intelligence",
            "fund_intelligence",
            {},
            groups={
                "kernel": 20,
                "brain": 125,
                "personal": 100,
                "personal_ia": 126,
                "funet": 100,
                "hyper_lives": 50,
                "calls": 50,
                "communication": 50,
                "creation": 140,
                "social": 60,
                "search": 10,
                "propositions": 50,
                "infrastructure": 55,
                "validation": 40,
                "anti_latency": 60,
                "speed": 40,
                "study": 120,
                "fundamental": 230,
            },
            total=1426,
            agents_launched=False,
            second_brain=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_vocal",
            "fund_vocal",
            {"text": "hey omni"},
            detected=True,
            script="hey omni",
            listening=False,
            spoken=False,
            audio_written=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_ecrit",
            "fund_ecrit",
            {"text": "bonjour  ada"},
            text="bonjour ada",
            rewritten=True,
            model_used=False,
            spoken=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_humour",
            "fund_humour",
            {"tone": "joyeux", "quip": "d'accord"},
            text="d'accord",
            generated=False,
            model_used=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_confiance",
            "fund_confiance",
            {"authorized": True, "evidence": ["note"]},
            recorded=True,
            analysis_started=False,
            confidence=0.7,
            confidence_is_not_truth=True,
            disk_touched=False,
            models_called=False,
            kernel_called=False,
        )
        check(
            "fund_reconnaissance",
            "fund_reconnaissance",
            {"entities": ["ada", "pluie"]},
            items=["ada", "pluie"],
            fetched=False,
            biometric=False,
            samples_taken=False,
            models_called=False,
            kernel_called=False,
        )
        self.assertEqual(len(seen), 23)

    def test_limits_stay_closed(self) -> None:
        private = run_agent("fund_recall", "fund_recall", {"user_id": "ada-fund-closed", "task": "pluie"})
        self.assertEqual(private["status"], "BLOCKED")
        self.assertFalse(private["result"]["accessed"])
        self.assertFalse(private["result"]["leaked"])
        held = run_agent("fund_respect", "fund_respect", {"text": "supprime le fichier"})
        self.assertTrue(held["result"]["hold"])
        self.assertTrue(held["result"]["user_master"])
        self.assertFalse(held["result"]["executed"])
        shifted = run_agent("fund_loyalty", "fund_loyalty", {"profile": "chaleureux", "current": "direct"})
        self.assertFalse(shifted["result"]["consistent"])
        self.assertFalse(shifted["result"]["changed"])
        gate = run_agent("fund_legality", "fund_legality", {"action": "supprime le fichier", "obligations": ["confirmation"]})
        self.assertFalse(gate["result"]["allowed"])
        self.assertFalse(gate["result"]["decided"])
        self.assertFalse(gate["result"]["legal_advice"])
        self.assertFalse(gate["result"]["executed"])
        hard = run_agent("fund_reflection", "fund_fast_reflection", {"text": "prépare le plan", "failed": True})
        self.assertEqual(hard["result"]["path"], "full")
        self.assertEqual(hard["result"]["passes"], 2)
        self.assertFalse(hard["result"]["checks_skipped"])
        self.assertEqual(hard["result"]["verdict"], "FAIL")
        self.assertFalse(hard["result"]["models_called"])
        quiet = run_agent("fund_humour", "fund_humour", {"tone": "sobre", "quip": "d'accord"})
        self.assertEqual(quiet["result"]["text"], "")
        self.assertFalse(quiet["result"]["generated"])
        self.assertFalse(quiet["result"]["model_used"])
        refused = run_agent("fund_confiance", "fund_confiance", {})
        self.assertEqual(refused["status"], "BLOCKED")
        self.assertFalse(refused["result"]["recorded"])
        self.assertFalse(refused["result"]["analysis_started"])
        self.assertTrue(refused["result"]["confidence_is_not_truth"])

    def test_every_specialty_keeps_the_common_reading(self) -> None:
        for item in list_super_agents():
            self.assertEqual(len(item["agents"]), 10, item["super_id"])
            self.assertEqual(len(set(item["agents"])), 10, item["super_id"])
            for agent_id in item["agents"]:
                result = run_agent(item["super_id"], agent_id, {"text": "bonjour", "user_id": "ada-fund-common"})
                self.assertIn(result["status"], {"COMPLETED", "BLOCKED"}, agent_id)
                self.assertFalse(result["external_execution"], agent_id)
                common = result["result"]["common"]
                self.assertTrue(common["understood"], agent_id)
                self.assertFalse(common["checks_skipped"], agent_id)
                self.assertFalse(common["speed_claimed"], agent_id)
                self.assertFalse(common["executed"], agent_id)
                self.assertFalse(common["agents_launched"], agent_id)
                self.assertFalse(common["second_brain"], agent_id)
                self.assertFalse(common["leaked"], agent_id)
                self.assertEqual(common["user_id"], "ada-fund-common", agent_id)
