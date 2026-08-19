"""Live probe — Goal & Task Planning Engine Étape 20."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8017")
UID = "etape20_live_probe"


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
            "/v1/jarvis/goals/understand",
            {"userId": UID, "title": "Organiser une Fusion"},
            lambda d: (d.get("payload") or {}).get("needsClarification") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/goals/plan",
            {
                "userId": UID,
                "title": "Organiser une Fusion avec mes amis ce soir",
            },
            lambda d: len(d.get("steps") or []) >= 5
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/goals/run/start",
            {
                "userId": UID + "_run",
                "title": "Organiser une Fusion avec amis ce soir",
                "force": True,
            },
            lambda d: (d.get("payload") or {}).get("runId")
            and (d.get("payload") or {}).get("neverAutoExecute") is True,
        ),
        (
            "POST",
            "/v1/jarvis/goals/run/advance",
            {
                "userId": UID + "_run",
                "confirm": True,
                "hostResult": {"success": True},
            },
            lambda d: (d.get("payload") or {}).get("done", 0) >= 1,
        ),
        (
            "POST",
            "/v1/jarvis/goals/run/status",
            {"userId": UID + "_run"},
            lambda d: "Étape" in (d.get("message") or "")
            or (d.get("payload") or {}).get("state"),
        ),
        (
            "POST",
            "/v1/jarvis/goals/assist",
            {"userId": UID + "_run", "question": "Jarvis, arrête."},
            lambda d: (d.get("payload") or {}).get("state") == "cancelled",
        ),
        (
            "POST",
            "/v1/jarvis/goals/run/start",
            {
                "userId": UID + "_perm",
                "title": "Publier mon contenu maintenant",
                "description": "texte",
                "force": True,
            },
            lambda d: bool((d.get("payload") or {}).get("runId")),
        ),
        (
            "POST",
            "/v1/jarvis/goals/conflicts",
            {"userId": UID + "_c"},
            lambda d: d.get("autoApplied") is False and bool(d.get("message")),
        ),
    ]

    for method, path, body, check in cases:
        status, data = _req(method, path, body)
        passed = status == 200 and bool(check(data))
        label = "OK" if passed else "FAIL"
        print(
            f"{label} {method} {path} -> {status} "
            f"{json.dumps(data, ensure_ascii=False)[:240]}"
        )
        if passed:
            ok += 1

    total = len(cases)
    print(f"\n{ok}/{total} OK")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
