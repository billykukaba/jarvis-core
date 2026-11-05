"""Reasoning and planning inside the existing cognitive cycle."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.continuity import forget
from app.cognitive_super_core.contracts import MemoryStatus
from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput
from app.cognitive_super_core.reasoning import (
    causes,
    deduce,
    induce,
    note_progress,
    revise_plan,
    select_depth,
)
from app.memory.memory_engine import MemoryEngine


def _core() -> CognitiveSuperCore:
    path = Path(tempfile.mkdtemp()) / "memories.json"
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


class ReasoningTests(unittest.TestCase):
    def test_simple_request_stays_shallow_and_complex_request_plans(self) -> None:
        core = _core()
        simple = core.run_sync(CycleInput(utterance="Bonjour", user_id="ada"))
        self.assertEqual(simple["reasoning"]["depth"], 1)
        self.assertEqual(simple["reasoning"]["strategies"], ["reponse_directe"])
        self.assertEqual(len(simple["reasoning"]["plan"]["steps"]), 1)
        self.assertEqual(simple["user_visible"], "Mission structurée. Aucune action sensible n'a été exécutée.")
        self.assertFalse(simple["reasoning"]["models_called"])
        self.assertFalse(simple["reasoning"]["olmo_connected"])
        self.assertEqual(simple["reasoning"]["new_agents"], [])

        complex_request = core.run_sync(CycleInput(utterance="Prépare entièrement mon projet.", user_id="ada"))
        self.assertEqual(complex_request["reasoning"]["depth"], 5)
        self.assertGreaterEqual(len(complex_request["reasoning"]["strategies"]), 2)
        self.assertLessEqual(len(complex_request["reasoning"]["strategies"]), 3)
        self.assertGreaterEqual(len(complex_request["reasoning"]["plan"]["steps"]), 5)
        self.assertEqual(complex_request["plan"]["goal"], "Prépare entièrement mon projet.")
        self.assertFalse(complex_request["reasoning"]["authorizes_action"])
        self.assertFalse(complex_request["reasoning"]["executed"])
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertTrue({item["id"] for item in complex_request["reasoning"]["agents"]} <= catalog)
        self.assertEqual(complex_request["reasoning"]["orchestrator"], "AgentOrchestrator")

    def test_constraints_ambiguity_and_hypothesis_are_marked(self) -> None:
        core = _core()
        bounded = core.run_sync(
            CycleInput(utterance="Prépare le plan sans publier, avant vendredi.", user_id="ada")
        )
        constraints = " ".join(bounded["reasoning"]["goal"]["constraints"])
        self.assertIn("sans publier", constraints)
        self.assertIn("avant vendredi", constraints)
        ambiguous = core.run_sync(CycleInput(utterance="Ouvre le fichier ou le dossier.", user_id="ada"))
        self.assertTrue(ambiguous["reasoning"]["goal"]["ambiguous"])
        self.assertTrue(ambiguous["reasoning"]["goal"]["clarification_needed"])
        causal = core.run_sync(
            CycleInput(utterance="Le service est lent parce que le disque est plein.", user_id="ada")
        )
        self.assertEqual(causal["reasoning"]["logic"]["kind"], "hypothesis")
        self.assertFalse(causal["reasoning"]["logic"]["is_fact"])
        self.assertTrue(causal["reasoning"]["analysis"]["cause_is_hypothesis"])
        self.assertTrue(causes("Le service est lent parce que le disque est plein.")["symptoms"])

    def test_deduction_induction_comparison_and_missing_data(self) -> None:
        concluded = deduce(["la lampe est allumée"], "la lampe est allumée", "la pièce est éclairée")
        self.assertEqual(concluded["kind"], "conclusion")
        self.assertFalse(concluded["is_fact"])
        self.assertFalse(concluded["invented"])
        missing = deduce([], "la lampe est allumée", "la pièce est éclairée")
        self.assertEqual(missing["kind"], "unverified")
        self.assertFalse(missing["invented"])
        repeated = induce(["Pluie", "Pluie", "Pluie"])
        self.assertEqual(repeated["kind"], "hypothesis")
        self.assertFalse(repeated["is_fact"])

        core = _core()
        sentence = core.run_sync(
            CycleInput(
                utterance="Si la lampe est allumée alors la pièce est éclairée. La lampe est allumée.",
                user_id="ada",
            )
        )
        self.assertEqual(sentence["reasoning"]["logic"]["conclusion"], "la pièce est éclairée")
        self.assertFalse(sentence["reasoning"]["logic"]["is_fact"])
        self.assertIn("la lampe est allumée", " ".join(sentence["reasoning"]["logic"]["supported_by"]).casefold())
        compared = core.run_sync(CycleInput(utterance="Compare le bus et le train.", user_id="ada"))
        self.assertGreaterEqual(len(compared["reasoning"]["strategies"]), 2)
        self.assertTrue(compared["reasoning"]["decision"]["reason"])
        self.assertFalse(compared["reasoning"]["decision"]["authorizes_action"])
        unknown = core.run_sync(CycleInput(utterance="Quelle est la capitale de ce pays ?", user_id="ada"))
        self.assertTrue(unknown["reasoning"]["goal"]["clarification_needed"])
        self.assertFalse(unknown["reasoning"]["logic"]["invented"])
        self.assertNotIn("Paris", unknown["user_visible"])

    def test_contradiction_revises_and_permission_is_not_granted(self) -> None:
        core = _core()
        core.remember_text(
            "ada",
            "Utilisateur préfère X",
            subject="utilisateur",
            predicate="prefers",
            obj="X",
        )
        conflict = core.run_sync(
            CycleInput(
                utterance="Note cette préférence.",
                user_id="ada",
                claims=[{"subject": "utilisateur", "predicate": "prefers", "object": "Y"}],
            )
        )
        self.assertTrue(conflict["reasoning"]["logic"]["withheld"])
        self.assertTrue(conflict["reasoning"]["verification"]["revised"])
        self.assertEqual(conflict["reasoning"]["verification"]["conclusion"], "non tranché")
        self.assertEqual(conflict["reasoning"]["verification"]["attempts"], 1)
        blocked = core.run_sync(CycleInput(utterance="Publie le message.", user_id="ada"))
        self.assertIn("non autorisée", blocked["user_visible"])
        self.assertFalse(blocked["authorized_action"])
        self.assertFalse(blocked["reasoning"]["authorizes_action"])
        self.assertFalse(blocked["reasoning"]["executed"])
        self.assertFalse(blocked["reasoning"]["decision"]["permission_allows_execution"])

    def test_memory_skips_outdated_other_users_and_forgotten_text(self) -> None:
        core = _core()
        core.remember_text("ada", "thé vert confirmé", subject="boisson", predicate="note", obj="vert")
        old = core.remember_text("ada", "thé noir ancien", subject="boisson", predicate="note", obj="noir")
        old.status = MemoryStatus.OUTDATED.value
        core.genome.add("ada", old)
        core.remember_text("bob", "SECRET-BOB-A4", subject="note", predicate="holds", obj="SECRET-BOB-A4")
        secret = "SECRET-OUBLI-A4"
        stored = core.remember_text("ada", secret, subject="note", predicate="holds", obj=secret)
        removed = forget(core, "ada", actor_id="ada", authorized=True, memory_id=stored.memory_id, content=secret)
        self.assertTrue(removed["deleted"])
        result = core.run_sync(CycleInput(utterance="Quel thé convient ?", user_id="ada"))
        used = " ".join(result["reasoning"]["memory"]["used"])
        self.assertIn("thé vert confirmé", used)
        self.assertNotIn("thé noir ancien", used)
        self.assertNotIn("SECRET-BOB-A4", str(result["reasoning"]))
        self.assertNotIn(secret, str(result["reasoning"]))
        self.assertFalse(result["reasoning"]["memory"]["stored_as_preference"])
        self.assertEqual(select_depth("Quel thé convient ?"), 2)

    def test_plan_progress_keeps_finished_steps_and_records_revision(self) -> None:
        core = _core()
        created = core.run_sync(CycleInput(utterance="Prépare entièrement mon projet.", user_id="ada"))
        mission = core.missions.get("ada", created["mission_id"])
        self.assertIsNotNone(mission)
        assert mission is not None
        before = list(mission.subtasks)
        states = [item["state"] for item in mission.history]
        first = note_progress(core.missions, "ada", mission, mission.subtasks[0], "done")
        second = note_progress(core.missions, "ada", mission, mission.subtasks[1], "blocked")
        revised = revise_plan(core.missions, "ada", mission, "le délai a changé")
        self.assertEqual(first["completed"], [mission.subtasks[0]])
        self.assertFalse(first["restarted_completed"])
        self.assertEqual(second["status"], "blocked")
        self.assertTrue(revised["subtasks_kept"])
        self.assertEqual(mission.subtasks, before)
        self.assertEqual([item["state"] for item in mission.history[: len(states)]], states)
        self.assertIn("le délai a changé", revised["revisions"])
        outlook = created["reasoning"]["outlook"]
        self.assertFalse(outlook["certainty"])
        self.assertGreaterEqual(len(outlook["scenarios"]), 2)
        self.assertEqual(created["reasoning"]["explanation"]["private_bodies"], [])
        self.assertFalse(created["reasoning"]["explanation"]["certainty_claimed"])
