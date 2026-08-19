"""Live probe — Scenario Simulation Étape 50."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8026")
UID = "etape50_live_probe"


def _req(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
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
            "/v1/jarvis/scenario-simulation/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("etape") == 50
            and (d.get("payload") or {}).get("notSecondSimulationEngine") is True,
        ),
        (
            "POST",
            "/v1/jarvis/scenario-simulation/what-if",
            {"userId": UID, "text": "Que se passe-t-il si je publie ?"},
            lambda d: (d.get("payload") or {}).get("executed") is False,
        ),
        (
            "POST",
            "/v1/jarvis/scenario-simulation/dry-run",
            {"userId": UID, "text": "Publie cette photo dans le live"},
            lambda d: (d.get("payload") or {}).get("proofNoExecution") is True
            and (d.get("payload") or {}).get("realSideEffects") is False,
        ),
        (
            "POST",
            "/v1/jarvis/scenario-simulation/confirm-gate",
            {
                "userId": UID,
                "text": "Supprime définitivement cette publication",
            },
            lambda d: (d.get("payload") or {}).get("needsConfirmation") is True
            and (d.get("payload") or {}).get("wouldAutoExecute") is False,
        ),
        (
            "POST",
            "/v1/jarvis/scenario-simulation/compare",
            {"userId": UID, "text": "Publier maintenant ou demain"},
            lambda d: len((d.get("payload") or {}).get("table") or []) >= 3,
        ),
        (
            "POST",
            "/v1/jarvis/scenario-simulation/assist",
            {"userId": UID, "text": "JARVIS, quels sont les risques ?"},
            lambda d: (d.get("payload") or {}).get("voiceAccess") is True
            or d.get("success") is True,
        ),
        (
            "POST",
            "/v1/jarvis/simulation/status",
            {"userId": UID},
            lambda d: d.get("success") is not False,
        ),
        (
            "POST",
            "/v1/jarvis/relational/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("etape") == 49,
        ),
    ]

    failed = 0
    for method, path, body, pred in cases:
        code, data = _req(method, path, body)
        ok = code == 200 and bool(pred(data))
        print(f"{'OK' if ok else 'FAIL'} {method} {path} -> {code}")
        if not ok:
            failed += 1
            print(json.dumps(data, ensure_ascii=False)[:500])

    print(f"RESULT {len(cases) - failed}/{len(cases)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
