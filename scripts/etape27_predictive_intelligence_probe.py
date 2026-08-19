"""Live probe — Predictive Intelligence Étape 27."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

BASE = os.environ.get("JARVIS_BASE", "http://127.0.0.1:8000")
UID = "etape27_live_probe"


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
            "/v1/jarvis/predictive/status",
            {"userId": UID},
            lambda d: (d.get("payload") or {}).get("composesCommandPrediction")
            is True
            and d.get("autoApplied") is False,
        ),
        (
            "POST",
            "/v1/jarvis/predictive/predict",
            {"userId": UID, "screen": "home", "force": True},
            lambda d: (d.get("payload") or {}).get("neverAutoExecute") is True,
        ),
        (
            "POST",
            "/v1/jarvis/predictive/next",
            {"userId": UID, "screen": "chat", "force": True},
            lambda d: (d.get("payload") or {}).get("predictionIsNotCertainty")
            is True,
        ),
        (
            "POST",
            "/v1/jarvis/predictive/task",
            {
                "userId": UID,
                "force": True,
                "context": {"interruptedTask": "draft"},
            },
            lambda d: bool(
                (d.get("payload") or {}).get("candidates")
                or (d.get("payload") or {}).get("suggestion")
            ),
        ),
        (
            "POST",
            "/v1/jarvis/predictive/prepare",
            {"userId": UID, "actionHint": "OPEN_CHAT"},
            lambda d: (d.get("payload") or {}).get("neverAutoExecute") is True,
        ),
        (
            "POST",
            "/v1/jarvis/predictive/feedback",
            {"userId": UID, "suggestionId": "open_flow", "accepted": False},
            lambda d: d.get("success") is True,
        ),
        (
            "POST",
            "/v1/jarvis/predictive/assist",
            {"userId": UID, "screen": "home", "text": ""},
            lambda d: (d.get("payload") or {}).get("llmDisabled") is True,
        ),
        (
            "POST",
            "/v1/jarvis/prediction/predict",
            {"userId": UID, "screen": "home", "force": True},
            lambda d: d.get("autoApplied") is False,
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
