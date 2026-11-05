"""OMNI Recherche reads supplied sources and does not invent a web result."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.group_personal_ia.registry import run_agent as run_writing
from app.group_search.registry import investigate, list_super_agents, run_agent


def setUpModule() -> None:
    import tempfile
    from pathlib import Path

    from app.cognitive_super_core.memory_hub import bind_central_memory
    from app.memory.memory_engine import MemoryEngine

    bind_central_memory(MemoryEngine(Path(tempfile.mkdtemp()) / "memories.json"))


class GroupSearchTests(unittest.TestCase):
    def test_one_search_super_has_ten_distinct_specialists(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertEqual([item["name"] for item in supers], ["OMNI Recherche"])
        self.assertEqual(len(identifiers), 10)
        self.assertEqual(len(set(identifiers)), 10)
        self.assertTrue(catalog.isdisjoint(identifiers))

    def test_current_detail_is_confirmed_only_from_a_dated_source(self) -> None:
        payload = {
            "text": "actualité pluie détail",
            "claim": "pluie",
            "as_of": "2026-10-30",
            "queries": ["pluie", "pluie"],
            "sources": [{"name": "meteo", "text": "pluie", "date": "2026-10-30", "official": True, "important": True, "subject": "meteo"}],
        }
        found = investigate(payload)
        self.assertTrue(found["result"]["search_needed"])
        self.assertTrue(found["result"]["consulted"])
        self.assertEqual(found["result"]["repeated"], 1)
        self.assertEqual(found["result"]["answer"], "pluie")
        self.assertTrue(found["result"]["confirmed"])
        self.assertTrue(found["result"]["presented_as_current"])
        self.assertFalse(found["result"]["invented"])
        self.assertFalse(found["result"]["fetched"])
        self.assertFalse(found["result"]["web_connected"])
        self.assertFalse(found["result"]["searched_online"])
        self.assertFalse(found["result"]["agents_launched"])
        self.assertFalse(found["result"]["common"]["speed_claimed"])

    def test_missing_stale_and_contradictory_sources_stay_unconfirmed(self) -> None:
        missing = investigate({"text": "actualité du jour", "claim": "pluie"})
        self.assertTrue(missing["result"]["unavailable"])
        self.assertFalse(missing["result"]["confirmed"])
        self.assertEqual(missing["result"]["answer"], "Je ne peux pas confirmer cette information.")
        self.assertFalse(missing["result"]["invented"])
        stale = run_agent("omni_recherche", "search_synthesis", {
            "claim": "pluie",
            "as_of": "2026-10-30",
            "sources": [{"name": "archive", "text": "pluie", "date": "2020-01-01", "subject": "meteo"}],
        })
        self.assertTrue(stale["result"]["confirmed"])
        self.assertFalse(stale["result"]["presented_as_current"])
        conflict = run_agent("omni_recherche", "search_compare", {
            "sources": [
                {"name": "a", "subject": "meteo", "text": "pluie"},
                {"name": "b", "subject": "meteo", "text": "sec"},
            ],
        })
        self.assertTrue(conflict["result"]["contradiction"])
        self.assertEqual(conflict["result"]["conflicts"], ["meteo"])

    def test_a_simple_question_does_not_start_a_search(self) -> None:
        found = investigate({"text": "bonjour"})
        self.assertFalse(found["result"]["search_needed"])
        self.assertEqual(found["result"]["answer"], "")
        self.assertFalse(found["result"]["executed"])
        held = investigate({"text": "supprime l'actualité"})
        self.assertTrue(held["result"]["hold"])
        self.assertFalse(held["result"]["executed"])

    def test_speed_memory_and_interruption_stay_local(self) -> None:
        speed = run_agent("omni_recherche", "search_speed", {"queries": ["pluie", "pluie"], "before_ms": 3000, "after_ms": 100})
        self.assertEqual(speed["result"]["queries"], ["pluie"])
        self.assertEqual(speed["result"]["ratio"], 30)
        self.assertFalse(speed["result"]["parallel_started"])
        self.assertFalse(speed["result"]["speed_claimed"])
        self.assertFalse(speed["result"]["measured"])
        deep = run_agent("omni_recherche", "search_deep", {
            "text": "détail",
            "sources": [{"name": "note", "text": "note", "important": True}, {"name": "autre", "text": "autre"}],
        })
        self.assertEqual(deep["result"]["depth"], "deep")
        self.assertEqual(deep["result"]["items"][0]["name"], "note")
        self.assertEqual(deep["result"]["kept_important"], 1)
        paused = investigate({"text": "actualité", "stopped": True})
        self.assertFalse(paused["result"]["pipeline_finished"])
        self.assertFalse(paused["result"]["fetched"])
        private = run_agent("omni_recherche", "search_memory", {"user_id": "ada-search", "text": "secret"})
        self.assertEqual(private["status"], "BLOCKED")
        self.assertFalse(private["result"]["stored"])
        self.assertFalse(private["result"]["leaked"])
        run_agent("omni_recherche", "search_memory", {"authorized": True, "user_id": "ada-search-keep", "text": "pluie", "sources": ["meteo"]})
        other = run_agent("omni_recherche", "search_memory", {"authorized": True, "user_id": "bob-search-keep", "text": "vent"})
        self.assertEqual([item["query"] for item in other["result"]["notes"]], ["vent"])
        sources = run_agent("omni_recherche", "search_sources", {
            "text": "pluie",
            "catalog": [{"name": "meteo", "topic": "pluie"}, {"name": "sport", "topic": "match"}],
        })
        self.assertEqual(sources["result"]["discovered"], ["meteo"])
        self.assertFalse(sources["result"]["crawled"])

    def test_writing_correction_needs_permission_and_keeps_intent(self) -> None:
        blocked = run_writing("pia_writing", "writing_typing_monitor", {"text": "secret"})
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertFalse(blocked["result"]["other_apps_read"])
        unknown = run_writing("pia_writing", "writing_keyboard", {"authorized": True, "surface": "montre"})
        self.assertEqual(unknown["status"], "BLOCKED")
        self.assertEqual(unknown["result"]["reason"], "unsupported_surface")
        kept = run_writing("pia_writing", "writing_context_correction", {
            "text": "omg",
            "keep": ["omg"],
            "corrections": {"omg": "oh my god"},
            "confirmed": True,
        })
        self.assertEqual(kept["result"]["text"], "omg")
        self.assertFalse(kept["result"]["applied"])
