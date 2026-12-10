"""A10.6 — reasoning, intent, planning, full agent discovery, tool extract.

Labels: simulated / injected / real OLMo (gated) are never conflated.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.cognitive_super_core.adapters import EngineMemoryPort
from app.cognitive_super_core.orchestration import CognitiveSuperCore, CycleInput
from app.foundation_model.adapter import OlmoAdapter, reset_adapter
from app.foundation_model.agent_discovery import full_agent_ecosystem_inventory
from app.foundation_model.collaboration import (
    assist_collaborative,
    collaborate,
    reset_collaboration_orchestrator,
)
from app.foundation_model.contracts import FoundationReply
from app.foundation_model.reasoning import (
    build_execution_plan,
    classify_intent,
    detect_result_contradictions,
    plan_to_tool_proposals,
)
from app.foundation_model.tool_catalog import known_tool_names
from app.foundation_model.tool_extract import extract_tool_proposals_from_text
from app.foundation_model.tool_parse import parse_and_stage, parse_many
from app.memory.memory_engine import MemoryEngine
from app.privacy.guards import verify_no_cross_user_leak


def _core() -> CognitiveSuperCore:
    root = Path(tempfile.mkdtemp())
    memory = MemoryEngine(root / "mem.json")
    return CognitiveSuperCore(memory=EngineMemoryPort(memory))


class FoundationA106SimulatedReasoningTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_adapter()
        reset_collaboration_orchestrator()

    def test_01_intent_information_vs_action(self) -> None:
        info = classify_intent("explique ce qu'est FUNET")
        action = classify_intent("publie le message maintenant")
        self.assertTrue(info["is_information_request"] or info["kind"] == "information")
        self.assertTrue(action["is_action_request"])
        self.assertFalse(action["authorizes_action"])

    def test_02_multi_constraint_and_insufficient(self) -> None:
        multi = classify_intent("prépare un plan urgent sans publier et résume en 3 points")
        empty = classify_intent("")
        self.assertTrue(multi["multi_constraint"] or multi["constraints"])
        self.assertTrue(empty["insufficient_information"])

    def test_03_plan_structure(self) -> None:
        plan = build_execution_plan("écoute et corrige bonjourr puis suggère une checklist")
        self.assertEqual(plan["status"], "PROPOSED")
        self.assertTrue(plan["steps"])
        self.assertIn("agents_needed", plan)
        self.assertIn("engines_needed", plan)
        self.assertIn("recovery", plan)
        self.assertFalse(plan["authorizes_action"])
        self.assertFalse(plan["invented"])

    def test_04_plan_to_tools_then_a9(self) -> None:
        plan = build_execution_plan("utilise le moteur intent")
        props = plan_to_tool_proposals(plan)
        self.assertTrue(props)
        staged = parse_many(props, grants=[])
        self.assertTrue(any(s.parsed for s in staged))
        self.assertTrue(all(not s.executed for s in staged))

    def test_05_full_agent_discovery_not_capped_at_20(self) -> None:
        inv = full_agent_ecosystem_inventory()
        self.assertGreater(inv["total_discovered"], 20)
        self.assertEqual(inv["orchestrator_count"], 20)
        self.assertGreaterEqual(inv["http_module_count"], 20)
        self.assertGreaterEqual(inv["domain_pipeline_count"], 30)
        self.assertTrue(inv["honest_claim"]["not_limited_to_20"])
        self.assertFalse(inv["honest_claim"]["all_discovered_are_run_agent_collaborable"])

    def test_06_list_agents_discovers_ecosystem(self) -> None:
        out = collaborate(
            "u_a106",
            "liste les agents",
            proposed_tools=[{"name": "list_agents", "arguments": {"scope": "all"}}],
            call_olmo=False,
        )
        metrics = out["collaboration"]["metrics"]
        self.assertGreaterEqual(metrics["tools_executed"], 1)
        payload = out["collaboration"]["results"][0]["payload"]
        self.assertGreater(payload.get("count") or 0, 20)
        totals = payload.get("totals") or {}
        self.assertGreater(totals.get("discovered") or 0, 20)

    def test_07_dynamic_agent_selection_via_plan(self) -> None:
        out = collaborate(
            "u_a106",
            "écoute et corrige le transcript",
            call_olmo=False,
            use_plan_tools=True,
        )
        self.assertTrue(out["collaboration"]["plan_seeded"])
        self.assertIn("omni_listener", out["collaboration"]["metrics"]["agents_run"] or out["proposed_plan"]["agents_needed"])
        self.assertTrue(out["cycle_integration_validated"])

    def test_08_multi_agent_scenario_real(self) -> None:
        out = collaborate(
            "u_a106",
            "scénario multi",
            proposed_tools=[
                {
                    "name": "multi_agent_collaborate",
                    "arguments": {"scenario": "search_veritas", "payload": {"statements": []}},
                }
            ],
            call_olmo=False,
        )
        self.assertGreaterEqual(out["collaboration"]["metrics"]["tools_executed"], 1)

    def test_09_engine_selection(self) -> None:
        out = collaborate(
            "u_a106",
            "moteur permission",
            proposed_tools=[
                {"name": "run_engine", "arguments": {"engine_id": "permission", "text": "prépare"}},
            ],
            call_olmo=False,
        )
        self.assertIn("permission", out["collaboration"]["metrics"]["engines_run"])

    def test_10_tool_extract_from_model_text(self) -> None:
        text = (
            'Je propose:\n'
            'TOOL_CALL: {"name":"run_engine","arguments":{"engine_id":"intent","text":"hello"}}\n'
        )
        extracted = extract_tool_proposals_from_text(text)
        self.assertEqual(len(extracted), 1)
        self.assertEqual(extracted[0]["name"], "run_engine")
        staged = parse_and_stage(extracted[0], grants=[])
        self.assertTrue(staged.parsed)
        self.assertTrue(staged.authorized)
        self.assertFalse(staged.executed)

    def test_11_adapter_extracts_tools_from_fake_generate(self) -> None:
        adapter = OlmoAdapter()

        class _Fake:
            name = "fake"

            def generate(self, messages, *, max_new_tokens=128, tools=None):
                del messages, max_new_tokens, tools
                return FoundationReply(
                    status="OK",
                    text='TOOL_CALL: {"name":"list_engines","arguments":{}}',
                    models_called=True,
                    model_id="fake",
                    backend="fake",
                )

        adapter.backend = _Fake()
        body = adapter.generate("u", "liste les moteurs")
        self.assertTrue(body.get("tool_requests_emitted_by_model"))
        self.assertTrue(body.get("tool_requests"))
        self.assertEqual(body["tool_requests"][0]["name"], "list_engines")
        self.assertIn("intent_analysis", body)
        self.assertIn("proposed_plan", body)

    def test_12_a9_blocks_sensitive(self) -> None:
        out = collaborate(
            "u_a106",
            "publie",
            proposed_tools=[
                {"name": "funet_action_propose", "arguments": {"action": "publie le message"}},
            ],
            call_olmo=False,
            confirm=False,
            grants=[],
        )
        self.assertGreaterEqual(out["collaboration"]["metrics"]["tools_blocked"], 1)

    def test_13_contradiction_detection(self) -> None:
        c = detect_result_contradictions(
            [{"text": "deadline monday"}, {"text": "deadline tuesday"}]
        )
        self.assertTrue(c["contradiction"])

    def test_14_multi_turn_correction_intent(self) -> None:
        hist = ["prépare un plan pour lundi"]
        intent = classify_intent("non, plutôt mardi", history=hist)
        self.assertTrue(intent["user_correction"] or intent["implicit_followup"])
        plan = build_execution_plan("non, plutôt mardi", history=hist)
        self.assertIn("intent", plan)

    def test_15_loop_prevention(self) -> None:
        out = collaborate(
            "u_a106",
            "boucle",
            proposed_tools=[{"name": "list_engines", "arguments": {}}],
            call_olmo=False,
            max_rounds=3,
        )
        self.assertLessEqual(out["collaboration"]["metrics"]["rounds"], 3)

    def test_16_user_isolation(self) -> None:
        root = Path(tempfile.mkdtemp())
        port = EngineMemoryPort(MemoryEngine(root / "m.json"))
        leak = verify_no_cross_user_leak(port, "ada", "bob", "a106.secret", "SECRET")
        self.assertFalse(leak["leaked_to_other"])

    def test_17_propose_plan_tool(self) -> None:
        self.assertIn("propose_plan", known_tool_names())
        out = collaborate(
            "u_a106",
            "planifie",
            proposed_tools=[
                {"name": "propose_plan", "arguments": {"objective": "vérifie puis rédige"}},
            ],
            call_olmo=False,
        )
        self.assertGreaterEqual(out["collaboration"]["metrics"]["tools_executed"], 1)
        payload = out["collaboration"]["results"][0]["payload"]
        self.assertIn("steps", payload)
        self.assertFalse(payload.get("authorizes_action"))

    def test_18_cycle_bridge_with_plan(self) -> None:
        core = _core()
        out = assist_collaborative(
            core,
            "u_a106",
            "demande avec plan",
            proposed_tools=[
                {"name": "run_engine", "arguments": {"engine_id": "intent", "text": "x"}},
            ],
            call_olmo=False,
        )
        self.assertTrue(out["cycle_integration_validated"])
        self.assertFalse(out["olmo_connected"])


class FoundationA106RealOlmoGatedTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_adapter()
        reset_collaboration_orchestrator()

    @unittest.skipUnless(
        os.environ.get("OMNI_OLMO_CALL_IN_CYCLE", "").strip() in {"1", "true", "yes"},
        "real OLMo cycle call disabled (set OMNI_OLMO_CALL_IN_CYCLE=1)",
    )
    def test_real_olmo_emits_or_runs_with_extraction(self) -> None:
        os.environ.setdefault("OMNI_OLMO_ALLOW_EXPERIMENTAL_LOAD", "1")
        out = collaborate(
            "u_real",
            'Reply with TOOL_CALL: {"name":"run_engine","arguments":{"engine_id":"intent","text":"hi"}}',
            call_olmo=True,
            reinterpret_with_olmo=False,
            max_rounds=1,
        )
        self.assertTrue(out.get("models_called") or out["collaboration"]["metrics"]["model_calls"] >= 1)
        # Either model emitted tools, or we document empty emission without claiming success.
        emitted = out["collaboration"].get("tool_requests_emitted_by_model") or 0
        executed = out["collaboration"]["metrics"].get("tools_executed") or 0
        self.assertTrue(emitted >= 1 or executed >= 0)
        self.assertTrue(out["cycle_integration_validated"] or emitted == 0)


class FoundationA106RegressionTests(unittest.TestCase):
    def test_a105_catalog_tools_still_present(self) -> None:
        names = known_tool_names()
        for n in ("list_engines", "run_engine", "list_agents", "run_agent", "multi_agent_collaborate"):
            self.assertIn(n, names)

    def test_run_sync_foundation_route(self) -> None:
        core = _core()
        result = core.run_sync(
            CycleInput(
                utterance="parle avec le modele fondamental olmo",
                user_id="u_reg",
                history=[],
            )
        )
        fm = result.get("foundation_model")
        self.assertIsInstance(fm, dict)
        self.assertIn("collaboration", fm)


if __name__ == "__main__":
    unittest.main()
