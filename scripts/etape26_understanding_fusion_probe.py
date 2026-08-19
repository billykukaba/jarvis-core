"""Live probe — Understanding Fusion Étape 26."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape26_live_probe"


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
    cases: list[tuple[str, str, dict | None, object]] = [
        (
            "POST",
            "/v1/jarvis/understanding-fusion/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("llmDisabled") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/understanding-fusion/understand",
            {"userId": UID, "text": "Jarvis ouvre Home."},
            lambda d: ((d.get("payload") or {}).get("intent") or {}).get(
                "actionId"
            )
            == "OPEN_HOME",
        ),
        (
            "POST",
            "/v1/jarvis/understanding-fusion/understand",
            {"userId": UID, "text": "Jarvis ouvre chât."},
            lambda d: ((d.get("payload") or {}).get("intent") or {}).get(
                "actionId"
            )
            == "OPEN_CHAT"
            or "chat" in str((d.get("payload") or {}).get("corrected_input") or ""),
        ),
        (
            "POST",
            "/v1/jarvis/understanding-fusion/understand",
            {"userId": UID, "text": "Ne publie pas."},
            lambda d: ((d.get("payload") or {}).get("intent") or {}).get(
                "actionId"
            )
            == "CANCEL_ACTION",
        ),
        (
            "POST",
            "/v1/jarvis/understanding-fusion/understand",
            {
                "userId": UID,
                "text": "Ouvre le live.",
                "funetState": {
                    "availableLives": [{"id": "1"}, {"id": "2"}],
                },
            },
            lambda d: (d.get("payload") or {}).get("clarification_required")
            is True,
        ),
        (
            "POST",
            "/v1/jarvis/understanding-fusion/understand",
            {
                "userId": UID,
                "text": "ouvre celui-là",
                "funetState": {"selectedPublication": {"id": "p1"}},
            },
            lambda d: bool((d.get("payload") or {}).get("references")),
        ),
        (
            "POST",
            "/v1/jarvis/understanding-fusion/assist",
            {"userId": UID, "text": "Tu peux m'ouvrir le Flow ?"},
            lambda d: ((d.get("payload") or {}).get("intent") or {}).get(
                "actionId"
            )
            == "OPEN_FLOW",
        ),
        (
            "POST",
            "/v1/jarvis/understanding-fusion/understand",
            {"userId": UID, "text": ""},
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
