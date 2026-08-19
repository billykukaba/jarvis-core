"""Live probe — Mission Execution Étape 30."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape30_live_probe"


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

    mid = None
    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/mission/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondActionEngine") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/mission/create",
            {
                "userId": UID,
                "text": "Organiser une Fusion",
                "steps": [
                    {"id": "t1", "title": "Participants"},
                    {"id": "t2", "title": "Horaire"},
                ],
                "autonomyLevel": 1,
            },
            lambda d: bool(((d.get("payload") or {}).get("mission") or {}).get("missionId")),
        ),
    ]

    # Dynamic flow after create
    status, data = _req(
        "POST",
        "/v1/jarvis/mission/create",
        {
            "userId": UID,
            "text": "Mission probe Fusion",
            "steps": [
                {"id": "t1", "title": "A"},
                {"id": "t2", "title": "B"},
            ],
            "autonomyLevel": 1,
            "operationId": "probe30_op1",
        },
    )
    mid = ((data.get("payload") or {}).get("mission") or {}).get("missionId")
    print(f"{'OK' if status == 200 and mid else 'FAIL'} create -> {status} mid={mid}")

    flow = [
        (
            "POST",
            "/v1/jarvis/mission/approve",
            {"userId": UID, "missionId": mid, "approved": True},
            lambda d: ((d.get("payload") or {}).get("mission") or {}).get("status")
            == "ready",
        ),
        (
            "POST",
            "/v1/jarvis/mission/start",
            {"userId": UID, "missionId": mid, "approved": True},
            lambda d: ((d.get("payload") or {}).get("mission") or {}).get("status")
            == "running"
            and (d.get("payload") or {}).get("neverAutoExecute") is True,
        ),
        (
            "POST",
            "/v1/jarvis/mission/progress",
            {"userId": UID, "missionId": mid},
            lambda d: (d.get("payload") or {}).get("mode") == "progress",
        ),
        (
            "POST",
            "/v1/jarvis/mission/pause",
            {"userId": UID, "missionId": mid},
            lambda d: ((d.get("payload") or {}).get("mission") or {}).get("status")
            == "paused",
        ),
        (
            "POST",
            "/v1/jarvis/mission/resume",
            {"userId": UID, "missionId": mid},
            lambda d: ((d.get("payload") or {}).get("mission") or {}).get("status")
            == "running",
        ),
        (
            "POST",
            "/v1/jarvis/deep-reasoning/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondGoalEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/world-model/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondMemory") is True,
        ),
    ]

    ok = 1 if status == 200 and mid else 0
    total = 1
    for method, path, body, check in cases[:1]:
        st, dt = _req(method, path, body)
        passed = st == 200 and bool(check(dt))
        print(f"{'OK' if passed else 'FAIL'} {method} {path} -> {st}")
        ok += int(passed)
        total += 1

    for method, path, body, check in flow:
        st, dt = _req(method, path, body)
        passed = st == 200 and bool(check(dt))
        snippet = json.dumps(dt, ensure_ascii=True)[:180]
        print(f"{'OK' if passed else 'FAIL'} {method} {path} -> {st} {snippet}")
        ok += int(passed)
        total += 1

    print(f"\n{ok}/{total} OK")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
