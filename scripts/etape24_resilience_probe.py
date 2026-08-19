"""Live probe — Resilience Étape 24."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8021")
UID = "etape24_live_probe"


def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"raw": raw}
        return e.code, payload
    except urllib.error.URLError as e:
        return 0, {"error": str(e)}


def main() -> int:
    code, health = _req("GET", "/health")
    if code != 200:
        print(f"FAIL health {code} — start uvicorn on {BASE}")
        return 1
    print(f"OK health {health}")

    ok = 0
    dep = f"probe_cb_{int(time.time())}"

    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/resilience/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("composesSystemHealth") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/resilience/isolate",
            {"userId": UID, "component": "vision", "reason": "probe"},
            lambda d: (d.get("payload") or {}).get("cascadePrevented") is True,
        ),
        (
            "POST",
            "/v1/jarvis/resilience/circuit/record",
            {"userId": UID, "dependency": dep, "success": False},
            lambda d: True,
        ),
        (
            "POST",
            "/v1/jarvis/resilience/circuit/record",
            {"userId": UID, "dependency": dep, "success": False},
            lambda d: True,
        ),
        (
            "POST",
            "/v1/jarvis/resilience/circuit/record",
            {"userId": UID, "dependency": dep, "success": False},
            lambda d: (d.get("payload") or {}).get("state") == "OPEN",
        ),
        (
            "POST",
            "/v1/jarvis/resilience/failover",
            {
                "userId": UID,
                "component": "voice",
                "allowExternal": False,
                "consentExternal": False,
                "preferred": ["voice_azure"],
            },
            lambda d: d.get("success") is False
            and (d.get("payload") or {}).get("refused") is True,
        ),
        (
            "POST",
            "/v1/jarvis/resilience/operation/begin",
            {
                "userId": UID,
                "operation": "CREATE_POST",
                "idempotencyKey": "probe_once",
                "steps": ["a", "b"],
            },
            lambda d: bool((d.get("payload") or {}).get("operation")),
        ),
        (
            "POST",
            "/v1/jarvis/resilience/operation/begin",
            {
                "userId": UID,
                "operation": "CREATE_POST",
                "idempotencyKey": "probe_once",
            },
            lambda d: (d.get("payload") or {}).get("duplicateBlocked") is True,
        ),
        (
            "POST",
            "/v1/jarvis/resilience/voice",
            {
                "userId": UID,
                "primaryAvailable": False,
                "fallbackAvailable": False,
            },
            lambda d: (d.get("payload") or {}).get("channel") == "text_only"
            and (d.get("payload") or {}).get("neverPretendSpoken") is True,
        ),
        (
            "POST",
            "/v1/jarvis/resilience/assist",
            {"userId": UID, "text": "connexion perdue"},
            lambda d: (d.get("payload") or {}).get("neverSilent") is True,
        ),
    ]

    for method, path, body, check in cases:
        status, data = _req(method, path, body)
        passed = status == 200 and bool(check(data))
        label = "OK" if passed else "FAIL"
        snippet = json.dumps(data, ensure_ascii=True)[:220]
        print(f"{label} {method} {path} -> {status} {snippet}")
        if passed:
            ok += 1

    total = len(cases)
    print(f"\n{ok}/{total} OK")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
