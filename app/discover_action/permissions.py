"""Discover permission matrix — NOT a new PermissionEngine.

Viewer / member / owner for Discover surface actions.
"""

from __future__ import annotations

from enum import Enum

from app.discover_action.schemas import DiscoverAgentResult, DiscoverSessionSnapshot


class DiscoverRole(str, Enum):
    VIEWER = "viewer"
    MEMBER = "member"
    OWNER = "owner"


# Actions allowed without confirmation for navigation / soft intelligence
DIRECT_ACTIONS = {
    "openTrends",
    "openRanking",
    "openDiscoverSettings",
    "openContent",
    "openPublication",
    "searchDiscover",
    "searchContent",
    "searchAuthor",
    "searchTrend",
    "searchCategory",
    "inspectTrend",
    "analyzeTrend",
    "inspectContent",
    "requestContentInsight",
    "askAboutContent",
    "askFollowUpAboutContent",
    "discussContent",
    "requestRecommendations",
    "explainRecommendation",
    "openCategory",
    "applyCategory",
    "removeCategory",
    "changeDiscoverFilter",
    "getDiscoverPreferences",
    "showMoreLikeThis",
    "showLessLikeThis",
    "notInterested",
    "requestSummary",
    "openTrendingContent",
    "openTrendingAuthor",
    "inspectRankedEntity",
    "changeRankingCategory",
    "changeRankingPeriod",
}

# Prefer confirmation before durable side-effects
CONFIRM_ACTIONS = {
    "updateDiscoverPreference",
    "resetDiscoverPreference",
    "adjustRecommendationPreference",
    "followTrend",
    "rememberPersistent",
    "reportContent",
    "scheduleAutomation",
}

PERMISSION_MATRIX: dict[str, set[str]] = {
    DiscoverRole.OWNER.value: DIRECT_ACTIONS | CONFIRM_ACTIONS,
    DiscoverRole.MEMBER.value: DIRECT_ACTIONS | CONFIRM_ACTIONS,
    DiscoverRole.VIEWER.value: DIRECT_ACTIONS
    - {
        "updateDiscoverPreference",
        "resetDiscoverPreference",
        "adjustRecommendationPreference",
        "showMoreLikeThis",
        "showLessLikeThis",
        "notInterested",
        "followTrend",
        "rememberPersistent",
        "reportContent",
        "scheduleAutomation",
    },
}


class DiscoverPermissionGate:
    """Role × action gate for Discover Action Layer."""

    def role_from_context(self, snap: DiscoverSessionSnapshot | None) -> str:
        if not snap:
            return DiscoverRole.MEMBER.value
        meta = snap.metadata or {}
        role = str(meta.get("role") or DiscoverRole.MEMBER.value).lower()
        if role not in PERMISSION_MATRIX:
            return DiscoverRole.MEMBER.value
        return role

    def allow(self, action: str, snap: DiscoverSessionSnapshot | None) -> bool:
        role = self.role_from_context(snap)
        return action in PERMISSION_MATRIX.get(role, set())

    def check(
        self, action: str, snap: DiscoverSessionSnapshot | None
    ) -> DiscoverAgentResult | None:
        if self.allow(action, snap):
            return None
        return DiscoverAgentResult(
            success=False,
            action=action,
            message=f"Permission refusée pour l'action « {action} ».",
            agent="discover_permission",
            permission_denied=True,
            status="DENIED",
            code="permission_denied",
            events=["PermissionDenied"],
        )

    def requires_confirmation(self, action: str) -> bool:
        return action in CONFIRM_ACTIONS
