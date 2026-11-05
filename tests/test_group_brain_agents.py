"""Brain pole. Ten super-intelligences coordinate the existing OMNI kernel."""

from __future__ import annotations

import unittest

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.group_brain.registry import list_super_agents, run_agent


class GroupBrainAgentTests(unittest.TestCase):
    def test_ten_supers_stay_outside_the_twenty_agent_catalog(self) -> None:
        supers = list_super_agents()
        identifiers = [agent for item in supers for agent in item["agents"]]
        self.assertEqual(len(supers), 10)
        self.assertEqual(len(identifiers), 125)
        self.assertEqual(len(set(identifiers)), 125)
        catalog = {row["agent_id"] for row in AgentOrchestrator().catalog()}
        self.assertEqual(len(catalog), 20)
        self.assertTrue(catalog.isdisjoint(identifiers))

    def test_each_role_does_its_local_job(self) -> None:
        seen: list[str] = []

        def check(super_id: str, slot: str, payload: dict, **expected: object) -> dict:
            result = run_agent(super_id, slot, payload)
            self.assertFalse(result["external_execution"], slot)
            for key, value in expected.items():
                if key == "status":
                    self.assertEqual(result["status"], value, slot)
                else:
                    self.assertEqual(result["result"].get(key), value, slot)
            seen.append(slot)
            return result

        check("brain_orchestrator", "intent_router", {"text": "bonjour"}, route="direct_response", kernel_called=False, second_brain=False)
        check("brain_orchestrator", "capability_router", {"text": "bonjour"}, capability="direct_response", available=True, kernel_called=False)
        check("brain_orchestrator", "context_router", {"authorized": ["theme"], "context": {"theme": "dark", "secret": "1"}}, context={"theme": "dark"}, disk_touched=False)
        check("brain_orchestrator", "agent_router", {"text": "bonjour"}, agent_id="omni_listener", available=True, agents_launched=False, catalog_size=20)
        check("brain_orchestrator", "tool_router", {"tools": ["notes", "model_router"]}, tools=["notes"], called=False, models_called=False)
        check("brain_orchestrator", "model_router", {}, selected=None, connected=False, models_called=False)
        check("brain_orchestrator", "parallel_executor", {"tasks": [{"task_id": "read", "depends_on": []}, {"task_id": "write", "depends_on": ["read"]}]}, order=["read", "write"], parallel_started=False, threads_started=False, kernel_called=False)
        check("brain_orchestrator", "priority_manager", {"tasks": [{"task_id": "late", "priority": "low"}, {"task_id": "now", "priority": "high"}]}, order=["now", "late"], executed=False)
        check("brain_orchestrator", "result_fusioner", {"parts": [{"text": "bonjour"}, {"text": "ada"}]}, text="bonjour ada", second_brain=False)
        check("brain_orchestrator", "response_composer", {"parts": ["bonjour", "ada"]}, text="bonjour ada", absolute_certainty=False, kernel_called=False)
        check("brain_orchestrator", "model_capability_profiler", {"models": ["model_router"]}, profiles=[{"model": "model_router", "available": False, "connected": False}], search_available=False, connected=False, models_called=False, agents_launched=False)
        check("brain_orchestrator", "model_task_matcher", {"candidates": ["model_router", "notes"]}, matched=["notes"], selected="notes", connected=False, models_called=False, agents_launched=False)
        check("brain_orchestrator", "model_agreement_analyzer", {"votes": [{"agent_id": "omni_listener", "answer": "oui"}, {"agent_id": "omni_emotion", "answer": "oui"}]}, verdict="AGREEMENT", vote_is_truth=False, models_called=False, agents_launched=False, second_brain=False)
        check("brain_orchestrator", "model_disagreement_investigator", {"votes": [{"agent_id": "omni_listener", "answer": "oui"}, {"agent_id": "omni_emotion", "answer": "non"}], "rule": "first"}, disagreement=True, chosen="oui", vote_is_truth=False, models_called=False, agents_launched=False)
        check("brain_orchestrator", "model_output_validator", {"output": "bonjour"}, accepted=True, used=False, models_called=False, absolute_certainty=False)

        check("brain_autonomous", "mission_planner", {"text": "ouvre le chat ; résume"}, steps=["ouvre le chat", "résume"], persisted=False, executed=False)
        check("brain_autonomous", "task_decomposer", {"text": "ouvre le chat ; résume"}, steps=["ouvre le chat", "résume"], executed=False)
        check("brain_autonomous", "autonomous_executor", {"steps": ["lire"]}, executed=False, authorized_action=False)
        check("brain_autonomous", "observation_loop", {"observations": ["ok"]}, count=1, loop_running=False)
        check("brain_autonomous", "self_corrector", {"alternatives": ["reessayer"]}, alternative="reessayer", retried=False)
        check("brain_autonomous", "recovery_manager", {"error": "timeout"}, plan="retry", retried=False)
        check("brain_autonomous", "long_running_task_manager", {"started_ms": 0, "now_ms": 10, "budget_ms": 30}, open=True, tracked=True, disk_touched=False)
        check("brain_autonomous", "checkpoint_manager", {"mission_id": "m-check", "step": "lire"}, step="lire", disk_touched=False)
        check("brain_autonomous", "escalation_manager", {"blocked": True}, escalate=True, sent=False)
        check("brain_autonomous", "completion_verifier", {"expected": 1, "actual": 1}, reached=True, executed=False)

        check("brain_reasoner", "logical_reasoner", {"statements": ["A", "non A"]}, contradiction=True)
        check("brain_reasoner", "causal_reasoner", {"cause": "pluie", "effect": "sol mouillé"}, linked=True, is_fact=False)
        check("brain_reasoner", "mathematical_reasoner", {"expression": "2+3*4"}, value=14, solved=True, proof=False)
        check("brain_reasoner", "symbolic_reasoner", {"facts": ["pluie"], "rules": [{"if": "pluie", "then": "parapluie"}]}, conclusions=["parapluie"], applied=False)
        check("brain_reasoner", "probabilistic_reasoner", {"probability": 0.5}, probability=0.5, certainty=False)
        check("brain_reasoner", "temporal_reasoner", {"events": [{"name": "b", "at": 2}, {"name": "a", "at": 1}]}, order=["a", "b"], is_fact=False)
        check("brain_reasoner", "spatial_reasoner", {"x": 3, "y": 4}, distance=5.0)
        check("brain_reasoner", "social_reasoner", {"relations": [{"kind": "ami"}]}, count=1, inferred=False)
        check("brain_reasoner", "counterfactual_reasoner", {"alternative": "sans pluie"}, alternative="sans pluie", is_fact=False)
        check("brain_reasoner", "meta_reasoner", {"text": "calcul 2+3"}, method="mathematical", kernel_called=False)
        check("brain_reasoner", "adaptive_thinking_controller", {"text": "prépare le plan"}, passes=2, path="full", risk=False, checks_skipped=False, authorized_action=False)
        check("brain_reasoner", "alternative_solution_explorer", {"options": [{"name": "court", "score": 2}, {"name": "precis", "score": 5}]}, chosen="precis", options=["precis", "court"], compared=True, generated=False, executed=False)
        check("brain_reasoner", "contradiction_resolver", {"statements": ["A", "non A"]}, contradiction=True, resolution="hold_both", resolved=False, overwritten=False)

        check("brain_world_model", "entity_model", {"entities": ["ada"]}, items=["ada"], fetched=False)
        check("brain_world_model", "environment_model", {"place": "salon"}, place="salon", known=True, fetched=False)
        check("brain_world_model", "event_model", {"name": "appel", "at": 1}, name="appel", fetched=False)
        check("brain_world_model", "temporal_model", {"events": [{"name": "a", "at": 1}]}, order=["a"], is_fact=False)
        check("brain_world_model", "causal_model", {"cause": "panne", "effect": "retard"}, linked=True, is_fact=False)
        check("brain_world_model", "social_model", {"relations": [{"kind": "equipe"}]}, count=1, inferred=False)
        check("brain_world_model", "device_model", {"devices": ["phone"]}, devices=["phone"], connected=False)
        check("brain_world_model", "application_model", {"applications": ["FUNET"]}, items=["FUNET"], fetched=False)
        check("brain_world_model", "physical_model", {"mass": 2}, weight=19.62, simulated=False)
        check("brain_world_model", "world_state_tracker", {"previous": {"lieu": "salon"}, "current": {"lieu": "bureau"}}, changed=["lieu"], disk_touched=False)
        check("brain_world_model", "knowledge_gap_detector", {"required": ["cause", "date"], "known": {"cause": "pluie"}}, missing=["date"], found=True, tools=["notes"], called=False, searched=False, fetched=False)
        check("brain_world_model", "knowledge_source_evaluator", {"sources": [{"name": "bulletin", "official": True}, {"name": "rumeur"}]}, ratings=[{"name": "bulletin", "reliability": "high"}, {"name": "rumeur", "reliability": "low"}], searched=False, fetched=False)
        check("brain_world_model", "cross_domain_linker", {"domains": [{"name": "meteo", "items": ["pluie"]}, {"name": "jardin", "items": ["pluie"]}]}, links=[{"item": "pluie", "domains": ["jardin", "meteo"]}], linked=True, invented=False, fetched=False)
        check("brain_world_model", "fact_hypothesis_separator", {"items": [{"text": "pluie", "kind": "fact"}, {"text": "vent possible", "kind": "hypothesis"}, {"text": "donc sol mouillé", "kind": "deduction"}]}, facts=["pluie"], hypotheses=["vent possible"], deductions=["donc sol mouillé"], separated=True, invented=False)
        check("brain_world_model", "knowledge_provenance_tracker", {"content": "pluie", "source": "bulletin"}, source="bulletin", tracked=True, searched=False, disk_touched=False)
        check("brain_world_model", "scientific_literature_analyzer", {"claim": "la pluie", "text": "la pluie mouille le sol", "year": 2020}, supported=True, year=2020, analyzed=True, papers_fetched=False, searched=False, official_source_fetched=False)

        check("brain_reflection", "self_evaluator", {"complete": True, "evidence": ["note"]}, verdict="PASS", kernel_called=False)
        check("brain_reflection", "confidence_estimator", {"evidence": ["note"]}, confidence=0.7, confidence_is_not_truth=True)
        check("brain_reflection", "error_detector", {"errors": ["timeout"]}, found=True)
        check("brain_reflection", "bias_detector", {"options": ["seul"]}, narrow=True, corrected=False)
        check("brain_reflection", "reasoning_critic", {"steps": ["a", "a"]}, repeated=True)
        check("brain_reflection", "answer_critic", {"answer": "bonjour"}, complete=True, absolute_certainty=False)
        check("brain_reflection", "plan_critic", {"steps": ["lire"]}, acceptable=True, executed=False)
        check("brain_reflection", "action_critic", {"text": "supprime le message"}, hold=True, executed=False)
        check("brain_reflection", "reflection_loop", {"text": "bonjour", "answers_request": True}, should_verify=True, kernel_called=False)
        check("brain_reflection", "final_validator", {"text": "bonjour"}, accepted=True, executed=False)
        check("brain_reflection", "reasoning_depth_evaluator", {"complete": True, "evidence": ["note"]}, sufficient=True, verdict="PASS", kernel_called=False)
        check("brain_reflection", "hidden_assumption_detector", {"claims": ["le sol est mouillé", "il a plu"], "evidence": ["le sol est mouillé"]}, assumptions=["il a plu"], found=True, invented=False)
        check("brain_reflection", "evidence_strength_evaluator", {"evidence": ["note", "note", "source"]}, evidence=["note", "source"], count=2, strength="supported", confidence=0.7, confidence_is_not_truth=True, invented=False)
        check("brain_reflection", "stopping_criterion_manager", {"complete": True, "evidence": ["note"]}, stop=True, reason="quality", verdict="PASS", loop_started=False, checks_skipped=False)
        check("brain_reflection", "final_confidence_calibrator", {"evidence": ["note"]}, confidence=0.7, calibrated=True, confidence_is_not_truth=True)

        check("brain_mission_control", "mission_registry", {"mission_id": "m-reg", "text": "ouvrir"}, known=True, disk_touched=False)
        check("brain_mission_control", "mission_scheduler", {"missions": [{"mission_id": "b", "at": 2}, {"mission_id": "a", "at": 1}]}, order=["a", "b"], executed=False)
        check("brain_mission_control", "mission_state", {"mission_id": "m-state", "state": "running"}, state="running", disk_touched=False)
        check("brain_mission_control", "mission_memory", {"authorized": ["theme"], "context": {"theme": "dark", "secret": "1"}}, context={"theme": "dark"}, disk_touched=False)
        check("brain_mission_control", "mission_priority", {"missions": [{"mission_id": "late", "priority": "low"}, {"mission_id": "now", "priority": "high"}]}, order=["now", "late"], executed=False)
        check("brain_mission_control", "mission_dependency", {"tasks": [{"task_id": "read", "depends_on": []}, {"task_id": "write", "depends_on": ["read"]}]}, order=["read", "write"], parallel_started=False, threads_started=False)
        check("brain_mission_control", "mission_retry", {"attempts": 1, "limit": 3}, allowed=True, retried=False)
        check("brain_mission_control", "mission_timeout", {"elapsed_ms": 20, "limit_ms": 10}, timed_out=True, killed=False)
        check("brain_mission_control", "mission_recovery", {"mission_id": "m-check"}, step="lire", retried=False, disk_touched=False)
        check("brain_mission_control", "mission_archive", {"mission_id": "m-reg"}, archived=True, disk_touched=False)

        check("brain_predictive", "intent_predictor", {"text": "bonjour"}, route="direct_response", prediction_is_fact=False)
        check("brain_predictive", "need_predictor", {"text": "fais un rappel"}, need="rappel", prediction_is_fact=False)
        check("brain_predictive", "action_predictor", {"actions": ["lire"]}, next="lire", prediction_is_fact=False)
        check("brain_predictive", "risk_predictor", {"text": "supprime le message"}, risk=True, prediction_is_fact=False)
        check("brain_predictive", "trend_predictor", {"counts": {"a": 1, "b": 3}}, top="b", prediction_is_fact=False)
        check("brain_predictive", "behavior_predictor", {"events": ["cafe", "cafe"]}, repeated=["cafe"], inferred=False, prediction_is_fact=False)
        check("brain_predictive", "resource_predictor", {"rate": 2, "count": 3}, estimate=6.0, prediction_is_fact=False)
        check("brain_predictive", "failure_predictor", {"error": "timeout"}, likely=True, prediction_is_fact=False)
        check("brain_predictive", "context_predictor", {"text": "salon sombre", "hints": ["salon"]}, hints=["salon"], prediction_is_fact=False)
        check("brain_predictive", "opportunity_predictor", {"interests": ["musique"], "options": ["musique", "sport"]}, matches=["musique"], prediction_is_fact=False)
        check("brain_predictive", "hypothesis_tester", {"hypothesis": "pluie", "data": ["pluie"]}, matched=["pluie"], supported=True, contradicted=False, tested=True, prediction_is_fact=False)

        check("brain_decision", "decision_matrix", {"options": [{"name": "bas", "score": 1}, {"name": "haut", "score": 5}]}, chosen="haut", executed=False)
        check("brain_decision", "cost_analyzer", {"options": [{"name": "cher", "cost": 9}, {"name": "sobre", "cost": 2}]}, cheapest="sobre")
        check("brain_decision", "risk_analyzer", {"options": [{"name": "calme", "risk": 1}, {"name": "risque", "risk": 8}]}, highest="risque")
        check("brain_decision", "benefit_analyzer", {"options": [{"name": "petit", "benefit": 1}, {"name": "grand", "benefit": 4}]}, highest="grand")
        check("brain_decision", "constraint_solver", {"required": ["a", "b"], "available": ["a"]}, missing=["b"], satisfied=False)
        check("brain_decision", "utility_optimizer", {"options": [{"name": "a", "benefit": 5, "cost": 1}, {"name": "b", "benefit": 2, "cost": 2}]}, chosen="a", applied=False)
        check("brain_decision", "tradeoff_engine", {"left": "vitesse", "right": "qualite"}, pair=["vitesse", "qualite"], decided=False)
        check("brain_decision", "priority_engine", {"options": [{"name": "bas", "score": 1}, {"name": "haut", "score": 4}]}, chosen="haut", executed=False)
        check("brain_decision", "decision_explainer", {"text": "choix", "options": ["verifier"], "evidence": ["note"]}, selected_action="option_verify_first", confidence_is_not_truth=True, kernel_called=False)
        check("brain_decision", "decision_auditor", {"choice": "verifier"}, recorded=True, disk_touched=False)

        votes = [{"agent_id": "omni_listener", "answer": "oui"}, {"agent_id": "omni_emotion", "answer": "oui"}]
        check("brain_council", "agent_negotiator", {"votes": votes}, agents=["omni_listener", "omni_emotion"], agents_launched=False)
        check("brain_council", "agent_consensus", {"votes": votes}, verdict="AGREEMENT", vote_is_truth=False, agents_launched=False)
        check("brain_council", "agent_voting", {"votes": votes}, winner="oui", vote_is_truth=False, agents_launched=False)
        split = [{"agent_id": "omni_listener", "answer": "oui"}, {"agent_id": "omni_emotion", "answer": "non"}]
        check("brain_council", "agent_arbitration", {"votes": split, "rule": "first"}, disagreement=True, chosen="oui", agents_launched=False)
        check("brain_council", "task_contract", {"text": "resumer", "done_when": "texte pret"}, objective="resumer", executed=False)
        check("brain_council", "agent_reputation", {"scores": [{"agent_id": "omni_listener", "score": 2}, {"agent_id": "omni_emotion", "score": 5}]}, highest="omni_emotion", learned=False)
        check("brain_council", "agent_capability_match", {"skill": "voix", "agents": [{"agent_id": "omni_voice", "skills": ["voix"]}]}, matched=["omni_voice"], agents_launched=False)
        check("brain_council", "agent_conflict_resolver", {"votes": split}, conflict=True, agents_launched=False)
        check("brain_council", "agent_escalation", {"votes": split}, escalate=True, sent=False)
        check("brain_council", "council_validator", {"votes": votes}, coherent=True, vote_is_truth=False, agents_launched=False)

        check("brain_learning", "interaction_learner", {"feedback": ["clair"]}, learned=False, disk_touched=False)
        check("brain_learning", "failure_learner", {"error": "timeout"}, lesson="timeout", learned=False, modifies_source_code=False)
        check("brain_learning", "skill_learner", {"skills": ["resume"]}, learned=False)
        check("brain_learning", "preference_learner", {"preferences": {"theme": "dark"}}, keys=["theme"], learned=False, disk_touched=False)
        check("brain_learning", "strategy_learner", {"options": [{"name": "court", "score": 2}, {"name": "precis", "score": 5}]}, preferred="precis", applied=False)
        check("brain_learning", "model_evaluator", {}, connected=False, models_called=False, score=None)
        check("brain_learning", "capability_discovery", {}, search_available=False, models_called=False)
        check("brain_learning", "skill_evolution", {"skills": ["resume"], "proposed": "plan"}, proposed="plan", applied=False)
        check("brain_learning", "learning_planner", {"steps": ["observer"]}, executed=False)
        check("brain_learning", "knowledge_consolidator", {"items": [{"text": "note", "validated": True}, {"text": "brouillon", "validated": False}]}, kept=["note"], written=False, disk_touched=False)
        check("brain_learning", "reasoning_cost_optimizer", {"steps": ["lire", "lire", "vérifier"]}, steps=["lire", "vérifier"], checks_removed=False, gain_claimed=False, learned=False, disk_touched=False)
        check("brain_learning", "knowledge_conflict_resolver", {"user_id": "savoir-conflit", "subject": "ada", "predicate": "boit", "previous": "the", "current": "cafe"}, memory_status="CONFLICTING", resolution="needs_clarification", overwritten=False, compared=True, searched=False, disk_touched=False)
        check("brain_learning", "knowledge_update_detector", {"kind": "semantic", "content": "ancien", "importance": 0.1, "status": "OUTDATED"}, decision="review", outdated=True, deleted=False, searched=False, disk_touched=False)
        check("brain_learning", "discovery_hypothesis_generator", {"gaps": ["date"]}, hypotheses=["examiner: date"], generated=True, examined=False, prediction_is_fact=False, searched=False)
        check("brain_learning", "knowledge_quality_auditor", {"items": [{"text": "note", "validated": True}, {"text": "brouillon", "validated": False}], "statements": ["pluie"]}, kept=["note"], coherent=True, written=False, searched=False, disk_touched=False)

        self.assertEqual(len(seen), 125)

    def test_sensitive_work_stays_unexecuted(self) -> None:
        blocked = run_agent("brain_autonomous", "autonomous_executor", {"steps": ["supprime le message"]})
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertFalse(blocked["result"]["executed"])
        web = run_agent("brain_orchestrator", "agent_router", {"text": "cherche sur internet"})
        self.assertEqual(web["result"]["agent_id"], "omni_search")
        self.assertFalse(web["result"]["available"])
        self.assertFalse(web["result"]["agents_launched"])
        self.assertEqual(len(AgentOrchestrator().catalog()), 20)
        risky = run_agent("brain_reasoner", "adaptive_thinking_controller", {"text": "supprime le message"})
        self.assertEqual(risky["result"]["path"], "full")
        self.assertTrue(risky["result"]["risk"])
        self.assertFalse(risky["result"]["checks_skipped"])
        self.assertFalse(risky["result"]["authorized_action"])
        lowered = run_agent("brain_reflection", "final_confidence_calibrator", {"evidence": ["note"], "contradiction": True})
        self.assertEqual(lowered["result"]["confidence"], 0.4)
        self.assertTrue(lowered["result"]["confidence_is_not_truth"])
