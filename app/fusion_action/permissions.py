"""Fusion permission matrix — adapts FusionSafetyPermissionAgent.

NOT a new PermissionEngine. Role × action matrix for Host / Co-host /
Participant / Audience, with room/session/resource checks.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from app.fusion_action.agents import FusionSafetyPermissionAgent
from app.fusion_action.schemas import FusionActionResultModel, FusionSessionSnapshot


class FusionRole(str, Enum):
    HOST = "host"
    CO_HOST = "co_host"
    PARTICIPANT = "participant"
    AUDIENCE = "audience"


# Canonical capability matrix (documentation + runtime checks)
PERMISSION_MATRIX: dict[str, set[str]] = {
    FusionRole.HOST.value: {
        "manageFusion",
        "createRoom",
        "closeRoom",
        "renameRoom",
        "moveParticipant",
        "muteParticipant",
        "removeParticipant",
        "addToStage",
        "removeFromStage",
        "startActivity",
        "createPoll",
        "createQuiz",
        "startWatch",
        "startListen",
        "stopActivity",
        "shareScreen",
        "shareContent",
        "setCaptions",
        "setTranslation",
        "requestSummary",
        "exportRecap",
        "deleteRecap",
        "rememberPersistent",
        "deleteMemory",
        "managePermissions",
        "deleteFusion",
        "createTask",
        "addNote",
    },
    FusionRole.CO_HOST.value: {
        "createRoom",
        "closeRoom",
        "renameRoom",
        "moveParticipant",
        "muteParticipant",
        "addToStage",
        "removeFromStage",
        "startActivity",
        "createPoll",
        "createQuiz",
        "startWatch",
        "startListen",
        "stopActivity",
        "shareScreen",
        "shareContent",
        "setCaptions",
        "setTranslation",
        "requestSummary",
        "exportRecap",
        "createTask",
        "addNote",
    },
    FusionRole.PARTICIPANT.value: {
        "shareScreen",
        "shareContent",
        "setCaptions",
        "setTranslation",
        "requestSummary",
        "createTask",
        "addNote",
        "joinRoom",
        "leaveBreakout",
    },
    FusionRole.AUDIENCE.value: {
        "requestSummary",  # limited / filtered recap only
    },
}

SENSITIVE_ACTIONS = {
    "closeRoom",
    "removeParticipant",
    "deleteFusion",
    "deleteRecap",
    "deleteMemory",
    "rememberPersistent",
    "exportRecap",
    "managePermissions",
    "moveParticipant",
}


def normalize_role(role: str | None) -> str:
    r = (role or "participant").lower().replace("-", "_")
    if r in {"cohost", "co_host"}:
        return FusionRole.CO_HOST.value
    if r == "host":
        return FusionRole.HOST.value
    if r == "audience":
        return FusionRole.AUDIENCE.value
    return FusionRole.PARTICIPANT.value


@dataclass
class PermissionCheckResult:
    allowed: bool
    reason: str = ""
    needs_confirmation: bool = False
    code: str | None = None


class FusionPermissionGate:
    """Combines matrix + existing SafetyPermissionAgent."""

    def __init__(self, safety: FusionSafetyPermissionAgent | None = None) -> None:
        self.safety = safety or FusionSafetyPermissionAgent()

    def role_allows(self, role: str, action: str) -> bool:
        role_n = normalize_role(role)
        # Map ops aliases
        capability = action
        allowed = PERMISSION_MATRIX.get(role_n, set())
        if capability in allowed:
            return True
        # Safety agent uses ops names — fall through
        return capability in allowed

    def check(
        self,
        action: str,
        context: FusionSessionSnapshot | None,
        *,
        resource_owner_id: str | None = None,
        requester_id: str | None = None,
    ) -> PermissionCheckResult:
        role = normalize_role(context.local_role if context else "participant")

        # Audience hard limits
        if role == FusionRole.AUDIENCE.value and action not in PERMISSION_MATRIX[
            FusionRole.AUDIENCE.value
        ]:
            return PermissionCheckResult(
                allowed=False,
                reason=f"Le rôle Audience ne peut pas exécuter « {action} ».",
                code="audience_denied",
            )

        # Matrix first for explicit Host-only capabilities
        if action in {"deleteFusion", "managePermissions", "deleteRecap", "deleteMemory"}:
            if role != FusionRole.HOST.value:
                return PermissionCheckResult(
                    allowed=False,
                    reason="Seul le Host peut effectuer cette action sensible.",
                    code="host_only",
                )

        if action == "exportRecap" and role == FusionRole.AUDIENCE.value:
            return PermissionCheckResult(
                allowed=False,
                reason="L'Audience ne peut pas exporter le Recap.",
                code="export_denied",
            )

        if action == "rememberPersistent" and role not in {
            FusionRole.HOST.value,
            FusionRole.CO_HOST.value,
            FusionRole.PARTICIPANT.value,
        }:
            return PermissionCheckResult(
                allowed=False,
                reason="Mémorisation durable non autorisée pour ce rôle.",
                code="memory_denied",
            )

        # Cross-user private resource
        if (
            resource_owner_id
            and requester_id
            and resource_owner_id != requester_id
            and action in {"deleteMemory", "recallPrivate", "exportPrivate"}
        ):
            return PermissionCheckResult(
                allowed=False,
                reason="Accès refusé aux données privées d'un autre utilisateur.",
                code="private_denied",
            )

        denied = self.safety.check(action, context)
        if denied is not None:
            return PermissionCheckResult(
                allowed=False,
                reason=denied.message,
                code=denied.code or "permission",
                needs_confirmation=False,
            )

        needs_confirm = action in SENSITIVE_ACTIONS and action in {
            "closeRoom",
            "removeParticipant",
            "deleteFusion",
            "deleteRecap",
            "deleteMemory",
        }
        return PermissionCheckResult(
            allowed=True,
            needs_confirmation=needs_confirm,
            reason="OK",
        )

    def to_action_result(
        self, action: str, check: PermissionCheckResult
    ) -> FusionActionResultModel | None:
        if check.allowed:
            return None
        return FusionActionResultModel(
            success=False,
            action=action,
            message=check.reason,
            permission_denied=True,
            reason=check.reason,
            code=check.code,
            status="DENIED",
        )

    def matrix_snapshot(self) -> dict[str, list[str]]:
        return {k: sorted(v) for k, v in PERMISSION_MATRIX.items()}
