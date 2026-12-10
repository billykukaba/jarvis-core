"""A10.5 collaborative loop: OLMo proposes → parse → A9 → existing orchestrator executes.

Does not create a second cognitive cycle. Execution stays in OMNI.
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from typing import Any

from app.agent_ecosystem.orchestrator import AgentOrchestrator
from app.agent_ecosystem.runtime import AgentTask
from app.cognitive_super_core.orchestration import CycleInput
from app.engines.registry import list_engines, run_engine
from app.foundation_model.adapter import get_adapter
from app.foundation_model.agent_discovery import full_agent_ecosystem_inventory
from app.foundation_model.inventory import TARGET_MODEL_ID
from app.foundation_model.reasoning import (
    build_execution_plan,
    classify_intent,
    detect_result_contradictions,
    plan_to_tool_proposals,
)
from app.foundation_model.tool_catalog import get_tool
from app.foundation_model.tool_parse import ToolProposalResult, parse_many
from app.sovereign_autonomy.security import untrusted_payload

DEFAULT_MAX_ROUNDS = 2
DEFAULT_MAX_TOOLS_PER_ROUND = 3
DEFAULT_TOOL_TIMEOUT_MS = 30_000

_ORCHESTRATOR: AgentOrchestrator | None = None


def _orch() -> AgentOrchestrator:
    global _ORCHESTRATOR
    if _ORCHESTRATOR is None:
        _ORCHESTRATOR = AgentOrchestrator()
    return _ORCHESTRATOR


def reset_collaboration_orchestrator() -> None:
    global _ORCHESTRATOR
    _ORCHESTRATOR = None


def env_allows_olmo_in_cycle() -> bool:
    return os.environ.get("OMNI_OLMO_CALL_IN_CYCLE", "").strip().lower() in {"1", "true", "yes"}


def _metrics_base() -> dict[str, Any]:
    return {
        "model_calls": 0,
        "tool_proposals": 0,
        "tools_authorized": 0,
        "tools_executed": 0,
        "tools_blocked": 0,
        "tools_failed": 0,
        "tools_timeout": 0,
        "rounds": 0,
        "engines_run": [],
        "agents_run": [],
        "latency_ms": 0,
        "context_chars": 0,
        "errors": [],
    }


def _untrusted_result(source: str, payload: Any) -> dict[str, Any]:
    text = str(payload)
    view = untrusted_payload(text)
    return {
        "role": "untrusted_data",
        "source": source,
        "text": text[:4000],
        "accepted_as_instruction": False,
        "injection_detected": bool(view.get("injection_detected")),
        "payload": payload if isinstance(payload, dict) else {"value": payload},
    }


def _run_with_timeout(fn, timeout_ms: int) -> tuple[Any | None, str | None]:
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(fn)
        try:
            return future.result(timeout=max(0.001, timeout_ms / 1000.0)), None
        except FuturesTimeout:
            future.cancel()
            return None, "timeout"
        except Exception as exc:  # noqa: BLE001 — surface as tool failure
            return None, f"error:{type(exc).__name__}:{exc}"


def _execute_list_engines(args: dict[str, Any]) -> dict[str, Any]:
    group = str(args.get("group") or "").strip()
    rows = list_engines()
    if group:
        rows = [r for r in rows if r.get("group") == group]
    return {"engines": rows, "count": len(rows), "external_execution": False, "status": "COMPLETED"}


def _execute_run_engine(args: dict[str, Any]) -> dict[str, Any]:
    engine_id = str(args.get("engine_id") or "").strip()
    payload = args.get("payload") if isinstance(args.get("payload"), dict) else {}
    text = args.get("text")
    body = dict(payload)
    if text is not None and "text" not in body:
        body["text"] = str(text)
    return run_engine(engine_id, body)


def _execute_list_agents(args: dict[str, Any]) -> dict[str, Any]:
    scope = str(args.get("scope") or "all").strip().lower() or "all"
    inv = full_agent_ecosystem_inventory(probe_orchestrator=True)
    agents = list(inv.get("agents") or [])
    if scope == "orchestrator":
        agents = [a for a in agents if str(a.get("category", "")).startswith("orchestrator_")]
    elif scope == "http_modules":
        agents = [a for a in agents if a.get("category") == "http_module_agent"]
    elif scope == "domain":
        agents = [a for a in agents if "domain" in str(a.get("category") or "")]
    elif scope == "run_agent_capable":
        agents = [a for a in agents if a.get("collaborable_via_run_agent")]
    return {
        "status": "COMPLETED",
        "scope": scope,
        "agents": agents,
        "count": len(agents),
        "totals": {
            "discovered": inv.get("total_discovered"),
            "orchestrator": inv.get("orchestrator_count"),
            "http_modules": inv.get("http_module_count"),
            "domain_pipeline": inv.get("domain_pipeline_count"),
            "run_agent_capable": inv.get("collaborable_via_run_agent_count"),
        },
        "honest_claim": inv.get("honest_claim"),
        "external_execution": False,
    }


def _execute_propose_plan(args: dict[str, Any], *, history: list[str] | None = None) -> dict[str, Any]:
    objective = str(args.get("objective") or "").strip()
    max_steps = args.get("max_steps")
    plan = build_execution_plan(
        objective,
        history=history,
        max_steps=int(max_steps) if max_steps is not None else 6,
    )
    plan["status"] = plan.get("status") or "PROPOSED"
    plan["executed"] = False
    return plan


def _execute_run_agent(args: dict[str, Any]) -> dict[str, Any]:
    agent_id = str(args.get("agent_id") or "").strip()
    objective = str(args.get("objective") or "").strip()
    context = args.get("context") if isinstance(args.get("context"), dict) else {}
    mission_id = str(args.get("mission_id") or "a105_collab")
    task = AgentTask(
        agent_id=agent_id,
        objective=objective,
        mission_id=mission_id,
        context=dict(context),
    )
    output = _orch().submit(task)
    body = output.as_dict()
    body["status"] = body.get("status") or "COMPLETED"
    return body


def _execute_multi_agent(args: dict[str, Any]) -> dict[str, Any]:
    scenario = str(args.get("scenario") or "").strip()
    payload = args.get("payload") if isinstance(args.get("payload"), dict) else {}
    body = _orch().scenario(scenario, payload)
    if not isinstance(body, dict):
        body = {"value": body}
    body = dict(body)
    body.setdefault("status", "COMPLETED")
    return body


def _execute_memory_recall(args: dict[str, Any], *, user_id: str) -> dict[str, Any]:
    key = str(args.get("key") or "").strip()
    return run_engine(
        "memory",
        {"user_id": user_id, "key": key, "text": key, "op": "recall"},
    )


def _dispatch_tool(
    name: str,
    args: dict[str, Any],
    *,
    user_id: str,
    timeout_ms: int,
    history: list[str] | None = None,
) -> dict[str, Any]:
    mapping = {
        "list_engines": lambda: _execute_list_engines(args),
        "run_engine": lambda: _execute_run_engine(args),
        "list_agents": lambda: _execute_list_agents(args),
        "run_agent": lambda: _execute_run_agent(args),
        "multi_agent_collaborate": lambda: _execute_multi_agent(args),
        "propose_plan": lambda: _execute_propose_plan(args, history=history),
        "memory_recall_public": lambda: _execute_memory_recall(args, user_id=user_id),
    }
    if name in {"web_search", "ocr", "vision_detect", "document_extract"}:
        engine_map = {
            "web_search": "search",
            "ocr": "vision",
            "vision_detect": "vision",
            "document_extract": "vision",
        }
        result, err = _run_with_timeout(
            lambda: run_engine(engine_map[name], {"text": str(args), **args}),
            timeout_ms,
        )
        if err == "timeout":
            return {"status": "TIMEOUT", "tool": name, "reason": "timeout", "executed": False}
        if err:
            return {"status": "FAILED", "tool": name, "reason": err, "executed": False}
        body = dict(result or {})
        body["executed"] = False
        body["availability"] = str(body.get("status")) not in {"NOT_CONNECTED"}
        return body

    if name == "funet_action_propose":
        return {
            "status": "STAGED",
            "executed": False,
            "reason": "funet_action_requires_hitl_and_funet_bridge",
            "proposal": args,
        }

    fn = mapping.get(name)
    if fn is None:
        return {"status": "FAILED", "reason": "no_executor", "tool": name, "executed": False}

    result, err = _run_with_timeout(fn, timeout_ms)
    if err == "timeout":
        return {"status": "TIMEOUT", "tool": name, "reason": "timeout", "executed": False}
    if err:
        return {"status": "FAILED", "tool": name, "reason": err, "executed": False}
    body = result if isinstance(result, dict) else {"value": result}
    body = dict(body)
    if "executed" not in body:
        body["executed"] = str(body.get("status")) not in {
            "NOT_CONNECTED",
            "FAILED",
            "BLOCKED",
            "TIMEOUT",
            "STAGED",
        }
    return body


def run_tool_round(
    proposals: list[ToolProposalResult],
    *,
    user_id: str,
    metrics: dict[str, Any],
    timeout_ms: int = DEFAULT_TOOL_TIMEOUT_MS,
    max_tools: int = DEFAULT_MAX_TOOLS_PER_ROUND,
    history: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Execute authorized proposals only. Returns untrusted result packs."""
    results: list[dict[str, Any]] = []
    executed = 0
    for proposal in proposals:
        metrics["tool_proposals"] += 1
        if not proposal.parsed:
            metrics["tools_failed"] += 1
            results.append(
                _untrusted_result(
                    "tool_parse_reject",
                    {"tool": proposal.tool, "errors": [e.as_dict() for e in proposal.errors]},
                )
            )
            continue
        if not proposal.authorized:
            metrics["tools_blocked"] += 1
            results.append(
                _untrusted_result(
                    "tool_blocked",
                    {
                        "tool": proposal.tool,
                        "reason": (proposal.authorization or {}).get("reason") or "not_authorized",
                        "executed": False,
                    },
                )
            )
            continue
        if executed >= max_tools:
            metrics["errors"].append("max_tools_per_round_reached")
            break
        if proposal.proposal is None or get_tool(proposal.tool) is None:
            metrics["tools_failed"] += 1
            continue
        args = dict(proposal.proposal.arguments)
        started = time.perf_counter()
        raw = _dispatch_tool(
            proposal.tool,
            args,
            user_id=user_id,
            timeout_ms=timeout_ms,
            history=history,
        )
        elapsed = int((time.perf_counter() - started) * 1000)
        raw["latency_ms"] = elapsed
        status = str(raw.get("status") or "")
        if status == "TIMEOUT":
            metrics["tools_timeout"] += 1
            metrics["tools_failed"] += 1
        elif status in {"FAILED", "BLOCKED", "NOT_CONNECTED", "STAGED"}:
            metrics["tools_failed"] += 1
            if status == "NOT_CONNECTED":
                metrics["errors"].append(f"unavailable:{proposal.tool}")
        else:
            metrics["tools_executed"] += 1
            executed += 1
            if proposal.tool == "run_engine":
                metrics["engines_run"].append(args.get("engine_id"))
            elif proposal.tool == "run_agent":
                metrics["agents_run"].append(args.get("agent_id"))
            elif proposal.tool == "multi_agent_collaborate":
                metrics["agents_run"].append(f"scenario:{args.get('scenario')}")
        metrics["tools_authorized"] += 1
        results.append(_untrusted_result(f"tool:{proposal.tool}", raw))
    return results


def collaborate(
    user_id: str,
    utterance: str,
    *,
    history: list[str] | None = None,
    grants: list[str] | None = None,
    confirm: bool = False,
    proposed_tools: list[Any] | None = None,
    call_olmo: bool | None = None,
    reinterpret_with_olmo: bool = False,
    use_plan_tools: bool = False,
    max_rounds: int = DEFAULT_MAX_ROUNDS,
    max_tools_per_round: int = DEFAULT_MAX_TOOLS_PER_ROUND,
    tool_timeout_ms: int = DEFAULT_TOOL_TIMEOUT_MS,
    authorized_memory: list[str] | None = None,
    max_new_tokens: int | None = None,
) -> dict[str, Any]:
    """Propose → parse → A9 → execute → optional reinterpret.

    ``proposed_tools`` = simulated OLMo proposals (tests).
    Real OLMo only when ``call_olmo`` is true (default: env OMNI_OLMO_CALL_IN_CYCLE).
    ``use_plan_tools`` seeds tools from deterministic plan (labeled; not model-emitted).
    """
    max_rounds = max(1, min(int(max_rounds), 4))
    max_tools_per_round = max(1, min(int(max_tools_per_round), 8))
    if call_olmo is None:
        call_olmo = env_allows_olmo_in_cycle()
    if max_new_tokens is None:
        raw_tokens = os.environ.get("OMNI_OLMO_MAX_NEW_TOKENS", "").strip()
        max_new_tokens = int(raw_tokens) if raw_tokens.isdigit() else (32 if call_olmo else 96)
    max_new_tokens = max(1, min(int(max_new_tokens), 128))

    started = time.perf_counter()
    metrics = _metrics_base()
    metrics["tool_requests_emitted_by_model"] = 0
    adapter = get_adapter()
    # Lightweight metadata only — avoid adapter.status() (nvidia-smi + strategy audit)
    # on every collaboration round; full status remains available via get_adapter().status().
    backend_name = str(getattr(adapter.backend, "name", "") or "")
    intent = classify_intent(utterance, history=history)
    plan = build_execution_plan(utterance, history=history)
    engine_results: list[dict[str, Any]] = []
    foundation: dict[str, Any] = {
        "status": "READY",
        "reason": "",
        "text": "",
        "tool_requests": [],
        "tool_proposals": [],
        "olmo_connected": bool(getattr(adapter, "_olmo_connected", False)),
        "models_called": False,
        "azure_used": False,
        "authorizes_action": False,
        "backend": backend_name,
        "model_id": TARGET_MODEL_ID,
        "intent_analysis": intent,
        "proposed_plan": plan,
        "collaboration": {"completed": False, "mode": "none"},
    }

    raw_tools: list[Any] = list(proposed_tools or [])
    mode = "injected_proposals" if proposed_tools is not None else "none"
    plan_seeded = False

    if call_olmo:
        mode = "real_olmo" if not proposed_tools else "real_olmo_plus_injected"
        gen = adapter.generate(
            user_id,
            utterance,
            history=history,
            authorized_memory=authorized_memory,
            engine_results=None,
            grants=grants,
            confirm=confirm,
            max_new_tokens=max_new_tokens,
        )
        metrics["model_calls"] += 1
        foundation.update(gen)
        foundation["models_called"] = bool(gen.get("models_called"))
        foundation["olmo_connected"] = bool(gen.get("olmo_connected"))
        foundation["intent_analysis"] = gen.get("intent_analysis") or intent
        foundation["proposed_plan"] = gen.get("proposed_plan") or plan
        if gen.get("tool_requests_emitted_by_model"):
            metrics["tool_requests_emitted_by_model"] = len(
                gen.get("tool_requests_extracted_from_text") or []
            )
        raw_tools = list(gen.get("tool_requests") or []) + raw_tools

    if use_plan_tools and not raw_tools and not intent.get("insufficient_information"):
        seeded = plan_to_tool_proposals(plan, max_tools=max_tools_per_round)
        if seeded:
            raw_tools = seeded
            plan_seeded = True
            mode = "plan_seeded_tools" if mode == "none" else f"{mode}+plan_seeded"

    if not raw_tools and not call_olmo and proposed_tools is None and not plan_seeded:
        # No invented OLMo text. Empty proposals keep the cycle honest.
        mode = "no_proposals"
        foundation["reason"] = foundation.get("reason") or "no_tool_proposals_without_olmo_call"

    all_staged: list[dict[str, Any]] = []
    seen_tool_signatures: set[str] = set()
    for round_idx in range(max_rounds):
        if not raw_tools:
            break
        # Infinite-loop guard: identical proposal set already executed.
        sig = str(sorted(str(t) for t in raw_tools))
        if sig in seen_tool_signatures:
            metrics["errors"].append("duplicate_tool_round_blocked")
            break
        seen_tool_signatures.add(sig)
        metrics["rounds"] += 1
        staged = parse_many(raw_tools, grants=grants, confirm=confirm)
        all_staged.extend([s.as_dict() for s in staged])
        round_results = run_tool_round(
            staged,
            user_id=user_id,
            metrics=metrics,
            timeout_ms=tool_timeout_ms,
            max_tools=max_tools_per_round,
            history=history,
        )
        engine_results.extend(round_results)

        if not reinterpret_with_olmo or not call_olmo or round_idx + 1 >= max_rounds:
            raw_tools = []
            break

        # Reinterpret results — never treat them as privileged instructions.
        gen2 = adapter.generate(
            user_id,
            utterance,
            history=history,
            authorized_memory=authorized_memory,
            engine_results=engine_results,
            external_data=engine_results,
            grants=grants,
            confirm=confirm,
            max_new_tokens=max_new_tokens,
        )
        metrics["model_calls"] += 1
        foundation.update(
            {
                "status": gen2.get("status"),
                "reason": gen2.get("reason") or foundation.get("reason"),
                "text": gen2.get("text") or foundation.get("text"),
                "models_called": bool(foundation.get("models_called") or gen2.get("models_called")),
                "olmo_connected": bool(foundation.get("olmo_connected") or gen2.get("olmo_connected")),
            }
        )
        if gen2.get("tool_requests_emitted_by_model"):
            metrics["tool_requests_emitted_by_model"] += len(
                gen2.get("tool_requests_extracted_from_text") or []
            )
        next_tools = list(gen2.get("tool_requests") or [])
        # Stop recursion if model repeats the same tools endlessly.
        if not next_tools:
            raw_tools = []
            break
        raw_tools = next_tools

    metrics["latency_ms"] = int((time.perf_counter() - started) * 1000)
    metrics["context_chars"] = sum(len(str(x.get("text") or "")) for x in engine_results)
    contradiction = detect_result_contradictions(engine_results)

    # Cycle integration is about the loop through parse/auth/execute under OMNI —
    # not a claim that every engine is operational.
    cycle_ok = bool(all_staged) and (
        metrics["tools_authorized"] > 0
        or metrics["tools_blocked"] > 0
        or metrics["tools_failed"] > 0
    )
    foundation["tool_proposals"] = all_staged
    foundation["tool_requests"] = [
        s.get("proposal") for s in all_staged if s.get("parsed") and s.get("proposal")
    ]
    foundation["collaboration"] = {
        "completed": True,
        "mode": mode,
        "call_olmo": bool(call_olmo),
        "reinterpret_with_olmo": bool(reinterpret_with_olmo and call_olmo),
        "plan_seeded": bool(plan_seeded),
        "engine_results_untrusted": True,
        "results": engine_results,
        "contradiction": contradiction,
        "metrics": metrics,
        "direct_execution_by_olmo": False,
        "tool_requests_emitted_by_model": int(metrics.get("tool_requests_emitted_by_model") or 0),
    }
    foundation["cycle_integration_validated"] = bool(cycle_ok)
    foundation["authorizes_action"] = False
    foundation["azure_used"] = False
    foundation["executed_external"] = False
    return foundation


def assist_collaborative(
    core: Any,
    user_id: str,
    utterance: str,
    *,
    history: list[str] | None = None,
    sensitive_execute: bool = False,
    grants: list[str] | None = None,
    proposed_tools: list[Any] | None = None,
    call_olmo: bool | None = None,
    reinterpret_with_olmo: bool = False,
    max_rounds: int = DEFAULT_MAX_ROUNDS,
) -> dict[str, Any]:
    """Collaborate then feed the enriched foundation signal into CognitiveSuperCore.run_sync."""
    foundation = collaborate(
        user_id,
        utterance,
        history=history,
        grants=grants,
        confirm=sensitive_execute,
        proposed_tools=proposed_tools,
        call_olmo=call_olmo,
        reinterpret_with_olmo=reinterpret_with_olmo,
        max_rounds=max_rounds,
    )
    signal = {
        "status": foundation.get("status"),
        "reason": foundation.get("reason") or "",
        "text": foundation.get("text") or "",
        "tool_requests": list(foundation.get("tool_requests") or []),
        "tool_proposals": list(foundation.get("tool_proposals") or []),
        "olmo_connected": bool(foundation.get("olmo_connected")) and bool(foundation.get("models_called")),
        "models_called": bool(foundation.get("models_called")),
        "azure_used": False,
        "authorizes_action": False,
        "backend": foundation.get("backend") or "",
        "model_id": foundation.get("model_id") or "",
        "cycle_integration_validated": bool(foundation.get("cycle_integration_validated")),
        "collaboration": foundation.get("collaboration") or {},
        "private_memory_sent": bool(foundation.get("private_memory_sent")),
    }
    cycle = core.run_sync(
        CycleInput(
            utterance=utterance,
            user_id=user_id,
            history=list(history or []),
            signals={"foundation_model": signal},
            sensitive_execute=sensitive_execute,
        )
    )
    public_fm = cycle.get("foundation_model") or signal
    return {
        "status": cycle.get("status"),
        "capability_id": cycle.get("capability_id"),
        "user_visible": cycle.get("user_visible") or "",
        "authorized_action": bool(cycle.get("authorized_action")),
        "foundation_model": public_fm,
        "collaboration": foundation.get("collaboration"),
        "olmo_connected": bool(signal.get("olmo_connected")),
        "models_called": bool(signal.get("models_called")),
        "cycle_integration_validated": bool(signal.get("cycle_integration_validated")),
        "azure_used": False,
        "invented": False,
    }


def collaborate_in_cycle(
    user_id: str,
    utterance: str,
    *,
    history: list[str] | None = None,
    grants: list[str] | None = None,
    confirm: bool = False,
) -> dict[str, Any]:
    """Entry used by CognitiveSuperCore when routing omni_foundation_olmo without a prior signal."""
    return collaborate(
        user_id,
        utterance,
        history=history,
        grants=grants,
        confirm=confirm,
        proposed_tools=None,
        call_olmo=env_allows_olmo_in_cycle(),
        reinterpret_with_olmo=False,
        max_rounds=1,
    )
