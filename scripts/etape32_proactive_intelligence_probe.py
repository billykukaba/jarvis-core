"""Live probe — Proactive Intelligence Étape 32."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape32_live_probe"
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
            "/v1/jarvis/proactive/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondNotificationEngine") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/proactive/evaluate",
            {
                "userId": UID,
                "funetState": {"screen": "home"},
                "event": {
                    "type": "fusion_reminder_soon",
                    "urgency": "high",
                    "relevance": 0.9,
                    "confidence": 0.85,
                    "eventId": f"p32_imp_{RUN}",
                },
            },
            lambda d: d.get("success") is True
            and (d.get("payload") or {}).get("decision")
            in {"NOTIFY", "SUGGEST", "ASK_CONFIRMATION", "ACT"},
        ),
        (
            "POST",
            "/v1/jarvis/proactive/evaluate",
            {
                "userId": UID,
                "event": {
                    "type": "heartbeat",
                    "urgency": "background",
                    "relevance": 0.05,
                    "confidence": 0.2,
                    "eventId": f"p32_noise_{RUN}",
                },
            },
            lambda d: (d.get("payload") or {}).get("decision") == "IGNORE",
        ),
        (
            "POST",
            "/v1/jarvis/proactive/batch",
            {
                "userId": UID,
                "events": [
                    {
                        "type": "reaction",
                        "eventId": f"p32_rx_{i}_{RUN}",
                        "urgency": "low",
                    }
                    for i in range(4)
                ],
            },
            lambda d: (d.get("payload") or {}).get("groupCount", 0) >= 1,
        ),
        (
            "POST",
            "/v1/jarvis/proactive/evaluate",
            {
                "userId": UID,
                "prefs": {},
                "event": {
                    "type": "security_alert",
                    "security": True,
                    "urgency": "critical",
                    "relevance": 1,
                    "confidence": 1,
                    "eventId": f"p32_sec_{RUN}",
                },
            },
            lambda d: (d.get("payload") or {}).get("level") == "URGENT",
        ),
        (
            "POST",
            "/v1/jarvis/proactive/prefs/set",
            {"userId": UID, "prefs": {"mode": "discreet"}},
            lambda d: (d.get("payload") or {}).get("prefs", {}).get("mode") == "discreet",
        ),
        (
            "POST",
            "/v1/jarvis/proactive/digest",
            {"userId": UID},
            lambda d: d.get("success") is True,
        ),
        (
            "POST",
            "/v1/jarvis/proactive/attention",
            {
                "userId": UID,
                "funetState": {"screen": "fusion", "fusionId": "fx", "focusMode": True},
            },
            lambda d: (d.get("payload") or {}).get("focusMode") is True,
        ),
        (
            "POST",
            "/v1/jarvis/proactive/assist",
            {"userId": UID, "text": "pourquoi tu m'as prévenu"},
            lambda d: d.get("success") is True and bool(d.get("message")),
        ),
        (
            "POST",
            "/v1/jarvis/situational/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondEventBus") is True,
        ),
    ]

    ok = 0
    for method, path, body, check in cases:
        c, data = _req(method, path, body)
        passed = c == 200 and bool(check(data))
        print(f"{'OK' if passed else 'FAIL'} {method} {path} -> {c}")
        if not passed:
            print(" ", json.dumps(data, ensure_ascii=False)[:400])
        else:
            ok += 1

    print(f"RESULT {ok}/{len(cases)}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
