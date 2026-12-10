"""OMNI-owned OLMo adapter. Runtime-agnostic; A9 gates apply outside."""

from __future__ import annotations

import os
from typing import Any

from app.engines import audit_log
from app.foundation_model.backends.transformers_backend import TransformersBackend
from app.foundation_model.backends.unavailable import UnavailableBackend
from app.foundation_model.agent_discovery import discoverable_for_olmo
from app.foundation_model.contracts import FoundationReply, parse_tool_requests
from app.foundation_model.controlled_context import build_controlled_context, context_to_messages
from app.foundation_model.hardware import load_decision, runtime_prepare_decision
from app.foundation_model.inventory import TARGET_MODEL_ID, official_inventory
from app.foundation_model.load_strategy import audit_all_strategies, select_strategy
from app.foundation_model.reasoning import build_execution_plan, classify_intent
from app.foundation_model.runtime import ensure_model_root, runtime_status, try_import_runtime
from app.foundation_model.tool_extract import extract_tool_proposals_from_text
from app.foundation_model.tool_parse import parse_many
from app.sovereign_autonomy.security import authorize

try:
    from app.foundation_model import artifacts as _artifacts
except Exception:  # pragma: no cover - optional during partial checkouts
    _artifacts = None


def _module_present(name: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(name) is not None


class OlmoAdapter:
    def __init__(self, backend: Any | None = None) -> None:
        self._local_inference_validated = False
        self._olmo_connected = False
        self.backend = backend or self._select_backend()

    def _select_backend(self) -> Any:
        # Prefer Transformers for A10.2/A10.3 safetensors path.
        # Optional GGUF backend only when explicitly selected and available.
        selected = select_strategy()
        if selected.get("id") == "gguf_q4_llamacpp" and selected.get("allowed"):
            try:
                from app.foundation_model.backends.llama_cpp_backend import LlamaCppBackend

                gguf = LlamaCppBackend()
                if gguf.available():
                    return gguf
            except Exception:
                pass
        if _module_present("transformers") and _module_present("torch"):
            return TransformersBackend()
        return UnavailableBackend()

    def status(self) -> dict[str, Any]:
        decision = load_decision()
        prepare = runtime_prepare_decision()
        backend_status = self.backend.status() if hasattr(self.backend, "status") else {}
        model_loaded = bool(backend_status.get("model_loaded"))
        real_infer = bool(
            self._local_inference_validated
            or backend_status.get("real_inference")
            or backend_status.get("models_called")
        )
        return {
            "adapter": "OlmoAdapter",
            "model_id": TARGET_MODEL_ID,
            "backend": getattr(self.backend, "name", "unknown"),
            "model_loaded": model_loaded,
            "local_inference_validated": bool(self._local_inference_validated or real_infer),
            "adapter_ready": True,
            "cycle_integration_validated": False,
            "olmo_connected": bool(self._olmo_connected),
            "models_called": bool(real_infer),
            "azure_used": False,
            "inventory": official_inventory(),
            "hardware_gate": decision,
            "runtime_prepare": prepare,
            "load_strategy": audit_all_strategies(),
            "runtime": runtime_status(model_loaded=model_loaded, real_inference=real_infer),
            "backend_status": backend_status,
            "second_orchestrator": False,
            "second_memory": False,
            "second_cycle": False,
            "a10_1_contracts": True,
            "a10_2_runtime": True,
            "a10_3_artifacts": True,
            "a10_4_load": True,
        }

    def strategy_audit(self) -> dict[str, Any]:
        return audit_all_strategies()

    def prepare_runtime(self) -> dict[str, Any]:
        """Create model root + report dependency/import readiness. No weight download."""
        root = ensure_model_root()
        imports = try_import_runtime()
        prepare = runtime_prepare_decision()
        return {
            "status": "PREPARED" if prepare.get("runtime_prepare_allowed") else "INCOMPLETE",
            "model_root": str(root),
            "imports": imports,
            "prepare": prepare,
            "runtime": runtime_status(),
            "olmo_connected": False,
            "weights_downloaded": False,
            "real_inference": False,
            "azure_used": False,
            "simulated": False,
        }

    def probe_tokenizer(self) -> dict[str, Any]:
        if hasattr(self.backend, "ensure_tokenizer"):
            return self.backend.ensure_tokenizer()
        return {"status": "FAILED", "reason": "backend_has_no_tokenizer_api", "tokenizer_loaded": False}

    def probe_model_load(self) -> dict[str, Any]:
        if hasattr(self.backend, "try_load_model"):
            return self.backend.try_load_model()
        return {"status": "FAILED", "reason": "backend_has_no_load_api", "model_loaded": False}

    def release_resources(self) -> dict[str, Any]:
        if hasattr(self.backend, "unload"):
            return self.backend.unload()
        return {"unloaded": False, "reason": "backend_has_no_unload"}

    def artifacts_status(self) -> dict[str, Any]:
        if _artifacts is None:
            return {"status": "FAILED", "reason": "artifacts_module_unavailable"}
        _artifacts.sync_env_local_path()
        return {
            "official": _artifacts.official_ref(),
            "verify": _artifacts.verify_local_artifacts(),
            "olmo_connected": False,
        }

    def download_tokenizer_artifacts(self, *, allow: bool = False) -> dict[str, Any]:
        if _artifacts is None:
            return {"status": "FAILED", "reason": "artifacts_module_unavailable"}
        _artifacts.sync_env_local_path()
        return _artifacts.download_tokenizer(allow=allow)

    def download_weight_artifacts(self, *, allow: bool = False) -> dict[str, Any]:
        if _artifacts is None:
            return {"status": "FAILED", "reason": "artifacts_module_unavailable"}
        _artifacts.sync_env_local_path()
        return _artifacts.download_weights(allow=allow)

    def test_tokenizer(self) -> dict[str, Any]:
        if _artifacts is None:
            return {"status": "FAILED", "reason": "artifacts_module_unavailable"}
        _artifacts.sync_env_local_path()
        return _artifacts.test_tokenizer_roundtrip()

    def build_context(
        self,
        user_id: str,
        utterance: str,
        *,
        history: list[str] | None = None,
        authorized_memory: list[str] | None = None,
        private_memories: list[str] | None = None,
        include_private: bool = False,
        engine_results: list[Any] | None = None,
        external_data: list[Any] | None = None,
    ) -> dict[str, Any]:
        intent = classify_intent(utterance, history=history)
        plan = build_execution_plan(utterance, history=history)
        compact = os.environ.get("OMNI_OLMO_COMPACT_CONTEXT", "1").strip().lower() in {
            "1",
            "true",
            "yes",
        }
        return build_controlled_context(
            user_id=user_id,
            user_request=utterance,
            conversation=history,
            authorized_memory=authorized_memory,
            private_memory=private_memories,
            include_private=include_private,
            engine_results=engine_results,
            external_data=external_data,
            intent=intent,
            plan=plan,
            agent_digest=discoverable_for_olmo(include_non_run_agent=not compact),
            compact=compact,
        )

    def stage_tool_proposals(
        self,
        raw_tools: Any,
        *,
        grants: list[str] | None = None,
        confirm: bool = False,
    ) -> list[dict[str, Any]]:
        """Parse + authorize staging only. Never executes tools."""
        return [item.as_dict() for item in parse_many(raw_tools, grants=grants, confirm=confirm)]

    def generate(
        self,
        user_id: str,
        utterance: str,
        *,
        history: list[str] | None = None,
        private_memories: list[str] | None = None,
        include_private: bool = False,
        authorized_memory: list[str] | None = None,
        engine_results: list[Any] | None = None,
        external_data: list[Any] | None = None,
        tools: list[dict[str, Any]] | None = None,
        max_new_tokens: int = 128,
        grants: list[str] | None = None,
        confirm: bool = False,
    ) -> dict[str, Any]:
        decision = authorize(utterance, set(grants or []), confirm=confirm)
        if not decision["allowed"] and decision["reason"] == "prompt_injection_blocked":
            reply = FoundationReply(
                status="BLOCKED",
                reason="prompt_injection_blocked",
                model_id=TARGET_MODEL_ID,
                backend=getattr(self.backend, "name", ""),
            )
            audit_log.record("olmo_blocked", detail={"reason": reply.reason, "user_id": user_id})
            return reply.as_dict()

        context = self.build_context(
            user_id,
            utterance,
            history=history,
            authorized_memory=authorized_memory,
            private_memories=private_memories,
            include_private=include_private,
            engine_results=engine_results,
            external_data=external_data,
        )
        if context.get("status") == "BLOCKED":
            reply = FoundationReply(
                status="BLOCKED",
                reason=str(context.get("reason") or "private_memory_not_sent_to_foundation_model"),
                model_id=TARGET_MODEL_ID,
                backend=getattr(self.backend, "name", ""),
                private_memory_sent=False,
            )
            return reply.as_dict()

        messages = context_to_messages(context)
        raw = self.backend.generate(messages, max_new_tokens=max_new_tokens, tools=tools)
        if isinstance(raw, FoundationReply):
            body = raw.as_dict()
        else:
            body = FoundationReply(status="FAILED", reason="invalid_backend_payload").as_dict()

        # A10.6: extract tool proposals from model text (backend may not structure them).
        extracted = extract_tool_proposals_from_text(str(body.get("text") or ""))
        merged_tools = list(body.get("tool_requests") or []) + extracted
        body["tool_requests_extracted_from_text"] = extracted
        body["tool_requests_emitted_by_model"] = bool(extracted) and bool(body.get("models_called"))
        staged = self.stage_tool_proposals(merged_tools, grants=grants, confirm=confirm)
        body["tool_proposals"] = staged
        body["tool_requests"] = [
            item.as_dict() if hasattr(item, "as_dict") else item
            for item in parse_tool_requests(
                [s["proposal"] for s in staged if s.get("parsed") and s.get("proposal")]
            )
        ]
        body["intent_analysis"] = context.get("intent_analysis") or {}
        body["proposed_plan"] = context.get("proposed_plan") or {}
        body["controlled_context"] = {
            "status": context.get("status"),
            "privacy": context.get("privacy"),
            "tool_catalog_size": len(context.get("tool_catalog") or []),
            "agent_digest_size": len(context.get("agent_digest") or []),
            "external_untrusted": True,
            "engine_results_untrusted": True,
        }
        body["authorization"] = {
            "allowed_for_execution": False,
            "decision_reason": decision.get("reason") or "",
            "level": decision.get("level"),
        }
        # Connection criteria for A10.4: real OK generation through this adapter,
        # with A9/A10.1 controls still enforced. Cycle integration remains false until A10.5+.
        if body.get("status") == "OK" and body.get("models_called"):
            self._local_inference_validated = True
            self._olmo_connected = True
        body["olmo_connected"] = bool(self._olmo_connected)
        body["local_inference_validated"] = bool(self._local_inference_validated)
        # cycle_integration_validated is set by collaboration.assist after run_sync tool loop.
        body["cycle_integration_validated"] = bool(body.get("cycle_integration_validated", False))
        body["models_called"] = bool(body.get("models_called"))
        body["azure_used"] = False
        body["executed_external"] = False
        audit_log.record(
            "olmo_generate",
            detail={"status": body["status"], "backend": body.get("backend"), "user_id": user_id},
        )
        return body


_ADAPTER: OlmoAdapter | None = None


def get_adapter() -> OlmoAdapter:
    global _ADAPTER
    if _ADAPTER is None:
        _ADAPTER = OlmoAdapter()
    return _ADAPTER


def reset_adapter() -> None:
    global _ADAPTER
    _ADAPTER = None
