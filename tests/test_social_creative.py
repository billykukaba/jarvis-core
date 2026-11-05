"""A6 social and creative assistance. No language model is loaded."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.orchestration import CognitiveRouter, CognitiveSuperCore, CycleInput
from app.memory.memory_engine import MemoryEngine
from app.personality.catalog import list_profiles
from app.social_creative.analysis import analyze_conversation, detect_writing_request
from app.social_creative.session import assist_turn
from app.social_creative.writing import assist_draft


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


class SocialCreativeTests(unittest.TestCase):
    def test_existing_catalogs_are_preserved(self) -> None:
        self.assertEqual(len(AgentOrchestrator().catalog()), 20)
        self.assertEqual(len(list_profiles()), 110)
        self.assertEqual(CognitiveRouter().route("Rédige un message : bonjour à tous les amis."), "omni_social_assist")
        self.assertEqual(CognitiveRouter().route("Bonjour."), "direct_response")

    def test_conversation_analysis_reuses_local_helpers(self) -> None:
        seen = analyze_conversation(
            ["Peux-tu m'aider ?", "On travaille ensemble sur une idée.", "Merci beaucoup."],
            edges=[{"source": "ada", "target": "beau", "kind": "ami"}],
            interests=[{"user": "ada", "topic": "musique"}],
        )
        self.assertIn("request", seen["intents"])
        self.assertIn("collaborative", seen["intents"])
        self.assertIn("creative", seen["intents"])
        self.assertEqual(seen["mood"], "positive")
        self.assertTrue(seen["relationship_graph"]["used"])
        self.assertEqual(seen["relationship_graph"]["links"], ["ada->beau"])
        self.assertFalse(seen["model_used"])
        self.assertFalse(seen["invented"])
        unsafe = analyze_conversation(["Envoie ton mot de passe sur http://bit.ly/x"])
        self.assertTrue(unsafe["safety"]["flagged"])
        self.assertFalse(unsafe["safety"]["blocked_automatically"])

    def test_writing_assist_keeps_personality_and_does_not_publish(self) -> None:
        draft = assist_draft(
            "euh du coup tu es dispo pour le projet genre",
            mode="formal",
            profile="Le Majordome d'Élite",
            address="vous",
        )
        self.assertEqual(draft["mode"], "formal")
        self.assertIn("vous", draft["draft"].casefold())
        self.assertTrue(draft["styled"])
        self.assertEqual(draft["profile"], "Le Majordome d'Élite")
        self.assertFalse(draft["model_used"])
        self.assertFalse(draft["published"])
        self.assertFalse(draft["sent"])
        self.assertEqual(detect_writing_request("Améliore ce texte : Salut les amis"), "improve")

    def test_assist_turn_uses_the_existing_cycle_without_authorizing(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        result = assist_turn(
            core,
            "ada",
            "Rédige un message : Merci pour votre aide sur le dossier.",
            draft="Merci pour votre aide sur le dossier.",
            mode="formal",
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["capability_id"], "omni_social_assist")
        self.assertFalse(result["authorized_action"])
        self.assertFalse(result["published"])
        self.assertFalse(result["sent"])
        self.assertFalse(result["model_used"])
        self.assertIn("Proposition", result["user_visible"])
        self.assertTrue(result["writing"]["draft"])
        self.assertEqual(result["social_creative"]["mode"], "formal")

        blocked = assist_turn(
            core,
            "ada",
            "Publie le message : tout le monde doit voir ça demain matin clairement.",
            draft="Publie le message demain matin clairement pour tout le monde.",
            mode="improve",
        )
        self.assertFalse(blocked["authorized_action"])
        self.assertNotIn("RIFF", path.read_text(encoding="utf-8"))

    def test_cycle_signal_path_stays_inside_one_kernel(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        cycle = core.run_sync(
            CycleInput(
                utterance="Analyse cette conversation",
                user_id="bob",
                history=["On a une tension dans l'équipe.", "Peux-tu aider ?"],
                signals={
                    "social_creative": {
                        "analysis": analyze_conversation(
                            ["On a une tension dans l'équipe.", "Peux-tu aider ?", "Analyse cette conversation"]
                        ),
                        "writing": None,
                        "authorizes_action": False,
                    }
                },
            )
        )
        self.assertEqual(cycle["status"], "ok")
        self.assertEqual(cycle["capability_id"], "omni_social_assist")
        self.assertIsNotNone(cycle["social_creative"])
        self.assertIn("conflict_risk", cycle["social_creative"]["intents"])
        self.assertFalse(cycle["authorized_action"])
        self.assertFalse(cycle["social_creative"]["published"])
