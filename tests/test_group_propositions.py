"""The fifty responsibilities run locally, and every group super-agent keeps at least ten specialists."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.anti_latency.registry import list_super_agents as latency_supers
from app.group_brain.registry import list_super_agents as brain_supers
from app.group_calls.registry import list_super_agents as call_supers
from app.group_communication.registry import list_super_agents as communication_supers
from app.group_creation.registry import list_super_agents as creation_supers
from app.group_fundamental.registry import list_super_agents as fundamental_supers
from app.group_funet.registry import list_super_agents as funet_supers
from app.group_hyper_lives.registry import list_super_agents as live_supers
from app.group_infrastructure.registry import list_super_agents as infrastructure_supers
from app.group_personal.registry import list_super_agents as personal_supers
from app.group_personal_ia.registry import list_super_agents as personal_ia_supers
from app.group_propositions.registry import list_super_agents, run_agent
from app.group_search.registry import list_super_agents as search_supers
from app.group_social.registry import list_super_agents as social_supers
from app.group_speed.registry import list_super_agents as speed_supers
from app.group_validation.registry import list_super_agents as validation_supers
from app.study_poles.registry import list_poles


class GroupPropositionTests(unittest.TestCase):
    def test_every_group_super_agent_has_at_least_ten_specialists(self) -> None:
        catalogs = (
            brain_supers(),
            personal_supers(),
            personal_ia_supers(),
            funet_supers(),
            live_supers(),
            call_supers(),
            communication_supers(),
            creation_supers(),
            social_supers(),
            infrastructure_supers(),
            validation_supers(),
            latency_supers(),
            speed_supers(),
            fundamental_supers(),
            search_supers(),
            list_super_agents(),
            list_poles(),
        )
        for rows in catalogs:
            for row in rows:
                self.assertGreaterEqual(len(row["agents"]), 10, row.get("super_id") or row.get("pole_id"))
                self.assertEqual(len(set(row["agents"])), len(row["agents"]))

    def test_five_supers_cover_the_fifty_responsibilities(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertEqual(
            [item["name"] for item in supers],
            [
                "Coordination des modèles",
                "Intelligence de mission",
                "Contrôle vocal FUNET",
                "Expérience FUNET",
                "Création et protection FUNET",
            ],
        )
        self.assertEqual(len(identifiers), 50)
        self.assertEqual(len(set(identifiers)), 50)
        self.assertTrue(catalog.isdisjoint(identifiers))
        self.assertTrue(all(len(item["agents"]) == 10 for item in supers))

    def test_each_responsibility_does_its_own_job(self) -> None:
        def check(super_id: str, slot: str, payload: dict, **expected: object) -> dict:
            result = run_agent(super_id, slot, payload)
            self.assertFalse(result["external_execution"], slot)
            self.assertEqual(result["status"], expected.get("status", "COMPLETED"), slot)
            self.assertFalse(result["result"]["common"]["speed_claimed"], slot)
            self.assertFalse(result["result"]["common"]["agents_launched"], slot)
            for key, value in expected.items():
                if key == "status":
                    continue
                self.assertEqual(result["result"].get(key), value, slot)
            return result

        check("prop_models", "prop_adaptive_selector", {"candidates": ["model_router", "notes"]}, selected="notes", connected=False, models_called=False)
        check("prop_models", "prop_multi_model_consensus", {"votes": [{"agent_id": "a", "answer": "pluie"}, {"agent_id": "b", "answer": "sec"}]}, verdict="DISAGREEMENT", vote_is_truth=False, models_called=False, executed=False)
        check("prop_models", "prop_proof_assistant", {}, proof_produced=False, executed=False)
        check("prop_models", "prop_research_planner", {"text": "bonjour"}, search_needed=False, fetched=False, web_connected=False)
        check("prop_missions", "prop_personal_knowledge", {"user_id": "ada-prop"}, status="BLOCKED", count=0, leaked=False)
        check("prop_missions", "prop_uncertainty_manager", {}, confidence_is_not_truth=True, absolute_certainty=False, models_called=False)
        check("prop_missions", "prop_mission_recovery", {"error": "coupure", "resume": True}, resumed=True, retried=False, disk_touched=False)
        check("prop_voice", "prop_voice_interpreter", {"text": "hey omni"}, detected=True, listening=False, spoken=False)
        check("prop_voice", "prop_voice_multi_command", {"text": "ouvre ; lis"}, commands=["ouvre", "lis"], executed=False)
        check("prop_voice", "prop_voice_confirmation", {"text": "supprime le fichier"}, status="BLOCKED", executed=False, spoken=False)
        check("prop_voice", "prop_voice_correction", {"text": "omg", "keep": ["omg"], "corrections": {"omg": "oh"}, "confirmed": True}, text="omg", applied=False)
        check("prop_voice", "prop_voice_feedback", {"text": "bonjour"}, script="bonjour", spoken=False, audio_written=False)
        check("prop_experience", "prop_publication_assistant", {"parts": ["note"]}, draft="note", published=False, executed=False)
        check("prop_experience", "prop_feed_controller", {"items": [{"id": "b", "score": 1}, {"id": "a", "score": 3}]}, order=["a", "b"], applied=False)
        check("prop_experience", "prop_funet_navigation", {"text": "bonjour"}, navigated=False, models_called=False)
        check("prop_creation", "prop_media_director", {"shots": ["plan large"]}, shots=["plan large"], real_video=False, rendered=False)
        check("prop_creation", "prop_live_emotion", {"text": "merci"}, diagnosis=False, certainty=False, sensor_read=False)
        check("prop_creation", "prop_content_rights", {"title": "note", "registry": ["note"]}, matched=True, blocked=False, removed=False)
        check("prop_creation", "prop_creator_workflow", {"text": "supprime le fichier"}, status="BLOCKED", executed=False)
        control = check("prop_creation", "prop_universal_voice_control", {"text": "hey omni ouvre"}, detected=True, executed=False, spoken=False, navigated=False, listening=False)
        self.assertNotEqual(control["result"].get("steps"), None)
        private = run_agent("prop_voice", "prop_voice_continuous_context", {"authorized": True, "user_id": "ada-voice-prop", "text": "cette vidéo"})
        other = run_agent("prop_voice", "prop_voice_continuous_context", {"authorized": True, "user_id": "bob-voice-prop", "text": "ce message"})
        self.assertEqual(other["result"]["turns"], ["ce message"])
        self.assertFalse(other["result"]["leaked"])
        self.assertNotIn("cette vidéo", other["result"]["turns"])
        self.assertEqual(private["result"]["turns"], ["cette vidéo"])

    def test_every_new_specialist_answers(self) -> None:
        for item in list_super_agents():
            for agent_id in item["agents"]:
                result = run_agent(item["super_id"], agent_id, {"text": "bonjour", "user_id": "ada-prop-all"})
                self.assertIn(result["status"], {"COMPLETED", "BLOCKED"}, agent_id)
                self.assertFalse(result["result"]["executed"], agent_id)
                self.assertFalse(result["result"]["models_called"], agent_id)
                self.assertFalse(result["result"]["common"]["second_brain"], agent_id)
