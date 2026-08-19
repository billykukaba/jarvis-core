"""Live probe — Situational Reasoning Étape 40."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape40_live_probe"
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

    now = time.time()
    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/situational-reasoning/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondWorldModel") is True,
        ),
        (
            "POST",
            "/v1/jarvis/situational-reasoning/synthesize",
            {
                "userId": UID,
                "funetState": {
                    "screen": "fusion",
                    "fusion": {
                        "id": f"fus_{RUN}",
                        "active": True,
                        "participants": ["a", "b"],
                        "ts": now,
                    },
                },
            },
            lambda d: (d.get("payload") or {}).get("situation", {}).get("funetPage")
            == "fusion",
        ),
        (
            "POST",
            "/v1/jarvis/situational-reasoning/resolve",
            {
                "userId": UID,
                "text": "Publie-le.",
                "funetState": {
                    "posts": [
                        {"id": "p1", "title": "A", "ts": now},
                        {"id": "p2", "title": "B", "ts": now},
                    ]
                },
            },
            lambda d: (d.get("payload") or {}).get("askClarification") is True,
        ),
        (
            "POST",
            "/v1/jarvis/situational-reasoning/resolve",
            {
                "userId": UID,
                "text": "Le dernier Live",
                "candidates": [
                    {"id": "old", "type": "LIVE", "label": "Old", "ts": now - 1000},
                    {"id": "new", "type": "LIVE", "label": "New", "ts": now},
                ],
            },
            lambda d: ((d.get("payload") or {}).get("selected") or {}).get("id") == "new",
        ),
        (
            "POST",
            "/v1/jarvis/situational-reasoning/validate-action",
            {
                "userId": UID,
                "text": "Publie-le",
                "action": "publie",
                "candidates": [
                    {"id": "stale", "type": "POST", "label": "S", "ts": now - 9999}
                ],
            },
            lambda d: d.get("success") is False
            and (d.get("payload") or {}).get("reason") == "stale_data",
        ),
        (
            "POST",
            "/v1/jarvis/situational-reasoning/assist",
            {
                "userId": UID,
                "text": "Qu'est-ce qui se passe actuellement ?",
                "funetState": {"screen": "home"},
            },
            lambda d: (d.get("payload") or {}).get("mode") in {"query", "synthesize"},
        ),
        (
            "POST",
            "/v1/jarvis/world-model/status",
            {"userId": UID},
            lambda d: d.get("success") is not False,
        ),
        (
            "POST",
            "/v1/jarvis/situational/status",
            {"userId": UID},
            lambda d: d.get("success") is not False,
        ),
        (
            "POST",
            "/v1/jarvis/distributed/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondBrain") is True
            or d.get("success") is not False,
        ),
    ]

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
