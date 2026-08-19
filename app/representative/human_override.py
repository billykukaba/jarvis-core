"""Human Override — interrupt / revoke / resume control."""

from __future__ import annotations

from typing import Any


class HumanOverride:
    def interrupt_all(self, *, runner: Any, user_id: str) -> dict[str, Any]:
        result = runner.interrupt(user_id=user_id, task_id=None)
        result["message"] = "Contrôle humain repris — toutes les actions stoppées."
        result["explain"] = ["Human Override prioritaire."]
        return result

    def revoke_permission(
        self, *, permissions: Any, user_id: str, permission_key: str
    ) -> dict[str, Any]:
        result = permissions.revoke(user_id=user_id, permission_key=permission_key)
        result["explain"] = ["Permission révoquée immédiatement."]
        return result
