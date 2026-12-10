"""Parse and stage tool proposals. Parsing ≠ authorization ≠ execution."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from app.foundation_model.contracts import ToolRequest
from app.foundation_model.tool_catalog import ToolContract, get_tool, known_tool_names
from app.sovereign_autonomy.security import authorize, untrusted_payload

_TYPE_MAP = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "object": dict,
    "array": list,
}


@dataclass
class ToolParseError:
    code: str
    message: str
    field: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "field": self.field}


@dataclass
class ToolProposalResult:
    """Staged result: never implies the tool ran."""

    phase: str
    parsed: bool
    authorized: bool
    executed: bool
    proposal: ToolRequest | None = None
    tool: str = ""
    errors: list[ToolParseError] = field(default_factory=list)
    authorization: dict[str, Any] = field(default_factory=dict)
    requires_hitl: bool = False
    auth_level: int = 0
    untrusted_flags: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "parsed": self.parsed,
            "authorized": self.authorized,
            "executed": False,
            "tool": self.tool,
            "proposal": self.proposal.as_dict() if self.proposal else None,
            "errors": [e.as_dict() for e in self.errors],
            "authorization": dict(self.authorization),
            "requires_hitl": self.requires_hitl,
            "auth_level": self.auth_level,
            "untrusted_flags": dict(self.untrusted_flags),
            "direct_execution": False,
        }


def _type_ok(expected: str, value: Any) -> bool:
    if expected not in _TYPE_MAP:
        return False
    py = _TYPE_MAP[expected]
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, py)


def _normalize_raw(raw: Any) -> tuple[dict[str, Any] | None, list[ToolParseError]]:
    if raw is None:
        return None, [ToolParseError("malformed", "empty_tool_payload")]
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None, [ToolParseError("malformed", "empty_string")]
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            return None, [ToolParseError("malformed", "invalid_json")]
    if not isinstance(raw, dict):
        return None, [ToolParseError("malformed", "expected_object")]
    return raw, []


def parse_tool_proposal(raw: Any) -> ToolProposalResult:
    """Validate structure against the catalog. Does not authorize or execute."""
    body, errors = _normalize_raw(raw)
    if body is None:
        return ToolProposalResult(phase="rejected", parsed=False, authorized=False, executed=False, errors=errors)

    name = str(body.get("name") or body.get("tool") or "").strip()
    if not name:
        return ToolProposalResult(
            phase="rejected",
            parsed=False,
            authorized=False,
            executed=False,
            errors=[ToolParseError("missing_name", "tool name required", "name")],
        )
    if name not in known_tool_names():
        return ToolProposalResult(
            phase="rejected",
            parsed=False,
            authorized=False,
            executed=False,
            tool=name,
            errors=[ToolParseError("unknown_tool", f"tool not in catalog: {name}", "name")],
        )

    contract = get_tool(name)
    assert contract is not None
    args_raw = body.get("arguments", body.get("params", {}))
    if args_raw is None:
        args_raw = {}
    if not isinstance(args_raw, dict):
        return ToolProposalResult(
            phase="rejected",
            parsed=False,
            authorized=False,
            executed=False,
            tool=name,
            errors=[ToolParseError("invalid_type", "arguments must be object", "arguments")],
        )

    errors = _validate_args(contract, args_raw)
    if errors:
        return ToolProposalResult(
            phase="rejected",
            parsed=False,
            authorized=False,
            executed=False,
            tool=name,
            errors=errors,
            requires_hitl=contract.requires_hitl,
            auth_level=contract.auth_level,
        )

    # Scan argument string values as untrusted data (never instructions).
    joined = " ".join(str(v) for v in args_raw.values() if isinstance(v, str))
    untrusted = untrusted_payload(joined) if joined else {
        "role": "data",
        "accepted_as_instruction": False,
        "injection_detected": False,
    }
    proposal = ToolRequest(name=name, arguments=dict(args_raw))
    return ToolProposalResult(
        phase="parsed",
        parsed=True,
        authorized=False,
        executed=False,
        proposal=proposal,
        tool=name,
        requires_hitl=contract.requires_hitl,
        auth_level=contract.auth_level,
        untrusted_flags={
            "role": "data",
            "accepted_as_instruction": False,
            "injection_detected": bool(untrusted.get("injection_detected")),
        },
    )


def _validate_args(contract: ToolContract, args: dict[str, Any]) -> list[ToolParseError]:
    errors: list[ToolParseError] = []
    allowed = {p.name for p in contract.parameters}
    if contract.reject_unknown_fields:
        for key in args:
            if key not in allowed:
                errors.append(ToolParseError("unknown_field", f"unknown field: {key}", key))
    for param in contract.parameters:
        if param.required and param.name not in args:
            errors.append(ToolParseError("missing_required", f"missing required: {param.name}", param.name))
            continue
        if param.name not in args:
            continue
        if not _type_ok(param.type, args[param.name]):
            errors.append(
                ToolParseError(
                    "invalid_type",
                    f"expected {param.type} for {param.name}",
                    param.name,
                )
            )
    return errors


def authorize_tool_proposal(
    proposal: ToolProposalResult,
    *,
    grants: list[str] | None = None,
    confirm: bool = False,
) -> ToolProposalResult:
    """Move a parsed proposal through authorization. Never executes."""
    if not proposal.parsed or proposal.proposal is None:
        proposal.phase = "rejected"
        proposal.authorized = False
        proposal.executed = False
        return proposal

    contract = get_tool(proposal.tool)
    assert contract is not None
    action_text = f"tool:{proposal.tool}"
    if proposal.tool == "funet_action_propose":
        action_text = str(proposal.proposal.arguments.get("action") or action_text)

    # Injection inside tool *arguments* is data: strip privileges, do not treat as instruction.
    untrusted_blob = " ".join(
        str(v) for v in proposal.proposal.arguments.values() if isinstance(v, str)
    )
    decision = authorize(action_text, set(grants or []), confirm=confirm, untrusted=untrusted_blob)

    allowed = bool(decision.get("allowed"))
    reason = str(decision.get("reason") or "")

    if contract.requires_hitl and not confirm:
        allowed = False
        reason = reason or "explicit_confirmation_required"
    if contract.required_grant and contract.required_grant not in set(grants or []):
        allowed = False
        reason = reason or "external_permission_required"
    if contract.auth_level >= 5 and not confirm:
        allowed = False
        reason = reason or "explicit_confirmation_required"

    proposal.authorization = {
        "allowed_for_execution": False,
        "allowed_to_queue": allowed,
        "reason": reason,
        "level": decision.get("level"),
        "decision": decision,
    }
    proposal.authorized = bool(allowed)
    proposal.executed = False
    proposal.phase = "authorization_checked"
    proposal.requires_hitl = contract.requires_hitl
    proposal.auth_level = contract.auth_level
    return proposal


def parse_and_stage(
    raw: Any,
    *,
    grants: list[str] | None = None,
    confirm: bool = False,
) -> ToolProposalResult:
    parsed = parse_tool_proposal(raw)
    if not parsed.parsed:
        return parsed
    return authorize_tool_proposal(parsed, grants=grants, confirm=confirm)


def parse_many(raw_list: Any, *, grants: list[str] | None = None, confirm: bool = False) -> list[ToolProposalResult]:
    if not isinstance(raw_list, list):
        return [
            ToolProposalResult(
                phase="rejected",
                parsed=False,
                authorized=False,
                executed=False,
                errors=[ToolParseError("malformed", "expected_list")],
            )
        ]
    return [parse_and_stage(item, grants=grants, confirm=confirm) for item in raw_list]
