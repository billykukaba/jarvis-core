"""Live probe — Distributed Intelligence Étape 39."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape39_live_probe"
RUN = str(int(time.time()))


def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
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

    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/distributed/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondBrain") is True
            and (d.get("payload") or {}).get("jarvisIdentity") == "ONE",
        ),
        (
            "POST",
            "/v1/jarvis/distributed/continuity",
            {
                "userId": UID,
                "text": f"Prepare Live {RUN}",
                "funetState": {"screen": "home"},
            },
            lambda d: bool((d.get("payload") or {}).get("sessionId")),
        ),
        (
            "POST",
            "/v1/jarvis/distributed/task/create",
            {
                "userId": UID,
                "text": f"Creator task {RUN}",
                "agent": "creator",
                "operationId": f"op_{RUN}",
            },
            lambda d: (d.get("payload") or {}).get("task", {}).get("state") == "RUNNING",
        ),
        (
            "POST",
            "/v1/jarvis/distributed/event",
            {
                "userId": UID,
                "text": "opened live",
                "eventId": f"evt_{RUN}",
                "priority": "HIGH",
            },
            lambda d: (d.get("payload") or {}).get("event", {}).get("eventId")
            == f"evt_{RUN}",
        ),
        (
            "POST",
            "/v1/jarvis/distributed/event",
            {
                "userId": UID,
                "text": "opened live",
                "eventId": f"evt_{RUN}",
            },
            lambda d: (d.get("payload") or {}).get("duplicate") is True,
        ),
        (
            "POST",
            "/v1/jarvis/distributed/route",
            {"userId": UID, "text": "simple", "priority": "NORMAL"},
            lambda d: (d.get("payload") or {}).get("localFirstRouting") is True,
        ),
        (
            "POST",
            "/v1/jarvis/distributed/assist",
            {"userId": UID, "text": f"Prepare ce Live {RUN}", "funetState": {"screen": "chat"}},
            lambda d: (d.get("payload") or {}).get("jarvisIdentity") == "ONE"
            or (d.get("payload") or {}).get("mode") == "assist",
        ),
        (
            "POST",
            "/v1/jarvis/resilience/status",
            {"userId": UID},
            lambda d: d.get("success") is not False,
        ),
        (
            "POST",
            "/v1/jarvis/self-healing/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondHealthMonitor") is True
            or d.get("success") is not False,
        ),
    ]

    # continuity chain + reconnect
    code_c, cont = _req(
        "POST",
        "/v1/jarvis/distributed/continuity",
        {"userId": UID, "text": f"Live chain {RUN}", "funetState": {"screen": "home"}},
    )
    sid = (cont.get("payload") or {}).get("sessionId")
    if code_c == 200 and sid:
        cases.append(
            (
                "POST",
                "/v1/jarvis/distributed/continuity",
                {
                    "userId": UID,
                    "sessionId": sid,
                    "text": "continue in Fusion",
                    "funetState": {"screen": "fusion"},
                },
                lambda d: (d.get("payload") or {}).get("session", {}).get("currentSurface")
                == "fusion",
            )
        )
        cases.append(
            (
                "POST",
                "/v1/jarvis/distributed/reconnect",
                {"userId": UID, "sessionId": sid, "authenticated": True},
                lambda d: (d.get("payload") or {}).get("noDuplicateActionAfterReconnect")
                is True,
            )
        )

    failed = 0
    for method, path, body, check in cases:
        code, data = _req(method, path, body)
        ok = code == 200 and bool(check(data))
        print(f"{'OK' if ok else 'FAIL'} {method} {path} -> {code}")
        if not ok:
            failed += 1
            print(f"  body={json.dumps(data, ensure_ascii=True)[:400]}")

    total = len(cases)
    print(f"RESULT {total - failed}/{total}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
