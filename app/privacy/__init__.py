"""A9 privacy guards on top of existing OMNI security controls."""

from app.privacy.access import check_access, role_grants
from app.privacy.backup import export_user_backup, restore_user_backup
from app.privacy.crypto_box import open_text, seal_status, seal_text
from app.privacy.guards import (
    accept_multimodal,
    isolation_report,
    shared_context_view,
    verify_no_cross_user_leak,
)
from app.privacy.policy import security_snapshot
from app.privacy.share_gate import collective_learning, exchange_between_instances

__all__ = [
    "accept_multimodal",
    "check_access",
    "collective_learning",
    "exchange_between_instances",
    "export_user_backup",
    "isolation_report",
    "open_text",
    "restore_user_backup",
    "role_grants",
    "seal_status",
    "seal_text",
    "shared_context_view",
    "security_snapshot",
    "verify_no_cross_user_leak",
]
