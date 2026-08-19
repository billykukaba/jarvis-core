"""Live probe — Personal World Model Étape 28."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape28_live_probe"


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
            "/v1/jarvis/world-model/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("notSecondMemory") is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/world-model/snapshot",
            {
                "userId": UID,
                "funetState": {"screen": "home", "fusionId": "live_f1"},
            },
            lambda d: bool(((d.get("payload") or {}).get("world") or {}).get("entities")),
        ),
        (
            "POST",
            "/v1/jarvis/world-model/update",
            {
                "userId": UID,
                "entity": {
                    "id": "project:p1",
                    "type": "project",
                    "label": "Projet demo",
                    "epistemic": "explicit",
                },
            },
            lambda d: d.get("success") is True,
        ),
        (
            "POST",
            "/v1/jarvis/world-model/resolve",
            {"userId": UID, "text": "mon projet"},
            lambda d: bool((d.get("payload") or {}).get("resolved")),
        ),
        (
            "POST",
            "/v1/jarvis/world-model/context",
            {"userId": UID, "consumer": "fusion", "scope": "private"},
            lambda d: (d.get("payload") or {}).get("minimized") is True,
        ),
        (
            "POST",
            "/v1/jarvis/world-model/correct",
            {
                "userId": UID,
                "text": "Non, cette personne n'est pas mon collaborateur.",
            },
            lambda d: d.get("success") is True,
        ),
        (
            "POST",
            "/v1/jarvis/world-model/assist",
            {"userId": UID, "text": "mes objectifs"},
            lambda d: (d.get("payload") or {}).get("notSecondMemory") is True
            or (d.get("payload") or {}).get("mode") in {"query", "snapshot", "assist"},
        ),
        (
            "POST",
            "/v1/jarvis/memory/" + UID + "/context",
            None,
            lambda d: True,  # may 405 if GET only — skip strict
        ),
    ]

    # Fix last case — use predictive regression instead of memory GET
    cases[-1] = (
        "POST",
        "/v1/jarvis/predictive/status",
        {"userId": UID},
        lambda d: (d.get("payload") or {}).get("composesCommandPrediction") is True,
    )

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
