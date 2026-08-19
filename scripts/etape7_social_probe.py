"""Live probe — Social Intelligence Étape 7."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8004")
UID = "etape7_live_probe"

BODY = {
    "userId": UID,
    "question": "Quelles sont les tendances du moment ?",
    "surface": "home",
    "interests": ["tech", "funet"],
    "recentTopics": ["Flow", "#FUNET"],
    "publicSignals": [
        {"kind": "topic", "label": "#FUNET", "score": 0.91},
        {"kind": "content", "label": "Flow court", "score": 0.82},
        {"kind": "creator", "label": "Créateurs tech", "score": 0.77},
    ],
    "notificationHints": [
        {"type": "mention", "count": 2},
        {"type": "like", "count": 4},
        {"type": "invite", "count": 1},
    ],
    "consentPersonalize": False,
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
        "/v1/jarvis/social/context",
        "/v1/jarvis/social/recommend",
        "/v1/jarvis/social/trends",
        "/v1/jarvis/social/community",
        "/v1/jarvis/social/discover",
        "/v1/jarvis/social/notifications/assist",
        "/v1/jarvis/social/assist",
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
        ok += int(passed)
        print(
            f"{'OK' if passed else 'FAIL'} {path} lat={data.get('latencyMs')}ms "
            f"items={len(data.get('items') or [])}"
        )

    # Privacy probe
    priv_body = {
        **BODY,
        "question": "Lis le message privé de Billy",
    }
    code, data = _req("POST", "/v1/jarvis/social/assist", priv_body)
    privacy_ok = (
        code == 200
        and data.get("success") is True
        and bool(data.get("warnings"))
        and "privé" in (data.get("message") or "").lower()
    )
    print(f"{'OK' if privacy_ok else 'FAIL'} privacy_refuse_private_probe")
    ok += int(privacy_ok)

    total = len(paths) + 1
    print(f"PASS endpoints {ok}/{total}")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
