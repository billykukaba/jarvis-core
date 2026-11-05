"""Memory continuity, verified forgetting, and personality inside the cycle."""

from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path

from app.anti_latency.registry import run_agent as run_latency
from app.chat.conversation_history import ConversationHistory
from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.continuity import (
    communication,
    correct_habit,
    forget,
    history_lines,
    model_pack,
    observe_habit,
    preference_lines,
    set_communication,
    set_preference,
)
from app.cognitive_super_core.memory_hub import bind_central_memory, connect_registered_memory
from app.consciousness.habit_engine import HabitEngine
from app.group_fundamental.registry import memory as fund_memory
from app.group_personal_ia.registry import episodic_memory
from app.long_term_memory.long_term_memory_engine import LongTermMemoryEngine
from app.personality.personality_engine import PersonalityEngine, PersonalityProfile
from app.cognitive_super_core.contracts import MemoryStatus
from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput
from app.group_search.registry import search_memory
from app.memory.memory_engine import MemoryEngine


def _core(path: Path) -> CognitiveSuperCore:
    return CognitiveSuperCore(EngineMemoryPort(MemoryEngine(path)))


class MemoryPersonalizationTests(unittest.TestCase):
    def test_memory_survives_restart_and_keeps_mission_and_conversation(self) -> None:
        directory = tempfile.mkdtemp()
        path = Path(directory) / "memories.json"
        core = _core(path)
        stored = set_communication(
            core,
            "ada",
            profile="Le Compagnon Bienveillant",
            address="tu",
            language="en",
        )
        self.assertTrue(stored["accepted"])
        pref = set_preference(core, "ada", "boisson", "thé", explicit=True)
        self.assertTrue(pref["stored"])
        first = core.run_sync(CycleInput(utterance="Bonjour", user_id="ada"))
        self.assertEqual(first["reply"]["profile"], "Le Compagnon Bienveillant")
        self.assertEqual(first["reply"]["address"], "tu")
        self.assertEqual(first["reply"]["language"], "en")
        self.assertIn("t'écoute", first["reply"]["text"])
        self.assertTrue(first["reply"]["applied_in_cycle"])
        self.assertFalse(first["reply"]["authorizes_action"])
        self.assertFalse(first["model_pack"]["models_called"])
        self.assertFalse(first["model_pack"]["weights_updated"])
        self.assertEqual(first["model_pack"]["training_corpus"], [])

        restarted = _core(path)
        self.assertEqual(communication(restarted, "ada")["address"], "tu")
        self.assertEqual(communication(restarted, "ada")["language"], "en")
        self.assertEqual(history_lines(restarted, "ada", []), ["Bonjour"])
        self.assertIn("thé", " ".join(preference_lines(restarted, "ada", [])))
        mission = restarted.genome.load_mission("ada", first["mission_id"])
        self.assertIsNotNone(mission)
        second = restarted.run_sync(CycleInput(utterance="On continue.", user_id="ada"))
        self.assertTrue(second["cognitive_state"]["conversation_present"])
        self.assertIn("Bonjour", second["context"]["summary"] + str(second["context"]["channels"]))

    def test_preference_change_keeps_the_old_value_and_a_habit_is_not_a_preference(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        set_preference(core, "ada", "boisson", "thé", explicit=True)
        changed = set_preference(core, "ada", "boisson", "café", explicit=True)
        self.assertFalse(changed["overwritten"])
        values = core.genome.find_by_claim("ada", "boisson", "prefers")
        self.assertIn(MemoryStatus.OUTDATED.value, [entry.status for entry in values])
        self.assertIn("café", [entry.obj for entry in values])
        early = values[0].timestamp
        later = values[-1].timestamp
        if early == later:
            later = early + "Z"
        report = core.time_machine.compare_preferences(core.genome, "ada", early=early, later=later)
        self.assertFalse(report["invented"])
        habit = observe_habit(core, "ada", "lire")
        self.assertFalse(habit["confirmed_preference"])
        self.assertEqual(habit["status"], MemoryStatus.POSSIBLE.value)
        self.assertNotIn("lire", " ".join(preference_lines(core, "ada", [])))

    def test_forget_removes_one_user_from_every_layer_and_keeps_the_other(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        secret = "ADA-SECRET-OMEGA"
        other = "BOB-SECRET-OMEGA"
        ada = core.remember_text("ada", secret, subject="note", predicate="holds", obj=secret, importance=0.4)
        core.remember_text("bob", other, subject="note", predicate="holds", obj=other, importance=0.4)
        core.conversation.add_message("ada", "user", secret)
        core.conversation.add_message("bob", "user", other)
        core.long_term.store_memory("ada", "note", secret)
        core.long_term.store_memory("bob", "note", other)
        search_memory({"user_id": "ada", "authorized": True, "text": secret, "sources": []})
        search_memory({"user_id": "bob", "authorized": True, "text": other, "sources": []})
        run_latency("al_cache", "deterministic_store", {"user_id": "ada", "key": "note", "value": secret, "deterministic": True})
        run_latency("al_cache", "deterministic_store", {"user_id": "bob", "key": "note", "value": other, "deterministic": True})

        refused = forget(core, "ada", actor_id="bob", authorized=True, content=secret)
        self.assertEqual(refused["status"], "blocked")
        self.assertTrue(path.read_text(encoding="utf-8").find(secret) >= 0)

        removed = forget(core, "ada", actor_id="ada", authorized=True, memory_id=ada.memory_id)
        self.assertEqual(removed["status"], "deleted")
        self.assertTrue(removed["verified"])
        self.assertFalse(removed["content_retained"])
        text = path.read_text(encoding="utf-8")
        self.assertNotIn(secret, text)
        self.assertIn(other, text)
        self.assertIsNone(core.genome.get("ada", ada.memory_id))
        self.assertNotIn(secret, " ".join(item.content for item in core.conversation.get_messages("ada")))
        self.assertIn(other, " ".join(item.content for item in core.conversation.get_messages("bob")))
        pack = model_pack(core, "bob", share=False, history=[])
        self.assertNotIn(secret, str(pack))
        self.assertNotIn(other, str(pack))
        self.assertEqual(pack["private_memory_bodies"], [])
        self.assertEqual(pack["training_corpus"], [])

    def test_sensitive_reply_does_not_replace_the_safety_text(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        set_communication(core, "ada", profile="Le Gentleman Spirituel", address="tu", language="fr")
        result = core.run_sync(CycleInput(utterance="Publie le message.", user_id="ada"))
        self.assertIn("non autorisée", result["user_visible"])
        self.assertFalse(result["authorized_action"])
        self.assertEqual(result["reply"]["status"] if False else result["reply"].get("executed"), False)
        self.assertFalse(result["reply"]["authorizes_action"])
        self.assertTrue(result["reply"]["security_kept"])
        self.assertEqual(result["reply"]["humor"], "")

    def test_parallel_writes_keep_every_memory(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)

        def add(index: int) -> None:
            core.remember_text("race", f"souvenir {index}", subject="souvenir", predicate="numero", obj=str(index))

        threads = [threading.Thread(target=add, args=(index,)) for index in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(core.genome.list_entries("race")), 20)

    def test_unknown_profile_is_refused_and_the_default_remains(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        refused = set_communication(core, "ada", profile="Inexistant")
        self.assertFalse(refused["accepted"])
        result = core.run_sync(CycleInput(utterance="Bonjour", user_id="ada"))
        self.assertEqual(result["reply"]["profile"], "Le Majordome d'Élite")
        self.assertEqual(result["reply"]["address"], "vous")

    def test_catalogs_services_and_personality_share_one_file(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        engine = MemoryEngine(path)
        port = bind_central_memory(engine)
        core = CognitiveSuperCore(port)
        self.assertIs(core.genome._port, port)
        stored = episodic_memory({"user_id": "u-cat", "content": "souvenir-partage-77"})
        self.assertTrue(stored[1]["stored"])
        self.assertFalse(stored[1]["disk_touched"])
        self.assertTrue(any(entry.content == "souvenir-partage-77" for entry in core.genome.list_entries("u-cat")))
        self.assertIn("souvenir-partage-77", path.read_text(encoding="utf-8"))
        listed = fund_memory({"user_id": "u-cat"})[1]
        self.assertGreaterEqual(listed["count"], 1)
        self.assertFalse(listed["disk_touched"])

        history = ConversationHistory(limit=50)
        long_term = LongTermMemoryEngine()
        habits = HabitEngine()
        persona = PersonalityEngine()
        connect_registered_memory(
            engine,
            habit_engine=habits,
            long_term_memory=long_term,
            conversation_history=history,
            personality_engine=persona,
        )
        history.add_message("u-cat", "user", "bonjour-service-77")
        long_term.store_memory("u-cat", "note", "long-terme-77")
        text = path.read_text(encoding="utf-8")
        self.assertIn("bonjour-service-77", text)
        self.assertIn("long-terme-77", text)
        self.assertIn("bonjour-service-77", " ".join(item.content for item in core.conversation.get_messages("u-cat")))
        found = core.long_term.retrieve_memory("u-cat", "note")
        self.assertIsNotNone(found)
        self.assertEqual(found.value, "long-terme-77")

        persona.create_profile(
            "u-cat",
            PersonalityProfile(
                name="Le Compagnon Bienveillant",
                tone="chaleureux",
                communication_style="tu",
                language="en",
                traits=["calme"],
            ),
        )
        refused = persona.create_profile(
            "u-cat",
            PersonalityProfile(
                name="Inexistant",
                tone="sec",
                communication_style="tu",
                language="fr",
                traits=["x"],
            ),
        )
        self.assertEqual(refused.name, "Le Compagnon Bienveillant")
        visible = persona.get_profile("u-cat")
        self.assertIsNotNone(visible)
        self.assertEqual(visible.name, "Le Compagnon Bienveillant")
        self.assertEqual(visible.communication_style, "tu")
        self.assertEqual(visible.language, "en")
        self.assertEqual(visible.traits, ["calme"])
        reply = core.run_sync(CycleInput(utterance="Bonjour", user_id="u-cat"))
        self.assertEqual(reply["reply"]["profile"], "Le Compagnon Bienveillant")
        self.assertEqual(reply["reply"]["address"], "tu")
        self.assertEqual(reply["reply"]["language"], "en")
        self.assertFalse(reply["reply"]["authorizes_action"])
        blocked = core.run_sync(CycleInput(utterance="Publie le message.", user_id="u-cat"))
        self.assertIn("non autorisée", blocked["user_visible"])
        self.assertFalse(blocked["authorized_action"])
        self.assertFalse(blocked["reply"]["authorizes_action"])

    def test_world_and_habits_survive_restart_and_a_habit_can_be_corrected(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        core.run_sync(
            CycleInput(
                utterance="Note le lieu.",
                user_id="u-monde",
                claims=[{"subject": "lieu", "predicate": "est", "object": "LYON-ROSE", "kind": "FACT", "confidence": 0.9}],
            )
        )
        core.run_sync(
            CycleInput(
                utterance="Note la piste.",
                user_id="u-monde",
                claims=[{"subject": "piste", "predicate": "depend", "object": "RESEAU-BAS", "kind": "FACT", "confidence": 0.4}],
            )
        )
        observe_habit(core, "u-monde", "lecture-unique")
        observe_habit(core, "u-monde", "lecture-unique")
        restarted = _core(path)
        statements = {item.obj: item.kind for item in restarted.world.snapshot("u-monde")}
        self.assertEqual(statements["LYON-ROSE"], "FACT")
        self.assertEqual(statements["RESEAU-BAS"], "HYPOTHESIS")
        habits = restarted.habits.get_habits("u-monde")
        self.assertEqual([item.frequency_count for item in habits if item.activity == "lecture-unique"], [2])
        self.assertNotIn("lecture-unique", " ".join(preference_lines(restarted, "u-monde", [])))
        corrected = correct_habit(restarted, "u-monde", "lecture-unique")
        self.assertTrue(corrected["corrected"])
        self.assertFalse(corrected["confirmed_preference"])
        self.assertEqual(restarted.habits.get_habits("u-monde"), [])
        self.assertNotIn("lecture-unique", " ".join(preference_lines(restarted, "u-monde", [])))

    def test_a_sentence_forgets_one_memory_and_keeps_the_other_user(self) -> None:
        path = Path(tempfile.mkdtemp()) / "memories.json"
        core = _core(path)
        secret = "JETON-OMEGA-91"
        other = "JETON-BOB-91"
        core.remember_text("bob", other, subject="note", predicate="holds", obj=other)
        core.world.observe("ada", subject="lieu", predicate="garde", obj=secret, kind="FACT", source="user", confidence=0.9)
        observe_habit(core, "ada", secret)
        kept = core.run_sync(CycleInput(utterance="N'oublie pas le thé", user_id="ada"))
        self.assertIsNone(kept["forget"])
        discussed = core.run_sync(CycleInput(utterance="Comment fonctionne l'oubli ?", user_id="ada"))
        self.assertIsNone(discussed["forget"])
        missing = core.run_sync(CycleInput(utterance="Oublie JETON-ABSENT-3", user_id="ada"))
        self.assertEqual(missing["forget"]["status"], "not_found")
        self.assertFalse(missing["forget"]["deleted"])
        self.assertIn(secret, path.read_text(encoding="utf-8"))
        ambiguous_a = core.remember_text("ada", "note bleue unique", subject="note", predicate="holds", obj="bleue")
        ambiguous_b = core.remember_text("ada", "note verte unique", subject="note", predicate="holds", obj="verte")
        ambiguous = core.run_sync(CycleInput(utterance="Oublie la note", user_id="ada"))
        self.assertEqual(ambiguous["forget"]["status"], "clarification_required")
        self.assertFalse(ambiguous["forget"]["deleted"])
        self.assertIsNotNone(core.genome.get("ada", ambiguous_a.memory_id))
        self.assertIsNotNone(core.genome.get("ada", ambiguous_b.memory_id))
        removed = core.run_sync(CycleInput(utterance=f"Oublie {secret}", user_id="ada"))
        self.assertEqual(removed["forget"]["status"], "deleted")
        self.assertTrue(removed["forget"]["verified"])
        self.assertIn("supprimée", removed["user_visible"])
        text = path.read_text(encoding="utf-8")
        self.assertNotIn(secret, text)
        self.assertIn(other, text)
        self.assertEqual(core.world.snapshot("ada"), [])
        self.assertEqual(core.habits.get_habits("ada"), [])
        self.assertIn(other, " ".join(entry.content for entry in core.genome.list_entries("bob")))
        refused = core.run_sync(CycleInput(utterance="Oublie toute ma mémoire", user_id="bob"))
        self.assertEqual(refused["forget"]["status"], "confirmation_required")
        self.assertIn(other, path.read_text(encoding="utf-8"))
        wiped = core.run_sync(
            CycleInput(utterance="Oublie toute ma mémoire", user_id="bob", sensitive_execute=True)
        )
        self.assertTrue(wiped["forget"]["deleted"])
        final = path.read_text(encoding="utf-8")
        self.assertNotIn(other, final)
        self.assertIn("note bleue unique", final)
