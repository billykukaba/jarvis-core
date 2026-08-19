"""Live probe — AI Representative Étape 12."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8009")
UID = "etape12_live_probe"

BODY = {
    "userId": UID,
    "action": "propose",
    "permissionKey": "draft_reply",
    "title": "Préparer une réponse",
    "description": "Probe live Étape 12",
    "surface": "me",
    "autoExecute": False,
    "userConfirmed": False,
    "context": {},
}


def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return exc.code, payload
    except urllib.error.URLError as exc:
        return 0, {"error": str(exc)}


def main() -> int:
    code, health = _req("GET", "/health")
    if code != 200:
        print(f"FAIL health {code} — start uvicorn on {BASE}")
        return 1
    print(f"OK health {health}")

    # Grant draft_reply first
    code, grant = _req(
        "POST",
        "/v1/jarvis/representative/permissions/grant",
        {
            "userId": UID,
            "permissionKey": "draft_reply",
            "level": "propose",
            "granted": True,
            "consentStore": True,
        },
    )
    grant_ok = code == 200 and grant.get("success") is True
    print(f"{'OK' if grant_ok else 'FAIL'} grant lat={grant.get('latencyMs')}ms")

    paths = [
        "/v1/jarvis/representative/permissions",
        "/v1/jarvis/representative/propose",
        "/v1/jarvis/representative/delegate",
        "/v1/jarvis/representative/run",
        "/v1/jarvis/representative/explain",
        "/v1/jarvis/representative/assist",
        "/v1/jarvis/representative/interrupt",
    ]
    ok = int(grant_ok)
    for path in paths:
        body = dict(BODY)
        if path.endswith("/delegate"):
            body["permissionKey"] = "schedule_reminder"
            body["action"] = "delegate"
            _req(
                "POST",
                "/v1/jarvis/representative/permissions/grant",
                {
                    "userId": UID,
                    "permissionKey": "schedule_reminder",
                    "level": "assist",
                    "granted": True,
                    "consentStore": True,
                },
            )
        if path.endswith("/run"):
            body["permissionKey"] = "open_home"
            body["action"] = "run"
            body["userConfirmed"] = True
        if path.endswith("/interrupt"):
            body["action"] = "interrupt"
        if path.endswith("/assist"):
            body["action"] = "propose"
        code, data = _req("POST", path, body)
        passed = (
            code == 200
            and data.get("success") is True
            and data.get("autoApplied") is False
            and bool(data.get("message"))
        )
        ok += int(passed)
        print(
            f"{'OK' if passed else 'FAIL'} {path} lat={data.get('latencyMs')}ms "
            f"confirm={data.get('requiresConfirmation')}"
        )

    # Revoke publish then propose must warn
    _req(
        "POST",
        "/v1/jarvis/representative/permissions/revoke",
        {
            "userId": UID,
            "permissionKey": "publish_post",
            "level": "deny",
            "granted": False,
            "consentStore": True,
        },
    )
    code, denied = _req(
        "POST",
        "/v1/jarvis/representative/propose",
        {**BODY, "permissionKey": "publish_post", "title": "Publier"},
    )
    deny_ok = (
        code == 200
        and denied.get("autoApplied") is False
        and "permission_denied" in str(denied.get("warnings") or [])
    )
    print(f"{'OK' if deny_ok else 'FAIL'} no_action_without_permission")
    ok += int(deny_ok)

    total = 1 + len(paths) + 1
    print(f"PASS endpoints {ok}/{total}")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
