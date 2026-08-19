"""Live probe — Fusion Intelligence Étape 6."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8003")
UID = "etape6_live_probe"

BODY = {
    "userId": UID,
    "sessionId": "live_fus_1",
    "mode": "video",
    "phase": "live",
    "durationSeconds": 180,
    "participants": [
        {"displayName": "Billy", "role": "host"},
        {"displayName": "Neville", "role": "participant"},
    ],
    "highlights": ["Objectif : préparer Flow"],
    "question": "Hey Jarvis, qui est présent ?",
    "transcriptSnippet": "On lance Flow demain.",
    "consentPersist": False,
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

    paths = [
        "/v1/jarvis/fusion/session/analyze",
        "/v1/jarvis/fusion/assist",
        "/v1/jarvis/fusion/participants",
        "/v1/jarvis/fusion/summary",
        "/v1/jarvis/fusion/translate",
        "/v1/jarvis/fusion/collaborate",
        "/v1/jarvis/fusion/context",
    ]
    ok = 0
    for path in paths:
        code, data = _req("POST", path, BODY)
        passed = (
            code == 200
            and data.get("success") is True
            and data.get("autoApplied") is False
            and bool(data.get("message"))
        )
        if path.endswith("/summary"):
            passed = passed and data.get("ephemeral") is True
        ok += int(passed)
        print(
            f"{'OK' if passed else 'FAIL'} {path} lat={data.get('latencyMs')}ms "
            f"eph={data.get('ephemeral')}"
        )

    print(f"PASS endpoints {ok}/{len(paths)}")
    return 0 if ok == len(paths) else 1


if __name__ == "__main__":
    raise SystemExit(main())
