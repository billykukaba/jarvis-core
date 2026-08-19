"""Live probe — Situational Awareness Étape 31."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape31_live_probe"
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

    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/situational/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondEventBus") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/situational/ingest",
            {
                "userId": UID,
                "funetState": {"screen": "home"},
                "event": {
                    "type": "user_screen_changed",
                    "object": "home",
                    "eventId": f"p31_home_{RUN}",
                },
            },
            lambda d: d.get("success") is True
            and (d.get("payload") or {}).get("accepted", 0) >= 1,
        ),
        (
            "POST",
            "/v1/jarvis/situational/ingest",
            {
                "userId": UID,
                "funetState": {"screen": "fusion", "fusionId": "live_f"},
                "event": {
                    "type": "fusion_started",
                    "object": "live_f",
                    "eventId": f"p31_fus_{RUN}",
                    "priority": "high",
                },
            },
            lambda d: (d.get("payload") or {}).get("accepted", 0) >= 1,
        ),
        (
            "POST",
            "/v1/jarvis/situational/snapshot",
            {"userId": UID, "window": "immediate"},
            lambda d: ((d.get("payload") or {}).get("current") or {}).get(
                "active_fusion"
            )
            == "live_f",
        ),
        (
            "POST",
            "/v1/jarvis/situational/resolve",
            {"userId": UID, "text": "Qu'est-ce qui vient de se passer ?"},
            lambda d: bool(
                (d.get("payload") or {}).get("resolved")
                or (d.get("payload") or {}).get("recent")
            ),
        ),
        (
            "POST",
            "/v1/jarvis/situational/interrupt-check",
            {
                "userId": UID,
                "event": {
                    "type": "ui_scroll",
                    "priority": "low",
                    "eventId": f"p31_scroll_{RUN}",
                },
            },
            lambda d: (d.get("payload") or {}).get("shouldInterrupt") is False,
        ),
        (
            "POST",
            "/v1/jarvis/situational/reconcile",
            {"userId": UID, "funetState": {"screen": "fusion", "fusionId": "live_f"}},
            lambda d: (d.get("payload") or {}).get("noFullHistoryReplay") is True,
        ),
        (
            "POST",
            "/v1/jarvis/mission/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondActionEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/world-model/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondMemory") is True,
        ),
    ]

    ok = 0
    for method, path, body, check in cases:
        status, data = _req(method, path, body)
        passed = status == 200 and bool(check(data))
        label = "OK" if passed else "FAIL"
        snippet = json.dumps(data, ensure_ascii=True)[:200]
        print(f"{label} {method} {path} -> {status} {snippet}")
        if passed:
            ok += 1

    total = len(cases)
    print(f"\n{ok}/{total} OK")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
