"""Live probe — Self Correction Étape 16."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8013")
UID = "etape16_live_probe"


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
            "/v1/jarvis/correction/detect",
            {
                "userId": UID,
                "kind": "ambiguous",
                "text": "ouvre ça",
                "actionId": "CLARIFY",
                "confidence": 0.35,
            },
            lambda d: bool(d.get("findings")) and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/correction/assist",
            {
                "userId": UID,
                "text": "Non Jarvis, je voulais ouvrir Flow",
                "kind": "feedback",
            },
            lambda d: d.get("correctedAction") == "OPEN_FLOW"
            or "flow" in str(d.get("message", "")).lower(),
        ),
        (
            "POST",
            "/v1/jarvis/correction/feedback",
            {
                "userId": UID,
                "text": "Quand je dis réunion, je parle de Fusion",
                "consentStore": True,
            },
            lambda d: d.get("success") is True and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/actions/result",
            {
                "userId": UID,
                "actionId": "CREATE_POST",
                "success": False,
                "errorCode": "HOST_UNAVAILABLE",
            },
            lambda d: d.get("success") is False
            and bool(d.get("message"))
            and (d.get("payload") or {}).get("selfCorrection") is True,
        ),
        (
            "POST",
            "/v1/jarvis/correction/verify-after",
            {
                "userId": UID,
                "actionId": "OPEN_FLOW",
                "success": True,
                "confidence": 0.75,
            },
            lambda d: d.get("status") == "confirmed"
            and (d.get("reevaluatedConfidence") or 0) > 0.75,
        ),
        (
            "POST",
            "/v1/jarvis/correction/diagnose",
            {"userId": UID},
            lambda d: d.get("healthy") is not None
            and isinstance(d.get("modules"), dict)
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/correction/recover",
            {
                "userId": UID,
                "actionId": "CREATE_POST",
                "errorCode": "HOST_FAILED",
            },
            lambda d: bool(d.get("message"))
            and "publier" in str(d.get("message", "")).lower(),
        ),
    ]

    for method, path, body, check in cases:
        status, data = _req(method, path, body)
        passed = status == 200 and bool(check(data))
        label = "OK" if passed else "FAIL"
        print(f"{label} {method} {path} -> {status} {json.dumps(data, ensure_ascii=False)[:220]}")
        if passed:
            ok += 1

    total = len(cases)
    print(f"\nRESULT {ok}/{total}")
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
