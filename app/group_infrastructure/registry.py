"""Pôle VI. Five infrastructure super-intelligences, each with ten roles.

Performance, edge and cloud, security, development, and resilience call the
catalogs already in OMNI. Nothing here starts a processor, opens a cloud
session, encrypts a payload, deploys code, or restores a file.
"""

from __future__ import annotations

from typing import Any, Callable

from app.anti_latency.registry import run_agent as run_latency
from app.engines.registry import run_engine
from app.group_brain import registry as brain
from app.group_calls.registry import run_agent as run_calls
from app.group_calls.work import secure_note_encrypter
from app.group_funet.pole import connection_state, device_sync, render_budget, resume_sync, transfer_optimizer, version_guard
from app.group_funet.registry import run_agent as run_funet
from app.group_hyper_lives.registry import run_agent as run_hyper
from app.group_personal import pole as personal_pole
from app.group_personal import work as personal_work
from app.group_personal.registry import _HANDLERS as _personal_handlers
from app.sovereign_autonomy.security import authorize, untrusted_payload

Handler = Callable[[dict[str, Any]], tuple[str, dict[str, Any]]]


def _envelope(runner: Callable[..., dict[str, Any]], super_id: str, agent_id: str, payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = runner(super_id, agent_id, payload)
    return result["status"], dict(result["result"])


def gpu_scheduler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_funet, "camera_magic_3d", "gpu_pipeline_optimizer", payload)


def npu_scheduler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = run_engine("model_router", payload)
    body = dict(result["result"])
    body["npu_used"] = False
    return result["status"], body


def cpu_scheduler(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.parallel_threader(payload)


def memory_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.memory_allocator(payload)


def render_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return render_budget(payload)


def thermal_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_hyper, "ultra_low_latency", "thermal_throttle_guard", payload)


def battery_manager(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = run_engine("resource_router", payload)
    return result["status"], dict(result["result"])


def bandwidth_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_hyper, "ultra_low_latency", "adaptive_bitrate_shifter", payload)


def latency_optimizer(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.latency_compandor(payload)


def resource_predictor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return brain.resource_predictor(payload)


def edge_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_latency, "al_routing", "local_first", payload)


def cloud_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if payload.get("authorized") is not True:
        return "BLOCKED", {"destination": "local", "cloud_connected": False, "azure_used": False}
    result = run_engine("resource_router", payload)
    body = dict(result["result"])
    body["cloud_connected"] = False
    body["azure_used"] = False
    return result["status"], body


def hybrid_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return battery_manager(payload)


def model_router(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return brain.model_router(payload)


def model_weakness_registry(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = run_engine("model_router", {})
    records = []
    for item in payload.get("weaknesses") or []:
        if isinstance(item, dict) and isinstance(item.get("model"), str) and isinstance(item.get("limit"), str):
            records.append({"model": item["model"], "limit": item["limit"], "connected": False})
    if not records:
        records.append({"model": "model_router", "limit": "not_connected", "connected": False})
    return route["status"], {"records": records, "measured": False, "models_called": False, "azure_used": False}


def model_quality_benchmark(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = _envelope(run_latency, "al_routing", "quality_floor", payload)
    body["benchmarked"] = False
    body["models_called"] = False
    return status, body


def model_fallback_selector(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = model_failover(payload)
    body["compatible"] = body.get("selected") == "local"
    return status, body


def model_cost_latency_evaluator(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    cost = run_latency("al_routing", "cost_rank", payload)
    delay = run_latency("al_routing", "latency_rank", payload)
    return "COMPLETED", {
        "lowest_cost": cost["result"].get("selected"),
        "lowest_latency": delay["result"].get("selected"),
        "compared": True,
        "models_called": False,
        "azure_used": False,
    }


def model_availability_monitor(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    route = run_engine("model_router", {})
    _status, filtered = _envelope(run_latency, "al_routing", "availability_filter", payload)
    return route["status"], {
        "connected": False,
        "allowed": filtered.get("allowed", []),
        "removed": filtered.get("removed", []),
        "models_called": False,
        "azure_used": False,
    }


def device_continuity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return device_sync(payload)


def p2p_mesh(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_hyper, "ultra_low_latency", "udp_fast_route", payload)


def federated_learning(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = _envelope(run_latency, "al_memory", "user_partition", payload)
    body["federated_learning"] = False
    body["raw_data_centralized"] = False
    return status, body


def offline_mode(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return connection_state(payload)


def distributed_compute(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_latency, "al_parallel", "independent_grouper", payload)


def data_synchronization(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return transfer_optimizer(payload)


def identity(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.identity_verifier(payload)


def authentication(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_funet, "cloud_sync", "cryptographic_verifier", payload)


def authorization(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.permission_controller(payload)


def encryption(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return secure_note_encrypter(payload)


def post_quantum(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.quantum_encrypter(payload)


def zero_knowledge(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.memory_shield(payload)


def action_firewall(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    grants = payload.get("grants") if isinstance(payload.get("grants"), list) else []
    report = authorize(str(payload.get("action") or ""), set(grants), confirm=payload.get("confirm") is True, untrusted=str(payload.get("untrusted") or ""))
    report["executed"] = False
    return "COMPLETED", report


def prompt_injection_defense(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    report = untrusted_payload(str(payload.get("text") or ""))
    report["executed"] = False
    return "COMPLETED", report


def agent_security(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.component_security_checker(payload)


def security_audit(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.security_auditor(payload)


def code_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.code_generator(payload)


def code_analysis(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.code_analyzer(payload)


def sandbox(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _personal_handlers["sandbox_executer"](payload)


def testing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.test_result_analyzer(payload)


def debugging(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.bug_hunter(payload)


def dependency_management(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.dependency_resolver(payload)


def api_generation(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.api_binder(payload)


def refactoring(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.refactoring_engine(payload)


def deployment(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_pole.change_verifier(payload)


def rollback(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    _status, checked = personal_pole.change_verifier(payload)
    preserved = checked.get("accepted") is True
    if payload.get("authorized") is not True:
        return "BLOCKED", {
            "rollback_performed": False,
            "restored": False,
            "overwritten": False,
            "preserved": preserved,
            "reason": "confirmation_required",
        }
    if not preserved:
        return "BLOCKED", {
            "rollback_performed": False,
            "restored": False,
            "overwritten": False,
            "preserved": False,
            "reason": "validation_required",
        }
    status, body = _personal_handlers["rollback_controller"](payload)
    body["restored"] = False
    body["overwritten"] = False
    body["preserved"] = True
    return status, body


def failure_detection(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return personal_work.anomalous_behavior(payload)


def self_healing(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_calls, "video_gap_repair", "connection_auto_healer", payload)


def crash_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    result = run_engine("recovery", payload)
    return result["status"], dict(result["result"])


def session_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return resume_sync(payload)


def network_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_hyper, "ultra_low_latency", "packet_loss_concealer", payload)


def data_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    status, body = version_guard(payload)
    body["restored"] = False
    return status, body


def service_failover(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_hyper, "fusion_multi_flux", "host_switch_controller", payload)


def model_failover(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return _envelope(run_latency, "al_routing", "fallback_local", payload)


def agent_failover(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return brain.agent_capability_match(payload)


def disaster_recovery(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    return crash_recovery(payload)


HANDLERS: dict[str, Handler] = {
    "inf_gpu_scheduler": gpu_scheduler,
    "inf_npu_scheduler": npu_scheduler,
    "inf_cpu_scheduler": cpu_scheduler,
    "inf_memory_optimizer": memory_optimizer,
    "inf_render_optimizer": render_optimizer,
    "inf_thermal_manager": thermal_manager,
    "inf_battery_manager": battery_manager,
    "inf_bandwidth_optimizer": bandwidth_optimizer,
    "inf_latency_optimizer": latency_optimizer,
    "inf_resource_predictor": resource_predictor,
    "inf_edge_router": edge_router,
    "inf_cloud_router": cloud_router,
    "inf_hybrid_router": hybrid_router,
    "inf_model_router": model_router,
    "inf_model_weakness_registry": model_weakness_registry,
    "inf_model_quality_benchmark": model_quality_benchmark,
    "inf_model_fallback_selector": model_fallback_selector,
    "inf_model_cost_latency": model_cost_latency_evaluator,
    "inf_model_availability_monitor": model_availability_monitor,
    "inf_device_continuity": device_continuity,
    "inf_p2p_mesh": p2p_mesh,
    "inf_federated_learning": federated_learning,
    "inf_offline_mode": offline_mode,
    "inf_distributed_compute": distributed_compute,
    "inf_data_sync": data_synchronization,
    "inf_identity": identity,
    "inf_authentication": authentication,
    "inf_authorization": authorization,
    "inf_encryption": encryption,
    "inf_post_quantum": post_quantum,
    "inf_zero_knowledge": zero_knowledge,
    "inf_action_firewall": action_firewall,
    "inf_prompt_injection": prompt_injection_defense,
    "inf_agent_security": agent_security,
    "inf_security_audit": security_audit,
    "inf_code_generation": code_generation,
    "inf_code_analysis": code_analysis,
    "inf_sandbox": sandbox,
    "inf_testing": testing,
    "inf_debugging": debugging,
    "inf_dependency_management": dependency_management,
    "inf_api_generation": api_generation,
    "inf_refactoring": refactoring,
    "inf_deployment": deployment,
    "inf_rollback": rollback,
    "inf_failure_detection": failure_detection,
    "inf_self_healing": self_healing,
    "inf_crash_recovery": crash_recovery,
    "inf_session_recovery": session_recovery,
    "inf_network_recovery": network_recovery,
    "inf_data_recovery": data_recovery,
    "inf_service_failover": service_failover,
    "inf_model_failover": model_failover,
    "inf_agent_failover": agent_failover,
    "inf_disaster_recovery": disaster_recovery,
}

_SUPERS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("inf_performance", "OMNI Performance", tuple(list(HANDLERS)[0:10])),
    ("inf_edge_cloud", "OMNI Edge-Cloud", tuple(list(HANDLERS)[10:25])),
    ("inf_security", "OMNI Security", tuple(list(HANDLERS)[25:35])),
    ("inf_developer", "OMNI Developer", tuple(list(HANDLERS)[35:45])),
    ("inf_resilience", "OMNI Resilience", tuple(list(HANDLERS)[45:55])),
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
