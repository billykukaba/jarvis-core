"""Four validation super-intelligences, each with ten roles.

Quality assurance and the discovery lab check supplied results. Human
experience shortens a supplied path, adapts a supplied accessibility need,
and keeps the user in control. Capability integration reads the registry
already in OMNI and reports gaps, contracts, permissions, and impact.

Nothing here runs a suite, attacks a system, calls a model, searches,
fetches a source, simulates, publishes, changes the interface, registers a
new capability, or opens a connection.
"""

from __future__ import annotations

from typing import Any, Callable

from app.anti_latency.registry import run_agent as run_latency
from app.cognitive_super_core.orchestration import CapabilityRegistry
from app.group_brain import registry as brain
from app.group_funet.pole import device_sync, reformulator, render_budget
from app.group_infrastructure import registry as infrastructure
from app.group_personal import work as personal_work
from app.group_personal_ia.registry import (
    accessibility_communication_adapter,
    engagement_state,
    user_control_preference_manager,
    user_overload_detector,
)

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _done(body: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return "COMPLETED", body


def capability_verifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    matched = brain.agent_capability_match(payload)[1]
    discovered = brain.capability_discovery({})[1]
    return _done({
        "matched": matched["matched"],
        "verified": bool(matched["matched"]),
        "search_available": discovered["search_available"],
        "agents_launched": False,
        "models_called": False,
    })


def contract_tester(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    contract = brain.task_contract(payload)[1]
    missing: list[str] = []
    if not isinstance(payload.get("agent_id"), str) or not payload.get("agent_id"):
        missing.append("agent_id")
    if not contract["objective"]:
        missing.append("objective")
    if not contract["done_when"]:
        missing.append("done_when")
    result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
    for field in brain._strings(payload.get("required_fields")):
        if field not in result:
            missing.append(field)
    return _done({
        "objective": contract["objective"],
        "done_when": contract["done_when"],
        "missing": missing,
        "respected": not missing,
        "executed": False,
        "tests_run": False,
    })


def integration_coordinator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.mission_planner(payload)[1]
    counted = infrastructure.testing(payload)[1]
    return _done({
        "steps": plan["steps"],
        "passed": counted["passed"],
        "failed": counted["failed"],
        "coordinated": bool(plan["steps"]),
        "tests_run": False,
        "executed": False,
    })


def output_quality(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    accepted = brain.final_validator(payload)[1]
    answer = payload.get("answer", payload.get("text"))
    critique = brain.answer_critic({"answer": answer})[1]
    evidence = brain.evidence_strength_evaluator(payload)[1]
    return _done({
        "accepted": accepted["accepted"],
        "complete": critique["complete"],
        "strength": evidence["strength"],
        "absolute_certainty": False,
        "used": False,
        "executed": False,
    })


def regression_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    regressions = []
    for item in payload.get("checks") or []:
        if isinstance(item, dict) and isinstance(item.get("name"), str) and item.get("before") == "passed" and item.get("after") == "failed":
            regressions.append(item["name"])
    return _done({
        "regressions": regressions,
        "detected": bool(regressions),
        "suite_run": False,
        "filesystem_scanned": False,
    })


def security_scenario(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    injection = infrastructure.prompt_injection_defense(payload)[1]
    gate = infrastructure.action_firewall(payload)[1]
    return _done({
        "injection_detected": injection["injection_detected"],
        "accepted_as_instruction": False,
        "allowed": gate["allowed"],
        "reason": gate["reason"],
        "executed": False,
        "attacked": False,
        "scenario_executed": False,
    })


def consistency_checker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = brain.agent_consensus(payload)[1]
    council = brain.council_validator(payload)[1]
    return _done({
        "verdict": report["verdict"],
        "coherent": council["coherent"],
        "vote_is_truth": False,
        "agents_launched": False,
    })


def benchmark_auditor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    quality = run_latency("al_routing", "quality_floor", payload)
    delay = personal_work.latency_compandor(payload)[1]
    return _done({
        "allowed": quality["result"].get("allowed", []),
        "selected": quality["result"].get("selected"),
        "total_ms": delay["total_ms"],
        "within_budget": delay["within_budget"],
        "guaranteed": False,
        "benchmarked": False,
        "models_called": False,
    })


def evidence_report(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = brain.evidence_strength_evaluator(payload)[1]
    composed = brain.response_composer({"parts": [str(body["strength"]), str(body["count"])]})[1]
    return _done({
        "text": composed["text"],
        "strength": body["strength"],
        "count": body["count"],
        "confidence_is_not_truth": True,
        "invented": False,
        "stored_external": False,
        "absolute_certainty": False,
    })


def release_readiness(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    change = infrastructure.deployment(payload)[1]
    verdict = brain.final_validator(payload)[1]
    accepted = change.get("accepted") is True and verdict.get("accepted") is True
    return _done({
        "ready": accepted,
        "accepted": accepted,
        "deployed": False,
        "published": False,
        "executed": False,
    })


def problem_formalizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    contract = brain.task_contract(payload)[1]
    assumptions = brain.hidden_assumption_detector(payload)[1]
    logic = brain.logical_reasoner(payload)[1]
    return _done({
        "objective": contract["objective"],
        "assumptions": assumptions["assumptions"],
        "contradiction": logic["contradiction"],
        "formalized": bool(contract["objective"]),
        "solved": False,
        "searched": False,
    })


def question_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    gaps = brain.knowledge_gap_detector(payload)[1]
    return _done({
        "missing": gaps["missing"],
        "questions": [f"que manque-t-il: {item}" for item in gaps["missing"]],
        "searched": False,
        "fetched": False,
        "called": False,
    })


def plan_designer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.learning_planner(payload)[1]
    return _done({"steps": plan["steps"], "executed": False, "searched": False})


def evidence_collector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = brain.evidence_strength_evaluator(payload)[1]
    return _done({
        "evidence": body["evidence"],
        "count": body["count"],
        "strength": body["strength"],
        "invented": False,
        "fetched": False,
        "searched": False,
    })


def hypothesis_generator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = brain.discovery_hypothesis_generator(payload)[1]
    return _done({
        "hypotheses": body["hypotheses"],
        "generated": body["generated"],
        "examined": False,
        "prediction_is_fact": False,
        "searched": False,
    })


def experiment_designer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.plan_critic(payload)[1]
    hypothesis = str(payload.get("hypothesis") or "").strip()
    return _done({
        "hypothesis": hypothesis,
        "acceptable": plan["acceptable"],
        "designed": bool(hypothesis) and plan["acceptable"] is True,
        "experiment_run": False,
        "executed": False,
        "prediction_is_fact": False,
    })


def simulation_planner(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    alternative = brain.counterfactual_reasoner(payload)[1]
    plan = brain.plan_critic(payload)[1]
    return _done({
        "alternative": alternative["alternative"],
        "is_fact": False,
        "acceptable": plan["acceptable"],
        "simulated": False,
        "executed": False,
    })


def result_interpreter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = brain.hypothesis_tester(payload)[1]
    return _done({
        "supported": body["supported"],
        "contradicted": body["contradicted"],
        "tested": body["tested"],
        "prediction_is_fact": False,
        "experiment_run": False,
    })


def reproducibility_checker(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    runs = []
    for item in payload.get("runs") or []:
        if isinstance(item, list):
            runs.append([value for value in item if isinstance(value, str)])
    same = len(runs) >= 2 and all(run == runs[0] for run in runs[1:])
    return _done({
        "reproducible": same,
        "compared": len(runs) >= 2,
        "rerun": False,
        "prediction_is_fact": False,
    })


def effort_analyzer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    critique = brain.reasoning_critic(payload)[1]
    original = brain._strings(payload.get("steps"))
    seen: list[str] = []
    wasted: list[str] = []
    for step in original:
        if step in seen:
            wasted.append(step)
        seen.append(step)
    return _done({
        "repeated": critique["repeated"],
        "wasted": wasted,
        "effort_removed": False,
        "applied": False,
    })


def simplicity_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    pruned = run_latency("al_reasoning", "redundant_step_pruner", payload)["result"]
    original = brain._strings(payload.get("steps"))
    steps = pruned.get("steps") if isinstance(pruned.get("steps"), list) else []
    return _done({
        "steps": steps,
        "simpler": steps != original and bool(steps),
        "applied": False,
        "checks_removed": False,
    })


def accessibility_adapter(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    body = accessibility_communication_adapter(payload)[1]
    body["interface_changed"] = False
    return "COMPLETED", body


def clarity_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    answer = str(payload.get("answer") or "")
    critique = brain.answer_critic({"answer": answer})[1]
    suggestion = reformulator({"text": answer})[1]
    clear = critique["complete"] is True and suggestion["suggestion"] == answer.strip() and "  " not in answer
    return _done({
        "clear": clear,
        "complete": critique["complete"],
        "suggestion": suggestion["suggestion"],
        "absolute_certainty": False,
        "rewritten": False,
        "model_used": False,
    })


def friction_detector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    overload = user_overload_detector(payload)[1]
    obstacles = brain._strings(payload.get("obstacles"))
    return _done({
        "overload": overload["overload"],
        "obstacles": obstacles,
        "friction": overload["overload"] is True or bool(obstacles),
        "sensor_read": False,
        "medical_advice": False,
        "diagnosis": False,
    })


def help_selector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    control = user_control_preference_manager(payload)[1]
    helps = brain._strings(payload.get("helps"))
    need = str(payload.get("need") or "").strip()
    offered = control.get("suggestions_offered") is True and bool(need) and bool(helps)
    return _done({
        "selected": helps[0] if offered else "",
        "offered": offered,
        "sent": False,
        "executed": False,
        "automated": False,
    })


def overload_controller(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = render_budget(payload)[1]["kept"]
    effects = brain._strings(payload.get("effects"))
    return _done({
        "kept": kept,
        "hidden": effects[len(kept):],
        "rendered": False,
        "displayed": False,
    })


def control_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, decision = personal_work.confirmation_decider(payload)
    critic = brain.action_critic(payload)[1]
    held = status == "BLOCKED" or critic["hold"] is True
    return status, {
        "hold": held,
        "needs_confirmation": held,
        "executed": False,
        "user_master": True,
    }


def multidevice_coordinator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = device_sync(payload)
    body["pushed"] = False
    return status, body


def satisfaction_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    engagement = engagement_state(payload)[1]
    critique = brain.answer_critic(payload)[1]
    engaged = engagement["engaged"] is True
    complete = critique["complete"] is True
    return _done({
        "engaged": engaged,
        "complete": complete,
        "satisfied": engaged and complete,
        "surveyed": False,
        "certainty": False,
        "sensor_read": False,
    })


def capability_registry(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    discovered = brain.capability_discovery({})[1]
    registry = CapabilityRegistry()
    records = []
    for name in brain._strings(payload.get("ids")):
        item = registry.get(name)
        records.append({
            "id": name,
            "available": bool(item and item.available),
            "state": item.state if item else "missing",
        })
    return _done({
        "records": records,
        "search_available": discovered["search_available"],
        "registered": False,
        "connected": False,
        "models_called": False,
    })


def connector_verifier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    routed = brain.tool_router(payload)[1]
    item = CapabilityRegistry().get(str(payload.get("capability") or ""))
    return _done({
        "tools": routed["tools"],
        "available": bool(item and item.available),
        "called": False,
        "connected": False,
        "models_called": False,
    })


def interface_compatibility(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    item = CapabilityRegistry().get(str(payload.get("capability") or ""))
    fields = set(brain._strings(payload.get("fields")))
    expected = list(item.inputs) if item else []
    missing = [name for name in expected if name not in fields]
    return _done({
        "compatible": bool(item) and not missing,
        "missing": missing,
        "called": False,
        "connected": False,
    })


def dependency_auditor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    resolved = personal_work.dependency_resolver(payload)[1]
    ordered = run_latency("al_parallel", "dependency_sorter", payload)
    body = {
        "missing": resolved["missing"],
        "installed": False,
        "parallel_started": False,
        "ordered": ordered["status"] == "COMPLETED",
    }
    if ordered["status"] != "COMPLETED":
        body["reason"] = ordered["result"].get("reason")
        return ordered["status"], body
    body["order"] = ordered["result"].get("order")
    return "COMPLETED", body


def integration_gap(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    registry = CapabilityRegistry()
    gaps = []
    for name in brain._strings(payload.get("required")):
        item = registry.get(name)
        if item is None or not item.available:
            gaps.append(name)
    return _done({
        "gaps": gaps,
        "found": bool(gaps),
        "connected": False,
        "invented": False,
        "called": False,
    })


def data_contract(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    record = payload.get("record") if isinstance(payload.get("record"), dict) else {}
    missing = [field for field in brain._strings(payload.get("required_fields")) if field not in record]
    return _done({
        "missing": missing,
        "valid": bool(record) and not missing,
        "executed": False,
        "called": False,
    })


def permission_propagation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    kept = brain.context_router(payload)[1]
    critic = brain.action_critic(payload)[1]
    source = payload.get("context") if isinstance(payload.get("context"), dict) else {}
    withheld = [key for key in source if isinstance(key, str) and key not in kept["context"]]
    held = critic["hold"] is True
    return _done({
        "context": kept["context"],
        "withheld": withheld,
        "hold": held,
        "forwarded": not held,
        "executed": False,
        "leaked": False,
    })


def integration_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    plan = brain.recovery_manager(payload)[1]
    return _done({
        "plan": plan["plan"],
        "retried": False,
        "connected": False,
        "executed": False,
    })


def capability_status(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    registry = CapabilityRegistry()
    records = []
    for name in brain._strings(payload.get("ids")):
        item = registry.get(name)
        if item is None or not item.available:
            label = "unavailable"
        elif item.state == "active":
            label = "operational"
        else:
            label = "partial"
        records.append({"id": name, "status": label, "called": False})
    return _done({"records": records, "called": False, "connected": False, "models_called": False})


def change_impact(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    changed = str(payload.get("changed") or "")
    impacted = []
    for item in payload.get("dependents") or []:
        if isinstance(item, dict) and isinstance(item.get("name"), str) and changed and changed in brain._strings(item.get("needs")):
            impacted.append(item["name"])
    return _done({"impacted": impacted, "estimated": True, "applied": False, "installed": False})


def report_composer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    composed = brain.response_composer(payload)[1]
    separated = brain.fact_hypothesis_separator(payload)[1]
    return _done({
        "text": composed["text"],
        "facts": separated["facts"],
        "hypotheses": separated["hypotheses"],
        "absolute_certainty": False,
        "published": False,
        "searched": False,
        "limits": ["hypothesis_is_not_fact", "not_searched"],
    })


HANDLERS: dict[str, Handler] = {
    "qa_capability_verifier": capability_verifier,
    "qa_contract_tester": contract_tester,
    "qa_integration_coordinator": integration_coordinator,
    "qa_output_quality": output_quality,
    "qa_regression_detector": regression_detector,
    "qa_security_scenario": security_scenario,
    "qa_consistency_checker": consistency_checker,
    "qa_benchmark_auditor": benchmark_auditor,
    "qa_evidence_report": evidence_report,
    "qa_release_readiness": release_readiness,
    "lab_problem_formalizer": problem_formalizer,
    "lab_question_generator": question_generator,
    "lab_plan_designer": plan_designer,
    "lab_evidence_collector": evidence_collector,
    "lab_hypothesis_generator": hypothesis_generator,
    "lab_experiment_designer": experiment_designer,
    "lab_simulation_planner": simulation_planner,
    "lab_result_interpreter": result_interpreter,
    "lab_reproducibility": reproducibility_checker,
    "lab_report_composer": report_composer,
    "ux_effort_analyzer": effort_analyzer,
    "ux_simplicity_optimizer": simplicity_optimizer,
    "ux_accessibility_adapter": accessibility_adapter,
    "ux_clarity_evaluator": clarity_evaluator,
    "ux_friction_detector": friction_detector,
    "ux_help_selector": help_selector,
    "ux_overload_controller": overload_controller,
    "ux_control_manager": control_manager,
    "ux_multidevice_coordinator": multidevice_coordinator,
    "ux_satisfaction_evaluator": satisfaction_evaluator,
    "cap_registry_manager": capability_registry,
    "cap_connector_verifier": connector_verifier,
    "cap_interface_compatibility": interface_compatibility,
    "cap_dependency_auditor": dependency_auditor,
    "cap_integration_gap": integration_gap,
    "cap_data_contract": data_contract,
    "cap_permission_propagation": permission_propagation,
    "cap_integration_recovery": integration_recovery,
    "cap_status_reporter": capability_status,
    "cap_change_impact": change_impact,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("qa_assurance", "OMNI Quality Assurance", tuple(list(HANDLERS)[0:10])),
    ("lab_discovery", "OMNI Discovery Lab", tuple(list(HANDLERS)[10:20])),
    ("ux_experience", "OMNI Human Experience", tuple(list(HANDLERS)[20:30])),
    ("cap_integration", "OMNI Capability Integration", tuple(list(HANDLERS)[30:40])),
)


def list_super_agents() -> list[dict[str, Any]]:
    return [{"super_id": super_id, "name": name, "agents": list(agents)} for super_id, name, agents in _SUPERS]


def list_agents(super_id: str) -> list[str]:
    for current, _name, agents in _SUPERS:
        if current == super_id:
            return list(agents)
    return []


def run_agent(super_id: str, agent_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id not in set(list_agents(super_id)):
        return {"super_id": super_id, "agent_id": agent_id, "status": "FAILED", "result": {"reason": "unknown_agent"}, "external_execution": False}
    status, result = HANDLERS[agent_id](payload or {})
    from app.common_intelligence import attach

    return attach("super_id", super_id, agent_id, status, result, payload)
