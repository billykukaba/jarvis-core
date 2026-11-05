"""Chat permission matrix — NOT a new PermissionEngine.

Role × action for owner / admin / member. Adapts ChatPrivacySafetyAgent.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from app.chat_action.schemas import ChatAgentResult, ChatSessionSnapshot


class ChatRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


PERMISSION_MATRIX: dict[str, set[str]] = {
    ChatRole.OWNER.value: {
        "sendMessage",
        "replyMessage",
        "editMessage",
        "deleteMessage",
        "forwardMessage",
        "pinMessage",
        "reactMessage",
        "searchChat",
        "openConversation",
        "createGroup",
        "addMember",
        "removeMember",
        "renameGroup",
        "sendMedia",
        "openStatus",
        "replyStatus",
        "createStatus",
        "manageInvitation",
        "startCall",
        "startVideoCall",
        "endCall",
        "requestSummary",
        "rememberPersistent",
        "blockContact",
        "reportContent",
        "queryNotifications",
        "muteConversation",
        "unmuteConversation",
        "archiveConversation",
        "markStatusRead",
        "prepareMedia",
        "acceptInvitation",
        "declineInvitation",
    },
    ChatRole.ADMIN.value: {
        "sendMessage",
        "replyMessage",
        "editMessage",
        "deleteMessage",
        "forwardMessage",
        "pinMessage",
        "reactMessage",
        "searchChat",
        "openConversation",
        "addMember",
        "removeMember",
        "renameGroup",
        "sendMedia",
        "openStatus",
        "replyStatus",
        "createStatus",
        "manageInvitation",
        "startCall",
        "startVideoCall",
        "endCall",
        "requestSummary",
        "queryNotifications",
        "reportContent",
        "muteConversation",
        "unmuteConversation",
        "archiveConversation",
        "markStatusRead",
        "prepareMedia",
        "acceptInvitation",
        "declineInvitation",
        "createGroup",
    },
    ChatRole.MEMBER.value: {
        "sendMessage",
        "replyMessage",
        "editMessage",
        "deleteMessage",
        "forwardMessage",
        "reactMessage",
        "pinMessage",
        "searchChat",
        "openConversation",
        "createGroup",
        "addMember",
        "sendMedia",
        "prepareMedia",
        "openStatus",
        "replyStatus",
        "createStatus",
        "manageInvitation",
        "acceptInvitation",
        "declineInvitation",
        "startCall",
        "startVideoCall",
        "endCall",
        "requestSummary",
        "rememberPersistent",
        "queryNotifications",
        "reportContent",
        "muteConversation",
        "unmuteConversation",
        "archiveConversation",
        "markStatusRead",
    },
}


class ChatPermissionGate:
    """Thin gate over role × action matrix."""

    def __init__(self, safety: Any | None = None) -> None:
        self._safety = safety

    def normalize_role(self, role: str | None) -> str:
        r = (role or "member").lower().replace("-", "_").replace(" ", "_")
        if r in {"host", "co_host", "cohost"}:
            return ChatRole.OWNER.value
        if r in {"admin", "moderator"}:
            return ChatRole.ADMIN.value
        if r in {"owner"}:
            return ChatRole.OWNER.value
        return ChatRole.MEMBER.value

    def allow(self, action: str, context: ChatSessionSnapshot | None) -> bool:
        role = self.normalize_role(context.local_role if context else "member")
        allowed = PERMISSION_MATRIX.get(role, PERMISSION_MATRIX[ChatRole.MEMBER.value])
        return action in allowed

    def check(
        self, action: str, context: ChatSessionSnapshot | None
    ) -> ChatAgentResult | None:
        if self.allow(action, context):
            return None
        role = self.normalize_role(context.local_role if context else "member")
        return ChatAgentResult(
            success=False,
            action=action,
            message=f"Permission refusée pour le rôle {role}.",
            permission_denied=True,
            reason=f"Rôle {role} insuffisant pour {action}.",
            agent="chat_privacy_safety",
            code="permission",
            status="DENIED",
        )
