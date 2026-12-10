"""Catalog of tools OLMo may *propose*. Execution stays in OMNI + A9."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolParamSpec:
    name: str
    type: str
    required: bool = False
    description: str = ""


@dataclass(frozen=True)
class ToolContract:
    name: str
    description: str
    parameters: tuple[ToolParamSpec, ...] = ()
    reject_unknown_fields: bool = True
    output_format: str = "json_object"
    possible_errors: tuple[str, ...] = ()
    auth_level: int = 0
    requires_hitl: bool = False
    required_grant: str | None = None
    direct_execution_allowed: bool = False

    def catalog_entry(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": [
                {
                    "name": p.name,
                    "type": p.type,
                    "required": p.required,
                    "description": p.description,
                }
                for p in self.parameters
            ],
            "reject_unknown_fields": self.reject_unknown_fields,
            "output_format": self.output_format,
            "possible_errors": list(self.possible_errors),
            "auth_level": self.auth_level,
            "requires_hitl": self.requires_hitl,
            "required_grant": self.required_grant,
            "direct_execution_allowed": False,
            "execution_owner": "omni",
        }


_TOOLS: tuple[ToolContract, ...] = (
    ToolContract(
        name="web_search",
        description="Propose a local web search query. OMNI may run search under ConnectorGate.",
        parameters=(
            ToolParamSpec("query", "string", True, "Search query"),
            ToolParamSpec("max_results", "integer", False, "Max hits (1-10)"),
        ),
        possible_errors=("invalid_query", "search_unavailable", "blocked_by_gate"),
        auth_level=1,
        requires_hitl=False,
    ),
    ToolContract(
        name="ocr",
        description="Propose OCR on an already-captured image reference held by OMNI.",
        parameters=(
            ToolParamSpec("image_ref", "string", True, "OMNI-local image reference id"),
            ToolParamSpec("lang", "string", False, "Language hint e.g. fra"),
        ),
        possible_errors=("image_missing", "ocr_unavailable"),
        auth_level=0,
    ),
    ToolContract(
        name="vision_detect",
        description="Propose face/object detection on an OMNI-local image reference.",
        parameters=(
            ToolParamSpec("image_ref", "string", True, "OMNI-local image reference id"),
            ToolParamSpec("mode", "string", False, "faces|objects|both"),
        ),
        possible_errors=("image_missing", "vision_unavailable"),
        auth_level=0,
    ),
    ToolContract(
        name="memory_recall_public",
        description="Propose recall of non-private memory keys for the current user only.",
        parameters=(
            ToolParamSpec("key", "string", True, "Memory key"),
            ToolParamSpec("limit", "integer", False, "Max items"),
        ),
        possible_errors=("key_missing", "private_memory_blocked"),
        auth_level=0,
    ),
    ToolContract(
        name="funet_action_propose",
        description="Propose a FUNET UI/action intent. Never executes; needs grants/HITL.",
        parameters=(
            ToolParamSpec("action", "string", True, "Natural-language or catalog action id"),
            ToolParamSpec("target", "string", False, "Optional target id"),
            ToolParamSpec("payload", "object", False, "Optional structured payload"),
        ),
        possible_errors=("unknown_action", "permission_denied", "hitl_required"),
        auth_level=3,
        requires_hitl=True,
        required_grant="publish",
    ),
    ToolContract(
        name="document_extract",
        description="Propose text extraction from a local document reference.",
        parameters=(
            ToolParamSpec("doc_ref", "string", True, "OMNI-local document reference"),
            ToolParamSpec("format", "string", False, "pdf|docx|spreadsheet"),
        ),
        possible_errors=("doc_missing", "parser_unavailable"),
        auth_level=1,
    ),
    ToolContract(
        name="list_engines",
        description="Propose discovery of OMNI engines registered in the local registry (read-only).",
        parameters=(
            ToolParamSpec("group", "string", False, "Optional group filter e.g. brain|trust"),
        ),
        possible_errors=("registry_unavailable",),
        auth_level=0,
    ),
    ToolContract(
        name="run_engine",
        description="Propose running one registered OMNI engine by id. OMNI executes under A9.",
        parameters=(
            ToolParamSpec("engine_id", "string", True, "Engine id from the registry"),
            ToolParamSpec("payload", "object", False, "Engine payload (untrusted data)"),
            ToolParamSpec("text", "string", False, "Optional utterance text for the engine"),
        ),
        possible_errors=("unknown_engine", "engine_unavailable", "permission_denied", "timeout"),
        auth_level=1,
    ),
    ToolContract(
        name="list_agents",
        description=(
            "Propose discovery of ALL OMNI agents (orchestrator + HTTP modules + domain pipelines). "
            "Not limited to the orchestrator subset."
        ),
        parameters=(
            ToolParamSpec(
                "scope",
                "string",
                False,
                "all|orchestrator|http_modules|domain|run_agent_capable",
            ),
        ),
        possible_errors=("orchestrator_unavailable",),
        auth_level=0,
    ),
    ToolContract(
        name="run_agent",
        description=(
            "Propose submitting a task to an AgentOrchestrator agent id. "
            "HTTP/domain agents are discoverable but not executed via this tool."
        ),
        parameters=(
            ToolParamSpec("agent_id", "string", True, "Existing orchestrator agent id"),
            ToolParamSpec("objective", "string", True, "Task objective"),
            ToolParamSpec("context", "object", False, "Authorized context only"),
            ToolParamSpec("mission_id", "string", False, "Optional mission id"),
        ),
        possible_errors=("unknown_agent", "permission_denied", "timeout", "blocked"),
        auth_level=1,
    ),
    ToolContract(
        name="multi_agent_collaborate",
        description="Propose a named multi-agent scenario already defined on AgentOrchestrator.",
        parameters=(
            ToolParamSpec("scenario", "string", True, "Scenario name e.g. search_veritas"),
            ToolParamSpec("payload", "object", False, "Scenario payload"),
        ),
        possible_errors=("unknown_scenario", "permission_denied", "timeout"),
        auth_level=1,
    ),
    ToolContract(
        name="propose_plan",
        description="Propose a structured execution plan (intent, steps, agents, engines). Does not execute.",
        parameters=(
            ToolParamSpec("objective", "string", True, "Plan objective"),
            ToolParamSpec("max_steps", "integer", False, "Cap steps (1-12)"),
        ),
        possible_errors=("empty_objective",),
        auth_level=0,
    ),
)


def tool_contracts() -> tuple[ToolContract, ...]:
    return _TOOLS


def get_tool(name: str) -> ToolContract | None:
    key = (name or "").strip()
    for tool in _TOOLS:
        if tool.name == key:
            return tool
    return None


def catalog_for_model() -> list[dict[str, Any]]:
    return [tool.catalog_entry() for tool in _TOOLS]


def known_tool_names() -> frozenset[str]:
    return frozenset(tool.name for tool in _TOOLS)
